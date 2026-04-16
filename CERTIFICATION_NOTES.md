# Certification Notes — AI Endpoint Monitor Tray

These notes are intended for Microsoft Store reviewers to help test the app
efficiently without needing a pre-configured AI model server.

---

## What the app does

AI Endpoint Monitor Tray is an independent Windows system-tray utility that
polls a local or remote HTTP/HTTPS endpoint to check whether an
Ollama-compatible AI model server is reachable, and whether any models are
currently running. It displays a colour-coded tray icon and sends optional
Windows toast notifications when the status changes.

The app does **not** bundle, install, or require Ollama or any other AI
runtime. Monitoring functionality is fully testable using any HTTP server
(see the no-dependency test procedure below).

---

## Capabilities declared and why

| Capability | Reason |
|---|---|
| `runFullTrust` | Required for packaged desktop (Desktop Bridge) apps — the app runs as a normal Win32 process |
| `internetClient` | The app makes outbound HTTP/HTTPS requests to the configured endpoint |

No data is sent to any third-party server. All network requests go only to
the endpoint URL configured by the user (default: `http://127.0.0.1:11434`).

---

## How to test — no AI runtime required

The tray icon and all notification logic can be exercised without Ollama
installed, using any local HTTP server.

### Option A — Python one-liner (simplest)

Open a terminal and run:

```
python -m http.server 11434
```

Launch the app. The tray icon will turn **yellow** (endpoint reachable,
no active models). All menu items and the Settings window are functional.

### Option B — Review with default auto-detect (offline state)

Launch the app without any server running. The tray icon shows **red**
(endpoint unreachable). Open **Settings** from the tray menu to confirm
the UI is accessible. Use **Test connection** to probe the current endpoint.

### Option C — With Ollama installed (optional)

If Ollama is available, install it from https://ollama.com, start a model
with `ollama run <model>`, and verify that:
- The tray icon turns **green** while the model is active.
- The tray tooltip shows the model name.
- A toast notification fires when the model starts (if notifications are enabled).

---

## Key functional paths to verify

1. **Tray icon colours** — red (down), yellow (up / idle), green (up / busy).
2. **Settings window** — opens from the tray menu; saves and reloads config.
3. **Test connection button** — shows a result message box in the Settings window.
4. **About dialog** — opens from the tray menu; contains the independence disclaimer.
5. **Notifications** — trigger a status change (start/stop the HTTP server) and
   confirm a toast appears (requires notifications to be enabled in Windows Settings).
6. **Quit** — app exits cleanly from the tray menu.

---

## Install and uninstall

- **Install:** via the MSIX package through the Store or `Add-AppxPackage`.
- **Uninstall:** via Windows Settings → Apps, or `Remove-AppxPackage`.
- The app stores its config in `%LOCALAPPDATA%\AIMonitorTray\config.json`.
  This folder is **not** removed on uninstall (standard user-data behaviour).
  Reviewers may delete it manually after testing.

---

## Network behaviour

- All outbound requests are to the single endpoint URL in config (default: localhost).
- Request paths polled: `/api/version`, `/api/tags`, `/api/ps`.
- Timeout per request: 1.5 seconds.
- No data is collected, transmitted, or logged to any external service.
- If the endpoint is on localhost, no traffic leaves the machine.

---

## First-run behaviour

On first launch (no `config.json` present), the Settings window opens
automatically so the user can confirm or change the endpoint. This is
intentional and not a crash or hang.

---

## Independence disclaimer

This app is an independent utility and is not affiliated with or endorsed by
Ollama or any AI model provider. It does not bundle or redistribute any AI
runtime.
