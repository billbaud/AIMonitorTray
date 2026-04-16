# MSIX Packaging Notes

This folder contains a template manifest for packaging the PyInstaller output as an MSIX for Microsoft Store submission.

Recommended Store-facing product positioning for submission:

- Display name: `AI Endpoint Monitor Tray`
- Subtitle: `Independent tray monitor for local and remote AI endpoints`
- Short description: `Independent Windows tray utility for monitoring local or remote AI model endpoints, including Ollama-compatible endpoints.`
- Disclaimer: `This app is an independent utility and is not affiliated with or endorsed by Ollama.`

## Expected flow

1. Build the desktop app:

```powershell
.\build.ps1
```

2. Generate icon assets if needed:

```powershell
py .\tools\generate_assets.py
```

3. Copy the PyInstaller output into your MSIX packaging staging folder.

4. Replace the placeholder values in `Package.appxmanifest.template`:

- package name
- publisher
- publisher display name
- version
- executable path if you change the build layout

5. Create the `.msix` with the Windows SDK packaging tools or the MSIX Packaging Tool.

Typical command-line tooling:

- `makeappx.exe` to pack the folder
- `signtool.exe` to sign the package

## Submission notes

- The manifest template now includes the restricted `runFullTrust` capability because the app is packaged as a full-trust desktop tray process.
- If you submit a full-trust packaged desktop app to the Store, Microsoft asks additional questions about the restricted capability during submission.
- The local PowerShell installer scripts in this repo are for development and local testing only. Microsoft Store installation, updating, repair, and uninstall behavior should come from the MSIX package and Store platform rather than custom install actions.
- Do not use Ollama logos or imply official affiliation in Store assets or descriptions unless you have explicit permission.
- Provide a hosted privacy policy URL in Partner Center before submission.

## Important

For an actual Microsoft Store submission, the package identity must match the values reserved in Partner Center. Do not submit with the placeholder identity from this template.
