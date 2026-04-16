# AI Endpoint Monitor Tray

AI Endpoint Monitor Tray is an independent Windows tray app for monitoring local or remote AI model endpoints, including Ollama-compatible endpoints.

This project is not affiliated with or endorsed by Ollama. It does not bundle or redistribute Ollama.

The app can monitor:

- a default local Ollama-compatible endpoint on `http://127.0.0.1:11434`
- a local endpoint on a custom host or port
- a remote endpoint over HTTP or HTTPS

It shows:

- whether the configured endpoint is reachable
- whether models are currently active
- optional model start and stop notifications
- optional local active-session and listener counts for local installations

## Running from source

1. Install Python 3.11+ on Windows.
2. Install dependencies:

```powershell
py -m pip install -r requirements.txt
```

3. Start the tray app:

```powershell
py .\main.py
```

The app stores its live configuration in:

`%LOCALAPPDATA%\AIMonitorTray\config.json`

If you have an older `config.json` beside `main.py`, it will be migrated automatically the first time this version runs.

## Configuration

Use the tray menu and choose `Settings...`.

Important fields:

- `Endpoint URL`: Leave blank to auto-detect a local AI model server from the `OLLAMA_HOST` environment variable or the default localhost port (11434).
- `Poll seconds`: How often the tray app refreshes status.
- `Runtime CLI path (optional)`: Optional path to the AI runtime executable (e.g. `ollama.exe`) used as a fallback for model detection when the API is unavailable.

Connection-count note:

- `Client sessions` means active `ESTABLISHED` local TCP sessions to the monitored local endpoint port.
- `Listeners` means the server's own listening sockets on that port.
- The app no longer treats listening sockets by themselves as active client usage.

## Building a distributable app

Install build dependencies:

```powershell
py -m pip install -r requirements-build.txt
```

Build the desktop app:

```powershell
.\build.ps1
```

That script will:

- generate icon assets
- create a packaged desktop build with PyInstaller

The output goes to `dist\AIMonitorTray\`.

To install the built app for the current user:

```powershell
.\install.ps1 -LaunchAfter
```

That copies the packaged app into `%LOCALAPPDATA%\Programs\AIMonitorTray` and creates a Start Menu shortcut.

If you prefer to double-click an installer entry point from Explorer, use:

```powershell
.\install.cmd
```

The local PowerShell installer is for development and testing only. Microsoft Store installs, updates, and uninstalls are handled by MSIX and the Store platform rather than these scripts.

## Microsoft Store / MSIX

The repo includes packaging scaffolding under [packaging/msix/README.md](packaging/msix/README.md) and [packaging/msix/Package.appxmanifest.template](packaging/msix/Package.appxmanifest.template).

Before Store submission, you still need to:

- reserve an app name in Partner Center
- replace the placeholder package identity values with your Store identity
- provide a hosted privacy policy URL in Partner Center
- sign the package with the correct certificate
- test the packaged app on a clean Windows machine

Recommended Store-facing positioning:

- Title: `AI Endpoint Monitor Tray`
- Subtitle: `Independent tray monitor for local and remote AI endpoints`
- Short description: `Independent Windows tray utility for monitoring local or remote AI model endpoints, including Ollama-compatible endpoints.`

For a fuller audit and draft Store wording, see [STORE_READINESS.md](STORE_READINESS.md) and [PRIVACY_POLICY.md](PRIVACY_POLICY.md).
