param(
    [switch]$OneFile,
    [string]$Version = "1.0.0"
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$AssetsDir = Join-Path $Root "assets"
$DistDir = Join-Path $Root "dist"
$BuildDir = Join-Path $Root "build"
$IconPath = Join-Path $AssetsDir "app.ico"

Write-Host "Generating icon assets..."
py (Join-Path $Root "tools\generate_assets.py")

Write-Host "Cleaning previous build output..."
if (Test-Path $DistDir) {
    Remove-Item -LiteralPath $DistDir -Recurse -Force
}
if (Test-Path $BuildDir) {
    Remove-Item -LiteralPath $BuildDir -Recurse -Force
}

$pyArgs = @(
    "-m",
    "PyInstaller",
    "--noconfirm",
    "--clean",
    "--windowed",
    "--name",
    "AIMonitorTray",
    "--icon",
    $IconPath,
    "--collect-submodules",
    "win11toast",
    (Join-Path $Root "main.py")
)

if (-not $OneFile) {
    $pyArgs += "--onedir"
} else {
    $pyArgs += "--onefile"
}

Write-Host "Running PyInstaller (version $Version)..."
py @pyArgs

if ($OneFile) {
    $OutputPath = Join-Path $DistDir "AIMonitorTray.exe"
} else {
    $OutputPath = Join-Path $DistDir "AIMonitorTray"
}

Write-Host ""
Write-Host "Build complete."
Write-Host "Output: $OutputPath"

# ---------------------------------------------------------------------------
# MSIX staging (optional — run manually or add -Package to automate)
# ---------------------------------------------------------------------------
# To build an MSIX package for the Microsoft Store:
#
#   1. Edit packaging\msix\Package.appxmanifest.template and replace:
#        REPLACE_PUBLISHER_ID  — your Partner Center publisher identity
#        REPLACE_COMPANY_NAME  — your display name
#        REPLACE_VERSION       — four-part version matching $Version (e.g. 1.0.0.0)
#
#   2. Create a staging folder, e.g. .\dist\msix-staging\, with this layout:
#        msix-staging\
#          AppxManifest.xml          (filled-in manifest)
#          Assets\                   (all files from packaging\msix\Assets\)
#          AIMonitorTray\        (PyInstaller onedir output)
#
#   3. Run makeappx.exe to pack:
#        makeappx pack /d .\dist\msix-staging /p .\dist\AIEndpointMonitorTray_$Version.msix
#
#   4. Sign with signtool.exe (sideload / dev cert) or submit unsigned to the
#      Store (Store signing is applied automatically during ingestion):
#        signtool sign /fd SHA256 /a .\dist\AIEndpointMonitorTray_$Version.msix
#
#   See packaging\msix\README.md for full instructions.
# ---------------------------------------------------------------------------
