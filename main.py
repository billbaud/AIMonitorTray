"""
AI Endpoint Monitor Tray

An independent Windows tray app that monitors local or remote AI model
endpoints, including Ollama-compatible endpoints.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import threading
import time
import webbrowser
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlparse, urlunparse

import psutil
import pystray
import requests
from PIL import Image, ImageDraw

APP_NAME = "AI Endpoint Monitor Tray"
APP_VERSION = "1.0.0"
APP_ID = "AIEndpointMonitorTray"
APP_DIR_NAME = "AIMonitorTray"
_LEGACY_APP_DIR_NAME = "OllamaMonitorTray"  # migration: old config folder name
INDEPENDENCE_DISCLAIMER = (
    "Independent utility. Not affiliated with or endorsed by Ollama."
)
ABOUT_TEXT = (
    f"{APP_NAME} v{APP_VERSION}\n\n"
    "Independent Windows tray utility for monitoring local or remote AI "
    "model endpoints, including Ollama-compatible endpoints.\n\n"
    "This app does not bundle or redistribute Ollama.\n"
    f"{INDEPENDENCE_DISCLAIMER}"
)
LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}
DEFAULT_LOCAL_API_BASES = [
    "http://127.0.0.1:11434",
    "http://localhost:11434",
]

DEFAULT_CONFIG: dict[str, Any] = {
    "api_base": "",
    "poll_seconds": 2.0,
    "notify_on_change": True,
    "notify_cooldown_seconds": 10,
    "notify_on_model_start": True,
    "notify_on_model_stop": False,
    "model_notify_cooldown_seconds": 5,
    "show_connections": True,
    "assume_busy_if_connections": True,
    "toast_app_id": APP_ID,
    "toast_icon_path": "",
    "log_to_stdout": False,
    "runtime_command": "",
}

LEGACY_CONFIG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")


def get_app_dir() -> str:
    base = os.environ.get("LOCALAPPDATA")
    if not base:
        base = os.path.join(os.path.expanduser("~"), "AppData", "Local")
    return os.path.join(base, APP_DIR_NAME)


def _get_legacy_app_dir() -> str:
    base = os.environ.get("LOCALAPPDATA")
    if not base:
        base = os.path.join(os.path.expanduser("~"), "AppData", "Local")
    return os.path.join(base, _LEGACY_APP_DIR_NAME)


CONFIG_PATH = os.path.join(get_app_dir(), "config.json")


def normalize_api_base(value: str) -> str:
    text = (value or "").strip()
    if not text:
        return ""

    if "://" not in text:
        text = "http://" + text

    parsed = urlparse(text)
    scheme = parsed.scheme or "http"
    netloc = parsed.netloc or parsed.path
    path = parsed.path if parsed.netloc else ""

    if not netloc:
        return ""

    normalized = urlunparse((scheme, netloc, path.rstrip("/"), "", "", ""))
    return normalized.rstrip("/")


def parse_host_port(api_base: str) -> tuple[str, int]:
    parsed = urlparse(api_base)
    host = (parsed.hostname or "").lower()

    try:
        if parsed.port:
            return host, parsed.port
    except ValueError:
        return host, 11434

    if parsed.scheme == "https":
        return host, 443

    return host, 11434


def is_local_api_base(api_base: str) -> bool:
    host, _ = parse_host_port(api_base)
    return host in LOCAL_HOSTS


def ensure_app_dir() -> None:
    os.makedirs(get_app_dir(), exist_ok=True)


def sanitize_config(user_cfg: dict[str, Any] | None) -> dict[str, Any]:
    cfg = DEFAULT_CONFIG.copy()
    if isinstance(user_cfg, dict):
        cfg.update(user_cfg)

    cfg["api_base"] = normalize_api_base(str(cfg.get("api_base") or ""))
    try:
        cfg["poll_seconds"] = max(0.5, float(cfg.get("poll_seconds", 2.0)))
    except (ValueError, TypeError):
        cfg["poll_seconds"] = DEFAULT_CONFIG["poll_seconds"]
    try:
        cfg["notify_cooldown_seconds"] = max(1.0, float(cfg.get("notify_cooldown_seconds", 10)))
    except (ValueError, TypeError):
        cfg["notify_cooldown_seconds"] = DEFAULT_CONFIG["notify_cooldown_seconds"]
    try:
        cfg["model_notify_cooldown_seconds"] = max(1.0, float(cfg.get("model_notify_cooldown_seconds", 5)))
    except (ValueError, TypeError):
        cfg["model_notify_cooldown_seconds"] = DEFAULT_CONFIG["model_notify_cooldown_seconds"]
    cfg["notify_on_change"] = bool(cfg.get("notify_on_change", True))
    cfg["notify_on_model_start"] = bool(cfg.get("notify_on_model_start", True))
    cfg["notify_on_model_stop"] = bool(cfg.get("notify_on_model_stop", False))
    cfg["show_connections"] = bool(cfg.get("show_connections", True))
    cfg["assume_busy_if_connections"] = bool(cfg.get("assume_busy_if_connections", True))
    cfg["log_to_stdout"] = bool(cfg.get("log_to_stdout", False))
    cfg["toast_app_id"] = str(cfg.get("toast_app_id") or APP_ID).strip() or APP_ID
    cfg["toast_icon_path"] = str(cfg.get("toast_icon_path") or "").strip()
    cfg["runtime_command"] = str(cfg.get("runtime_command") or "").strip()
    return cfg


def save_config(cfg: dict[str, Any]) -> None:
    ensure_app_dir()
    clean_cfg = sanitize_config(cfg)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(clean_cfg, f, indent=2)


def migrate_legacy_config_if_needed() -> None:
    if os.path.exists(CONFIG_PATH) or not os.path.exists(LEGACY_CONFIG_PATH):
        return

    try:
        with open(LEGACY_CONFIG_PATH, "r", encoding="utf-8") as f:
            legacy_cfg = json.load(f)
        save_config(sanitize_config(legacy_cfg))
    except Exception as exc:
        print(f"[{APP_ID}] Warning: could not migrate legacy config ({exc!r}), using defaults", flush=True)
        save_config(DEFAULT_CONFIG.copy())


def _migrate_app_dir_if_needed() -> None:
    """Copy config.json from the old OllamaMonitorTray folder to AIMonitorTray if needed."""
    old_config = os.path.join(_get_legacy_app_dir(), "config.json")
    if os.path.exists(CONFIG_PATH) or not os.path.exists(old_config):
        return
    try:
        ensure_app_dir()
        shutil.copy2(old_config, CONFIG_PATH)
    except Exception as exc:
        print(f"[{APP_ID}] Warning: could not migrate config from old folder ({exc!r})", flush=True)


def load_config() -> dict[str, Any]:
    _migrate_app_dir_if_needed()
    migrate_legacy_config_if_needed()

    if not os.path.exists(CONFIG_PATH):
        save_config(DEFAULT_CONFIG.copy())

    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        return sanitize_config(data)
    except Exception:
        return sanitize_config(DEFAULT_CONFIG.copy())


def log(cfg: dict[str, Any], msg: str) -> None:
    if cfg.get("log_to_stdout"):
        print(f"[{APP_ID}] {msg}", flush=True)


def get_candidate_api_bases(cfg: dict[str, Any]) -> list[str]:
    configured = normalize_api_base(str(cfg.get("api_base") or ""))
    if configured:
        return [configured]

    candidates: list[str] = []
    env_host = normalize_api_base(os.environ.get("OLLAMA_HOST", ""))
    if env_host:
        candidates.append(env_host)
    candidates.extend(DEFAULT_LOCAL_API_BASES)

    seen: set[str] = set()
    ordered: list[str] = []
    for candidate in candidates:
        if candidate and candidate not in seen:
            ordered.append(candidate)
            seen.add(candidate)
    return ordered


def try_api_base(api_base: str) -> tuple[bool, str | None]:
    base = api_base.rstrip("/")
    for path in ("/api/version", "/api/tags", "/"):
        try:
            response = requests.get(base + path, timeout=1.5)
            if 200 <= response.status_code < 300:
                version = None
                if "application/json" in (response.headers.get("content-type") or ""):
                    try:
                        data = response.json()
                        if isinstance(data, dict):
                            version = data.get("version") or data.get("ollama") or data.get("name")
                    except Exception:
                        pass
                return True, str(version) if version else None
        except requests.exceptions.ConnectionError:
            return False, None  # Server not listening — no point trying other paths
        except Exception:
            continue
    return False, None


def get_active_models_from_api(api_base: str) -> list[str]:
    base = api_base.rstrip("/")
    try:
        response = requests.get(base + "/api/ps", timeout=1.5)
        if 200 <= response.status_code < 300:
            data = response.json()
            if isinstance(data, dict):
                models = data.get("models")
                names: list[str] = []
                if isinstance(models, list):
                    for model in models:
                        if isinstance(model, dict):
                            name = model.get("name") or model.get("model")
                            if name:
                                names.append(str(name))
                return unique_names(names)
    except Exception:
        pass
    return []


def unique_names(names: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for name in names:
        if name not in seen:
            out.append(name)
            seen.add(name)
    return out


def parse_ps_models(text: str) -> list[str]:
    lines = [line.rstrip() for line in (text or "").splitlines() if line.strip()]
    if len(lines) < 2:
        return []

    models: list[str] = []
    for line in lines[1:]:
        tokenized = line.strip().split()
        if tokenized:
            models.append(tokenized[0])
    return unique_names(models)


def resolve_runtime_command(cfg: dict[str, Any]) -> str | None:
    configured = str(cfg.get("runtime_command") or "").strip()
    if configured:
        if os.path.exists(configured) or shutil.which(configured):
            return configured
        return None

    return shutil.which("ollama")


def get_active_models_from_cli(cfg: dict[str, Any]) -> list[str]:
    runtime_cmd = resolve_runtime_command(cfg)
    if not runtime_cmd:
        return []

    try:
        creationflags = 0
        if os.name == "nt":
            creationflags = subprocess.CREATE_NO_WINDOW  # type: ignore[attr-defined]

        result = subprocess.run(
            [runtime_cmd, "ps"],
            capture_output=True,
            text=True,
            timeout=2.5,
            creationflags=creationflags,
        )
        output = (result.stdout or "").strip()
        if result.returncode == 0 and output:
            return parse_ps_models(output)
    except Exception:
        pass

    return []


def summarize_models(models: list[str]) -> str:
    if not models:
        return "idle"
    if len(models) <= 3:
        return "models: " + ", ".join(models)
    return "models: " + ", ".join(models[:3]) + "..."


_process_check_cache: tuple[float, bool | None] | None = None
_PROCESS_CHECK_TTL = 5.0  # seconds between full process-list scans


def is_runtime_running() -> bool | None:
    global _process_check_cache
    now = time.time()
    if _process_check_cache is not None and (now - _process_check_cache[0]) < _PROCESS_CHECK_TTL:
        return _process_check_cache[1]

    result: bool | None = False
    try:
        for proc in psutil.process_iter(attrs=["name"]):
            try:
                name = (proc.info.get("name") or "").lower()
                if "ollama" in name:
                    result = True
                    break
            except Exception:
                continue
    except Exception:
        result = None

    _process_check_cache = (now, result)
    return result


@dataclass
class LocalPortActivity:
    active_client_sessions: int
    listening_sockets: int
    other_states: int


def inspect_local_port_activity(api_base: str, cfg: dict[str, Any]) -> LocalPortActivity | None:
    if not cfg.get("show_connections", True):
        return None
    if not is_local_api_base(api_base):
        return None

    _, port = parse_host_port(api_base)
    active_client_sessions = 0
    listening_sockets = 0
    other_states = 0

    try:
        for conn in psutil.net_connections(kind="tcp"):
            try:
                if not conn.laddr or conn.laddr.port != port:
                    continue
                status = conn.status or ""
                if status == psutil.CONN_LISTEN:
                    listening_sockets += 1
                elif status == psutil.CONN_ESTABLISHED:
                    active_client_sessions += 1
                elif status and status != psutil.CONN_NONE:
                    other_states += 1
            except Exception:
                continue
    except Exception:
        return None

    return LocalPortActivity(
        active_client_sessions=active_client_sessions,
        listening_sockets=listening_sockets,
        other_states=other_states,
    )


@dataclass
class EndpointStatus:
    api_base: str
    api_ok: bool
    api_version: str | None
    endpoint_local: bool
    process_running: bool | None
    busy: bool
    busy_detail: str
    active_models: list[str]
    local_port_activity: LocalPortActivity | None
    last_activity_ts: float | None
    message: str


def probe_status(cfg: dict[str, Any], last_activity_ts: float | None) -> EndpointStatus:
    candidates = get_candidate_api_bases(cfg)
    if not candidates:
        candidates = DEFAULT_LOCAL_API_BASES[:]

    chosen_api_base = candidates[0]
    api_ok = False
    version = None

    for candidate in candidates:
        ok, ver = try_api_base(candidate)
        if ok:
            chosen_api_base = candidate
            api_ok = True
            version = ver
            break

    endpoint_local = is_local_api_base(chosen_api_base)
    process_running = is_runtime_running() if endpoint_local else None

    active_models: list[str] = []
    busy = False
    busy_detail = "endpoint unreachable"

    if api_ok:
        active_models = get_active_models_from_api(chosen_api_base)
        if not active_models and endpoint_local:
            active_models = get_active_models_from_cli(cfg)
        busy = len(active_models) > 0
        busy_detail = summarize_models(active_models)

    port_activity = inspect_local_port_activity(chosen_api_base, cfg)
    active_client_sessions = (
        port_activity.active_client_sessions if port_activity is not None else None
    )
    if active_client_sessions and active_client_sessions > 0:
        last_activity_ts = time.time()

    if (
        api_ok
        and cfg.get("assume_busy_if_connections", True)
        and active_client_sessions
        and active_client_sessions > 0
        and not busy
    ):
        busy = True
        if busy_detail in ("endpoint unreachable", "idle"):
            busy_detail = "client sessions active"

    if api_ok and busy:
        message = "Endpoint active"
    elif api_ok:
        message = "Endpoint reachable"
    elif endpoint_local and process_running is True:
        message = "Local runtime detected, but the API is not reachable"
    elif endpoint_local:
        message = "Local runtime is not running"
    else:
        message = "Remote endpoint is not reachable"

    return EndpointStatus(
        api_base=chosen_api_base,
        api_ok=api_ok,
        api_version=version,
        endpoint_local=endpoint_local,
        process_running=process_running,
        busy=busy,
        busy_detail=busy_detail,
        active_models=active_models,
        local_port_activity=port_activity,
        last_activity_ts=last_activity_ts,
        message=message,
    )


def make_icon(color: str) -> Image.Image:
    image = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.ellipse((6, 6, 58, 58), fill=color, outline=(0, 0, 0, 180), width=2)
    draw.ellipse((20, 20, 44, 44), outline=(255, 255, 255, 220), width=5)
    return image


ICON_RED = make_icon("#d33")
ICON_YELLOW = make_icon("#f2c94c")
ICON_GREEN = make_icon("#27ae60")


class Notifier:
    def __init__(self, cfg: dict[str, Any], tray_icon: pystray.Icon):
        self.cfg = cfg
        self.tray_icon = tray_icon
        self._toast = None
        try:
            from win11toast import toast  # type: ignore

            self._toast = toast
        except Exception:
            self._toast = None

    def notify(self, title: str, text: str) -> None:
        app_id = (self.cfg.get("toast_app_id") or APP_ID).strip()
        icon_path = (self.cfg.get("toast_icon_path") or "").strip()

        if self._toast:
            try:
                kwargs: dict[str, Any] = {}
                if app_id:
                    kwargs["app_id"] = app_id
                if icon_path:
                    kwargs["icon"] = icon_path
                self._toast(title, text, **kwargs)
                return
            except Exception:
                pass

        try:
            self.tray_icon.notify(text, title)
        except Exception:
            pass


class SettingsWindow:
    def __init__(self, app: "MonitorApp"):
        self.app = app
        self._lock = threading.Lock()
        self._open = False

    def open(self, first_run: bool = False) -> None:
        with self._lock:
            if self._open:
                return
            self._open = True

        threading.Thread(target=self._run_window, args=(first_run,), daemon=True).start()

    def _run_window(self, first_run: bool) -> None:
        try:
            import tkinter as tk
            from tkinter import filedialog, messagebox
        except Exception as exc:
            self.app.notifier.notify(APP_NAME, f"Settings UI is unavailable: {exc}")
            with self._lock:
                self._open = False
            return

        cfg = sanitize_config(self.app.cfg.copy())
        status = self.app._current_status
        status_text = self.app._format_tooltip(status, multiline=True)

        root = tk.Tk()
        root.title(f"{APP_NAME} Settings")
        root.geometry("520x480")
        root.resizable(False, True)
        root.minsize(520, 480)

        outer = tk.Frame(root, padx=14, pady=14)
        outer.pack(fill="both", expand=True)
        outer.rowconfigure(3, weight=1)  # status frame row expands

        intro_text = (
            "Leave the endpoint URL blank to auto-detect a local AI model server "
            "from the OLLAMA_HOST environment variable or the default localhost port (11434)."
        )
        if first_run:
            intro_text = (
                "Choose which local or remote AI model endpoint to monitor. "
                "Leave the URL blank to use the default local setup."
            )

        tk.Label(outer, text=intro_text, wraplength=488, justify="left").pack(anchor="w")

        form = tk.Frame(outer, pady=10)
        form.pack(fill="x")

        tk.Label(form, text="Endpoint URL").grid(row=0, column=0, sticky="w", pady=(0, 6))
        api_var = tk.StringVar(value=cfg.get("api_base", ""))
        api_entry = tk.Entry(form, textvariable=api_var, width=46)
        api_entry.grid(row=0, column=1, sticky="ew", pady=(0, 6))

        tk.Label(form, text="Poll seconds").grid(row=1, column=0, sticky="w", pady=(0, 6))
        poll_var = tk.StringVar(value=str(cfg.get("poll_seconds", 2.0)))
        tk.Entry(form, textvariable=poll_var, width=12).grid(row=1, column=1, sticky="w", pady=(0, 6))

        tk.Label(form, text="Runtime CLI path (optional)").grid(row=2, column=0, sticky="w", pady=(0, 6))
        cmd_var = tk.StringVar(value=cfg.get("runtime_command", ""))
        cmd_entry = tk.Entry(form, textvariable=cmd_var, width=46)
        cmd_entry.grid(row=2, column=1, sticky="ew", pady=(0, 6))

        def browse_runtime_command() -> None:
            chosen = filedialog.askopenfilename(
                title="Select AI runtime executable (e.g. ollama.exe)",
                filetypes=[("Executable", "*.exe"), ("All files", "*.*")],
            )
            if chosen:
                cmd_var.set(chosen)

        tk.Button(form, text="Browse...", command=browse_runtime_command).grid(row=2, column=2, padx=(6, 0))
        form.grid_columnconfigure(1, weight=1)

        toggles = tk.LabelFrame(outer, text="Notifications and detection", padx=10, pady=10)
        toggles.pack(fill="x", pady=(6, 10))

        notify_change_var = tk.BooleanVar(value=bool(cfg.get("notify_on_change", True)))
        notify_start_var = tk.BooleanVar(value=bool(cfg.get("notify_on_model_start", True)))
        notify_stop_var = tk.BooleanVar(value=bool(cfg.get("notify_on_model_stop", False)))
        show_connections_var = tk.BooleanVar(value=bool(cfg.get("show_connections", True)))
        assume_busy_var = tk.BooleanVar(value=bool(cfg.get("assume_busy_if_connections", True)))

        tk.Checkbutton(toggles, text="Notify when status changes", variable=notify_change_var).pack(anchor="w")
        tk.Checkbutton(toggles, text="Notify when a model starts", variable=notify_start_var).pack(anchor="w")
        tk.Checkbutton(toggles, text="Notify when a model stops", variable=notify_stop_var).pack(anchor="w")
        tk.Checkbutton(toggles, text="Show local session and listener counts", variable=show_connections_var).pack(anchor="w")
        tk.Checkbutton(toggles, text="Assume busy when active local client sessions exist", variable=assume_busy_var).pack(anchor="w")

        status_frame = tk.LabelFrame(outer, text="Current status", padx=10, pady=8)
        status_frame.pack(fill="both", expand=True, pady=(0, 10))
        status_label = tk.Label(status_frame, text=status_text, justify="left", anchor="nw")
        status_label.pack(fill="both", expand=True)

        buttons = tk.Frame(outer)
        buttons.pack(fill="x")

        def build_config_from_form() -> dict[str, Any]:
            return sanitize_config(
                {
                    **cfg,
                    "api_base": api_var.get().strip(),
                    "poll_seconds": poll_var.get().strip() or cfg.get("poll_seconds", 2.0),
                    "runtime_command": cmd_var.get().strip(),
                    "notify_on_change": notify_change_var.get(),
                    "notify_on_model_start": notify_start_var.get(),
                    "notify_on_model_stop": notify_stop_var.get(),
                    "show_connections": show_connections_var.get(),
                    "assume_busy_if_connections": assume_busy_var.get(),
                }
            )

        def do_test() -> None:
            try:
                test_cfg = build_config_from_form()
            except Exception as exc:
                messagebox.showerror(APP_NAME, f"Settings are invalid: {exc}")
                return

            test_status = probe_status(test_cfg, self.app._last_activity_ts)
            status_label.configure(text=self.app._format_tooltip(test_status, multiline=True))
            if test_status.api_ok:
                messagebox.showinfo(APP_NAME, f"Connected to {test_status.api_base}")
            else:
                messagebox.showwarning(APP_NAME, f"Could not reach {test_status.api_base}")

        def open_config_folder() -> None:
            ensure_app_dir()
            try:
                os.startfile(get_app_dir())  # type: ignore[attr-defined]
            except Exception as exc:
                messagebox.showerror(APP_NAME, f"Could not open config folder: {exc}")

        def save_and_close() -> None:
            try:
                new_cfg = build_config_from_form()
                self.app.apply_config(new_cfg)
            except Exception as exc:
                messagebox.showerror(APP_NAME, f"Could not save settings: {exc}")
                return

            messagebox.showinfo(APP_NAME, "Settings saved.")
            on_close()

        def on_close() -> None:
            with self._lock:
                self._open = False
            root.destroy()

        tk.Button(buttons, text="Test connection", command=do_test).pack(side="left")
        tk.Button(buttons, text="Open config folder", command=open_config_folder).pack(side="left", padx=(8, 0))
        tk.Button(buttons, text="Save", command=save_and_close).pack(side="right")
        tk.Button(buttons, text="Cancel", command=on_close).pack(side="right", padx=(0, 8))

        root.protocol("WM_DELETE_WINDOW", on_close)
        root.after(50, api_entry.focus_set)
        root.mainloop()


class MonitorApp:
    def __init__(self) -> None:
        first_run = not os.path.exists(CONFIG_PATH) and not os.path.exists(LEGACY_CONFIG_PATH)
        self.cfg = load_config()
        self._first_run = first_run

        self.icon = pystray.Icon(APP_ID, ICON_YELLOW, APP_NAME, menu=self._make_menu())
        self.notifier = Notifier(self.cfg, self.icon)
        self.settings_window = SettingsWindow(self)

        self._stop = threading.Event()
        self._last_state_key: str | None = None
        self._last_notify_ts = 0.0
        self._last_activity_ts: float | None = None
        self._last_models: set[str] = set()
        self._last_model_start_notify_ts = 0.0
        self._last_model_stop_notify_ts = 0.0
        self._status_lock = threading.Lock()

        initial_base = get_candidate_api_bases(self.cfg)[0]
        self._current_status = EndpointStatus(
            api_base=initial_base,
            api_ok=False,
            api_version=None,
            endpoint_local=is_local_api_base(initial_base),
            process_running=None,
            busy=False,
            busy_detail="starting",
            active_models=[],
            local_port_activity=None,
            last_activity_ts=None,
            message="Starting",
        )

    def _make_menu(self) -> pystray.Menu:
        return pystray.Menu(
            pystray.MenuItem("Open monitored endpoint", self._open_endpoint),
            pystray.MenuItem("Settings...", self._open_settings),
            pystray.MenuItem("Show status", self._show_status_notify),
            pystray.MenuItem("About", self._show_about),
            pystray.MenuItem("Open config folder", self._open_config_folder),
            pystray.MenuItem("Reload config", self._reload_config),
            pystray.MenuItem("Quit", self._quit),
        )

    def apply_config(self, cfg: dict[str, Any]) -> None:
        clean_cfg = sanitize_config(cfg)
        save_config(clean_cfg)
        with self._status_lock:
            self.cfg = clean_cfg
            self.notifier = Notifier(self.cfg, self.icon)
        self.notifier.notify(APP_NAME, "Settings saved and reloaded.")

    def _open_endpoint(self, icon: pystray.Icon, item: pystray.MenuItem) -> None:
        webbrowser.open(self._current_status.api_base)

    def _open_settings(self, icon: pystray.Icon, item: pystray.MenuItem) -> None:
        self.settings_window.open(first_run=False)

    def _show_status_notify(self, icon: pystray.Icon, item: pystray.MenuItem) -> None:
        self.notifier.notify(APP_NAME, self._format_tooltip(self._current_status))

    def _show_about(self, icon: pystray.Icon, item: pystray.MenuItem) -> None:
        threading.Thread(target=self._show_about_dialog, daemon=True).start()

    def _show_about_dialog(self) -> None:
        try:
            import tkinter as tk
            from tkinter import messagebox

            root = tk.Tk()
            root.withdraw()
            messagebox.showinfo(APP_NAME, ABOUT_TEXT, parent=root)
            root.destroy()
        except Exception:
            self.notifier.notify(APP_NAME, ABOUT_TEXT)

    def _open_config_folder(self, icon: pystray.Icon, item: pystray.MenuItem) -> None:
        ensure_app_dir()
        try:
            os.startfile(get_app_dir())  # type: ignore[attr-defined]
        except Exception:
            self.notifier.notify(APP_NAME, f"Config folder: {get_app_dir()}")

    def _reload_config(self, icon: pystray.Icon, item: pystray.MenuItem) -> None:
        with self._status_lock:
            self.cfg = load_config()
            self.notifier = Notifier(self.cfg, self.icon)
        self.notifier.notify(APP_NAME, "Config reloaded.")

    def _quit(self, icon: pystray.Icon, item: pystray.MenuItem) -> None:
        self._stop.set()
        icon.stop()

    def _format_tooltip(self, status: EndpointStatus, multiline: bool = False) -> str:
        parts = [
            f"Endpoint: {status.api_base}",
            f"API: {'ok' if status.api_ok else 'down'}" + (f" ({status.api_version})" if status.api_version else ""),
            f"Busy: {'yes' if status.busy else 'no'} ({status.busy_detail})",
        ]

        if status.process_running is True:
            parts.append("Process: running")
        elif status.process_running is False:
            parts.append("Process: not running")

        if status.local_port_activity is not None:
            parts.append(
                f"Client sessions: {status.local_port_activity.active_client_sessions}"
            )
            parts.append(
                f"Listeners: {status.local_port_activity.listening_sockets}"
            )
            if status.local_port_activity.other_states:
                parts.append(
                    f"Other TCP states: {status.local_port_activity.other_states}"
                )

        if status.last_activity_ts:
            ago = max(0, time.time() - status.last_activity_ts)
            parts.append(f"Last activity: {ago:.0f}s ago")

        return "\n".join(parts) if multiline else " | ".join(parts)

    def _format_icon_title(self, status: EndpointStatus) -> str:
        parts = [APP_NAME]
        parts.append("API ok" if status.api_ok else "API down")
        parts.append("busy" if status.busy else "idle")

        if status.local_port_activity is not None:
            parts.append(
                f"{status.local_port_activity.active_client_sessions} active"
            )

        title = " | ".join(parts)
        if len(title) > 120:
            title = title[:117] + "..."
        return title

    def _state_key(self, status: EndpointStatus) -> str:
        proc_key = "na" if status.process_running is None else str(int(status.process_running))
        return (
            f"base={status.api_base};"
            f"api={int(status.api_ok)};"
            f"busy={int(status.busy)};"
            f"proc={proc_key}"
        )

    def _maybe_notify_change(self, status: EndpointStatus) -> None:
        if not self.cfg.get("notify_on_change", True):
            return

        key = self._state_key(status)
        if self._last_state_key is None:
            self._last_state_key = key
            return

        if key != self._last_state_key:
            now = time.time()
            if now - self._last_notify_ts >= float(self.cfg.get("notify_cooldown_seconds", 10)):
                self.notifier.notify("Endpoint status changed", self._format_tooltip(status))
                self._last_notify_ts = now
            self._last_state_key = key

    def _maybe_notify_model_transitions(self, active_models: list[str]) -> None:
        now = time.time()
        cooldown = float(self.cfg.get("model_notify_cooldown_seconds", 5))

        current = set(active_models)
        added = sorted(current - self._last_models)
        removed = sorted(self._last_models - current)

        if added and self.cfg.get("notify_on_model_start", True):
            if now - self._last_model_start_notify_ts >= cooldown:
                self.notifier.notify("Model started", "\n".join(added))
                self._last_model_start_notify_ts = now

        if removed and self.cfg.get("notify_on_model_stop", False):
            if now - self._last_model_stop_notify_ts >= cooldown:
                self.notifier.notify("Model stopped", "\n".join(removed))
                self._last_model_stop_notify_ts = now

        self._last_models = current

    def _update_icon(self, status: EndpointStatus) -> None:
        if not status.api_ok:
            self.icon.icon = ICON_RED
        elif status.busy:
            self.icon.icon = ICON_GREEN
        else:
            self.icon.icon = ICON_YELLOW
        self.icon.title = self._format_icon_title(status)

    def _run_loop(self) -> None:
        while not self._stop.is_set():
            with self._status_lock:
                cfg = self.cfg
            poll_seconds = float(cfg.get("poll_seconds", 2.0))
            try:
                status = probe_status(cfg, self._last_activity_ts)
                self._last_activity_ts = status.last_activity_ts
                self._current_status = status
                self._update_icon(status)
                self._maybe_notify_change(status)
                if status.api_ok:
                    self._maybe_notify_model_transitions(status.active_models)
                else:
                    self._last_models = set()
                log(cfg, self._format_tooltip(status))
            except Exception as exc:
                log(cfg, f"poll error: {exc!r}")
            time.sleep(poll_seconds)

    def run(self) -> None:
        if self._first_run:
            self.settings_window.open(first_run=True)
        threading.Thread(target=self._run_loop, daemon=True).start()
        self.icon.run()


def main() -> None:
    ensure_app_dir()
    MonitorApp().run()


if __name__ == "__main__":
    main()
