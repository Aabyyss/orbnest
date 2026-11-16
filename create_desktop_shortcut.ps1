# Script to create a single Desktop Shortcut with custom logo icon
$ProjectDir = "d:\AI-Powered Personal Command Center"
$BatchLauncher = Join-Path $ProjectDir "launch.bat"
$IconPath = Join-Path $ProjectDir "assets\logo.ico"
$DesktopPath = [Environment]::GetFolderPath("Desktop")

if (-not $DesktopPath -or -not (Test-Path $DesktopPath)) {
    $DesktopPath = Join-Path $env:USERPROFILE "Desktop"
}

Write-Host "Target Desktop: $DesktopPath"

# Remove the extra .url shortcut if it exists
$OldUrlShortcut = Join-Path $DesktopPath "AI Command Center (Web).url"
if (Test-Path $OldUrlShortcut) {
    Remove-Item -Path $OldUrlShortcut -Force
    Write-Host "Removed redundant shortcut: $OldUrlShortcut"
}

# Create or update the single main application shortcut
$WshShell = New-Object -ComObject WScript.Shell
$ShortcutPath = Join-Path $DesktopPath "AI Personal Command Center.lnk"
$Shortcut = $WshShell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = $BatchLauncher
$Shortcut.WorkingDirectory = $ProjectDir
$Shortcut.Description = "AI-Powered Personal Command Center"
if (Test-Path $IconPath) {
    $Shortcut.IconLocation = "$IconPath,0"
}
$Shortcut.Save()

Write-Host "Configured single desktop shortcut with custom icon: $ShortcutPath"
