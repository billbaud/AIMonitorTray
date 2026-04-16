param(
    [switch]$BuildFirst,
    [switch]$LaunchAfter,
    [switch]$NoLaunch,
    [switch]$NoPause
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$DistRoot = Join-Path $Root "dist\AIMonitorTray"
$InstallRoot = Join-Path $env:LOCALAPPDATA "Programs\AIMonitorTray"
$ExePath = Join-Path $InstallRoot "AIMonitorTray.exe"
$StartMenuDir = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs"
$ShortcutPath = Join-Path $StartMenuDir "AI Endpoint Monitor Tray.lnk"
$DidLaunch = $false

if (-not $LaunchAfter -and -not $NoLaunch) {
    $LaunchAfter = $true
}

function Get-NotifyIconEntry {
    $base = 'HKCU:\Control Panel\NotifyIconSettings'
    if (-not (Test-Path $base)) {
        return $null
    }

    Get-ChildItem $base | Where-Object {
        $props = Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue
        $props.ExecutablePath -eq $ExePath
    } | Select-Object -First 1
}

function Promote-NotifyIcon {
    $entry = Get-NotifyIconEntry
    if (-not $entry) {
        return $false
    }

    $props = Get-ItemProperty $entry.PSPath -ErrorAction SilentlyContinue
    if ($props.IsPromoted -ne 1) {
        New-ItemProperty -Path $entry.PSPath -Name IsPromoted -PropertyType DWord -Value 1 -Force | Out-Null
        return $true
    }

    return $false
}

Write-Host "Checking for an existing running copy..."
$Running = Get-Process -Name "AIMonitorTray" -ErrorAction SilentlyContinue
if ($Running) {
    Write-Host "Stopping existing AI Endpoint Monitor Tray process..."
    $Running | Stop-Process -Force
    Start-Sleep -Seconds 2
}

if ($BuildFirst) {
    Write-Host "Building app..."
    powershell -ExecutionPolicy Bypass -File (Join-Path $Root "build.ps1")
}

if (-not (Test-Path $DistRoot)) {
    throw "Build output not found at $DistRoot. Run .\build.ps1 first or use -BuildFirst."
}

Write-Host "Installing to $InstallRoot"
if (Test-Path $InstallRoot) {
    Remove-Item -LiteralPath $InstallRoot -Recurse -Force
}
New-Item -ItemType Directory -Path $InstallRoot | Out-Null
Copy-Item -Path (Join-Path $DistRoot "*") -Destination $InstallRoot -Recurse -Force

Write-Host "Creating Start Menu shortcut..."
$wshell = New-Object -ComObject WScript.Shell
$shortcut = $wshell.CreateShortcut($ShortcutPath)
$shortcut.TargetPath = $ExePath
$shortcut.WorkingDirectory = $InstallRoot
$shortcut.IconLocation = "$ExePath,0"
$shortcut.Save()

Write-Host "Installed executable: $ExePath"
Write-Host "Start Menu shortcut: $ShortcutPath"

if ($LaunchAfter) {
    Write-Host "Launching app..."
    Start-Process -FilePath $ExePath -WorkingDirectory $InstallRoot
    $DidLaunch = $true

    Start-Sleep -Seconds 3
    $promoted = Promote-NotifyIcon
    if ($promoted) {
        Write-Host "Promoted tray icon to the visible notification area."
        Get-Process -Name "AIMonitorTray" -ErrorAction SilentlyContinue | Stop-Process -Force
        Start-Sleep -Seconds 1
        Start-Process -FilePath $ExePath -WorkingDirectory $InstallRoot
    }
}

$Summary = @(
    "AI Endpoint Monitor Tray is installed.",
    "",
    "Installed to:",
    $InstallRoot,
    "",
    "The app is a tray app, so it does not open a normal window.",
    "Look for the AI Endpoint Monitor Tray icon in the Windows system tray.",
    "",
    "This app is an independent utility and is not affiliated with or endorsed by Ollama."
)

if ($DidLaunch) {
    $Summary += ""
    $Summary += "The app was launched for you."
}

$SummaryText = $Summary -join [Environment]::NewLine
Write-Host ""
Write-Host $SummaryText

if (-not $NoPause) {
    try {
        Add-Type -AssemblyName System.Windows.Forms
        [System.Windows.Forms.MessageBox]::Show(
            $SummaryText,
            "AI Endpoint Monitor Tray Installer",
            [System.Windows.Forms.MessageBoxButtons]::OK,
            [System.Windows.Forms.MessageBoxIcon]::Information
        ) | Out-Null
    } catch {
    }
}

if (-not $NoPause) {
    Write-Host ""
    Read-Host "Press Enter to close"
}
