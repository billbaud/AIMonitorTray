# Store Readiness Report

## Current assessment

The app is closer to Store-ready after the repo changes in this pass, but it is not fully submission-ready yet.

The biggest remaining risk is branding and positioning. Using `Ollama` as the primary public product name creates avoidable trademark and affiliation risk for an independent utility. The safer path is to use a generic Store-facing name such as `AI Endpoint Monitor Tray` and describe Ollama as a supported third-party runtime or API target.

The most important packaging fix was also required: the MSIX template now declares the restricted `runFullTrust` capability, which Microsoft documents as required for packaged desktop apps that use full trust.

## Recommended positioning

Preferred strategy:

- Store title: `AI Endpoint Monitor Tray`
- Store subtitle: `Independent tray monitor for local and remote AI endpoints`
- Mention `Ollama-compatible endpoints` in descriptions and in-app text
- Include a plain disclaimer: `This app is an independent utility and is not affiliated with or endorsed by Ollama.`

Fallback strategy:

- Keep `Ollama Monitor Tray` only if you are comfortable with elevated review and trademark risk
- If you keep that name, place the independence disclaimer very early in the Store description, README, and About text

## Risk list

### High

- `Ollama` as the primary public app name
  - Why: Microsoft Store policy requires accurate representation and says a product may not use a name or icon similar to another product or claim to be from an entity without permission.
  - Practical recommendation: use a generic Store-facing title and describe Ollama as a supported target rather than the product identity.

- No hosted privacy policy URL yet
  - Why: Microsoft Store policy requires a privacy policy when a product accesses, collects, or transmits personal information, and specifically notes Desktop Bridge products must always have privacy policies.
  - Practical recommendation: publish a privacy policy at a public HTTPS URL before submission and enter it in Partner Center.

### Medium

- Store metadata could still imply exclusive affiliation if wording stays too Ollama-centric
  - Why: even when technically accurate, repeated use of the third-party brand in the title, descriptions, and UI can read as official or endorsed.
  - Practical recommendation: use neutral wording such as `endpoint`, `local runtime`, and `Ollama-compatible` where possible.

- MSIX template originally lacked `runFullTrust`
  - Why: Microsoft Learn says Store submissions for packaged desktop apps that declare `runFullTrust` require extra review, and that capability is required for this full-trust packaging model.
  - Practical recommendation: keep the updated manifest template and be ready to answer the restricted-capability questions in Partner Center.

- Certification testability for remote or dependent services
  - Why: Store policy requires products to be testable and says server-dependent apps must have a functional server for verification.
  - Practical recommendation: provide simple certification notes that explain how to test with a default local endpoint or provide a demo endpoint.

- Plain HTTP support for remote endpoints
  - Why: supporting HTTP is not automatically disallowed, but reviewers may view unencrypted remote monitoring as a security or privacy concern if it is not explained clearly.
  - Practical recommendation: prefer HTTPS in Store wording and privacy text, and describe HTTP as local or compatibility-oriented.

### Low

- `internetClient` in the manifest
  - Why: the app does make outbound HTTP or HTTPS requests, so the declaration is understandable, although full-trust desktop apps rely mainly on `runFullTrust`.
  - Practical recommendation: keep it unless you later confirm you want a stricter minimal capability set.

- Tray/background behavior
  - Why: tray utilities are acceptable, but the app should remain functional when notifications are disabled and must not depend on custom installers in Store distribution.
  - Practical recommendation: keep behavior simple and document that Store install, update, and uninstall should come from MSIX and the Store, not custom scripts.

## Reference audit

### Safe

- Internal code references to `ollama` for process detection or CLI fallback
  - Example: `resolve_ollama_command`, `is_ollama_process_running`
  - Reason: these describe supported compatibility behavior rather than Store-facing branding

- README references to `ollama.exe` as an optional CLI fallback
  - Reason: factual and operational

### Should be softened

- UI labels such as `Ollama API URL`
  - Updated to `Endpoint URL`

- Notifications such as `Ollama status changed`
  - Updated to `Endpoint status changed`

- README wording that framed the product as exclusively an Ollama tool
  - Updated to position the app as an independent endpoint monitor with Ollama compatibility

### Should be renamed

- Store-facing title and display name
  - Recommended: `AI Endpoint Monitor Tray`

### Potential trademark or affiliation risk

- `Ollama Monitor Tray` as the public product identity
- any future use of Ollama logos, mascots, or official brand styling
- any Store description that says or implies `official`, `for Ollama`, `partnered with`, or similar language

## Exact wording

### About dialog text

`AI Endpoint Monitor Tray`

`Independent Windows tray utility for monitoring local or remote AI model endpoints, including Ollama-compatible endpoints.`

`This app does not bundle or redistribute Ollama.`

`This app is an independent utility and is not affiliated with or endorsed by Ollama.`

### Store title

`AI Endpoint Monitor Tray`

### Store subtitle

`Independent tray monitor for local and remote AI endpoints`

### Store short description

`Independent Windows tray utility for monitoring local or remote AI model endpoints, including Ollama-compatible endpoints.`

### Store full description

`AI Endpoint Monitor Tray is an independent Windows tray utility for monitoring local or remote AI model endpoints, including Ollama-compatible endpoints.`

`It can monitor a default local endpoint, a custom local host or port, or a remote endpoint over HTTP or HTTPS. The app shows endpoint reachability, active model status, optional model start or stop notifications, and optional local connection activity for local installations.`

`This app does not bundle or redistribute Ollama. This app is an independent utility and is not affiliated with or endorsed by Ollama.`

### README first-paragraph wording

`AI Endpoint Monitor Tray is an independent Windows tray app for monitoring local or remote AI model endpoints, including Ollama-compatible endpoints.`

`This project is not affiliated with or endorsed by Ollama. It does not bundle or redistribute Ollama.`

## File changes made in this pass

- [README.md](README.md)
  - Repositioned the app as an independent endpoint monitor
  - Added explicit non-affiliation wording
  - Added Store-facing title and short-description guidance
  - Added privacy-policy reminder

- [main.py](main.py)
  - Changed the visible app title to `AI Endpoint Monitor Tray`
  - Softened user-facing labels and notifications
  - Added an About dialog with an explicit independence disclaimer

- [config.example.json](config.example.json)
  - Updated the sample toast app ID to the generic app ID

- [packaging/msix/Package.appxmanifest.template](packaging/msix/Package.appxmanifest.template)
  - Changed visible display name and description to generic wording
  - Added the restricted `runFullTrust` capability

- [packaging/msix/README.md](packaging/msix/README.md)
  - Added Store-positioning guidance and non-affiliation wording
  - Clarified that PowerShell installer scripts are not part of Store distribution

- [install.ps1](install.ps1)
  - Updated visible installer wording to the generic product name
  - Added the non-affiliation disclaimer to the install summary

- [PRIVACY_POLICY.md](PRIVACY_POLICY.md)
  - Added a draft privacy policy suitable for hosting before submission

## Remaining submission checklist

- Reserve the final Store app name in Partner Center
- Decide whether to keep any internal `OllamaMonitorTray` file or folder names or rename them before final packaging
- Host the privacy policy at a public HTTPS URL
- Prepare certification notes explaining how reviewers can test the endpoint monitoring workflow
- Avoid Ollama logos or official brand styling in Store images
- Verify final Store metadata stays generic and independent

## Sources

- Microsoft Store policy archive, including accurate representation, privacy policy, capabilities, testability, and notification guidance:
  - https://learn.microsoft.com/en-us/windows/apps/publish/store-policy-archive/store-policy-7-12
- Microsoft Learn on publishing packaged desktop apps and the `runFullTrust` restricted capability:
  - https://learn.microsoft.com/en-us/windows/apps/desktop/modernize/desktop-to-uwp-distribute
- Microsoft Learn on manifest capability declarations:
  - https://learn.microsoft.com/en-us/uwp/schemas/appxpackage/how-to-specify-capabilities-in-a-package-manifest
- Ollama public Terms page reviewed for publicly available legal text; no public trademark or brand-usage guideline was identified during this pass:
  - https://ollama.com/terms
