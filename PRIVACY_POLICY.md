# Privacy Policy Draft

This privacy policy is a draft for AI Endpoint Monitor Tray. Before Microsoft Store submission, publish an up-to-date version at a public HTTPS URL and enter that URL in Partner Center.

## AI Endpoint Monitor Tray Privacy Policy

AI Endpoint Monitor Tray is an independent utility for monitoring local or remote AI model endpoints, including Ollama-compatible endpoints.

This app is not affiliated with or endorsed by Ollama.

## What the app does

The app checks whether a configured endpoint is reachable, whether models appear active, and whether optional local connection activity is present on the Windows device where the app runs.

## Information the app processes

The app may process the following information as part of its normal operation:

- the endpoint URL you configure
- local process status for compatible local runtimes
- local TCP connection counts related to the configured local endpoint port
- HTTP or HTTPS responses returned by the configured endpoint, such as version and model status data
- local configuration settings stored on your device

## How information is used

The app uses this information only to provide endpoint monitoring features, tray status, and optional notifications.

## Data sharing

The app does not intentionally send your information to the developer or any third-party analytics service.

When you configure a remote endpoint, the app sends requests directly from your device to that endpoint in order to monitor it. Any information handled by that remote endpoint is governed by the privacy practices and security controls of that endpoint operator.

## Data storage

Configuration data is stored locally on your Windows device under:

`%LOCALAPPDATA%\AIMonitorTray\config.json`

The app does not require a cloud account and does not intentionally upload configuration data to the developer.

## Security

If you monitor a remote endpoint, prefer HTTPS whenever available. HTTP sends requests without transport encryption.

## Your choices

You can:

- choose whether to monitor a local or remote endpoint
- remove or change the configured endpoint at any time
- disable notifications through app settings or Windows settings
- uninstall the app and delete the local configuration file

## Contact

Replace this section with your support contact details before submission.
