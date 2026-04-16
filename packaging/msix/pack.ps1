param(
    [string]$Version = "1.0.0.0"
)

$ErrorActionPreference = "Stop"

# Resolve paths relative to this script's location
$PackagingDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$Root         = Split-Path -Parent (Split-Path -Parent $PackagingDir)
$DistDir      = Join-Path $Root "dist"
$AppBuildDir  = Join-Path $DistDir "AIMonitorTray"
$StagingDir   = Join-Path $DistDir "msix-staging"
$AssetsDir    = Join-Path $PackagingDir "Assets"
$ManifestSrc  = Join-Path $PackagingDir "AppxManifest.xml"
$OutputMsix   = Join-Path $DistDir "AIEndpointMonitorTray_$Version.msix"

# ---------------------------------------------------------------------------
# Validate version format
# ---------------------------------------------------------------------------
if ($Version -notmatch '^\d+\.\d+\.\d+\.\d+$') {
    Write-Error "Version must be in four-part format, e.g. 1.0.0.0 (got: $Version)"
    exit 1
}

# ---------------------------------------------------------------------------
# Verify the app has been built
# ---------------------------------------------------------------------------
$AppExe = Join-Path $AppBuildDir "AIMonitorTray.exe"
if (-not (Test-Path $AppExe)) {
    Write-Error "Built app not found at:`n  $AppExe`nRun .\build.ps1 from the project root first."
    exit 1
}

# ---------------------------------------------------------------------------
# Verify the manifest exists
# ---------------------------------------------------------------------------
if (-not (Test-Path $ManifestSrc)) {
    Write-Error "AppxManifest.xml not found at $ManifestSrc"
    exit 1
}

# ---------------------------------------------------------------------------
# Generate MSIX assets (scale variants)
# ---------------------------------------------------------------------------
Write-Host "Generating MSIX assets..."
py (Join-Path $Root "tools\generate_assets.py")

if (-not (Test-Path $AssetsDir)) {
    Write-Error "MSIX assets not found at $AssetsDir after running generate_assets.py"
    exit 1
}

# ---------------------------------------------------------------------------
# Find makeappx.exe from the Windows 10 SDK
# ---------------------------------------------------------------------------
$makeappx = $null
$sdkBinRoot = "C:\Program Files (x86)\Windows Kits\10\bin"
if (Test-Path $sdkBinRoot) {
    $makeappx = Get-ChildItem "$sdkBinRoot\*\x64\makeappx.exe" -ErrorAction SilentlyContinue |
        Sort-Object { [version]($_.Directory.Parent.Name) } -Descending |
        Select-Object -First 1 -ExpandProperty FullName
}
if (-not $makeappx) {
    $makeappx = Get-Command makeappx.exe -ErrorAction SilentlyContinue |
        Select-Object -ExpandProperty Source
}
if (-not $makeappx) {
    Write-Error @"
makeappx.exe not found.
Install the Windows 10 SDK:
  https://developer.microsoft.com/windows/downloads/windows-sdk/
Then re-run this script.
"@
    exit 1
}
Write-Host "Using makeappx: $makeappx"

# ---------------------------------------------------------------------------
# Set up staging folder
# ---------------------------------------------------------------------------
Write-Host "Staging MSIX contents..."
if (Test-Path $StagingDir) {
    Remove-Item -LiteralPath $StagingDir -Recurse -Force
}
New-Item -ItemType Directory -Path $StagingDir | Out-Null

# App binaries (PyInstaller onedir output)
Copy-Item -LiteralPath $AppBuildDir `
          -Destination (Join-Path $StagingDir "AIMonitorTray") `
          -Recurse

# MSIX assets (all scale variants)
Copy-Item -LiteralPath $AssetsDir `
          -Destination (Join-Path $StagingDir "Assets") `
          -Recurse

# Manifest — inject the version number into the Identity element
$manifest = Get-Content $ManifestSrc -Raw -Encoding UTF8
$manifest = $manifest -replace '(?<=<Identity[^>]*\sVersion=")[^"]*(?=")', $Version
Set-Content -Path (Join-Path $StagingDir "AppxManifest.xml") `
            -Value $manifest `
            -Encoding UTF8

# ---------------------------------------------------------------------------
# Pack
# ---------------------------------------------------------------------------
if (Test-Path $OutputMsix) {
    Remove-Item -LiteralPath $OutputMsix -Force
}

Write-Host "Packing MSIX (version $Version)..."
& $makeappx pack /d $StagingDir /p $OutputMsix

if ($LASTEXITCODE -ne 0) {
    Write-Error "makeappx failed with exit code $LASTEXITCODE"
    exit 1
}

# ---------------------------------------------------------------------------
# Done
# ---------------------------------------------------------------------------
Write-Host ""
Write-Host "=========================================="
Write-Host " MSIX ready: $OutputMsix"
Write-Host "=========================================="
Write-Host ""
Write-Host "Next steps:"
Write-Host "  1. Verify the Publisher CN in AppxManifest.xml matches Partner Center exactly."
Write-Host "  2. Go to Partner Center > Submissions > Upload packages."
Write-Host "  3. Upload $OutputMsix - the Store signs it during ingestion."
Write-Host ""
