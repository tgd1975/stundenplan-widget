<#
.SYNOPSIS
  Sammelt, was nach dem Ausprobieren gebraucht wird: das Protokoll der Probe, Windows-Version, Skalierung und Bildschirm.
  Schreibt probe-bericht.txt auf den Schreibtisch. Enthält keine persönlichen Daten.
#>
$ErrorActionPreference = 'Continue'
Add-Type -AssemblyName System.Windows.Forms
Add-Type @'
using System;
using System.Runtime.InteropServices;
public static class Dpi { [DllImport("user32.dll")] public static extern bool SetProcessDPIAware(); }
'@
[void][Dpi]::SetProcessDPIAware()

$ziel = Join-Path ([Environment]::GetFolderPath('Desktop')) 'probe-bericht.txt'
$z = New-Object System.Collections.Generic.List[string]
$z.Add("Bericht $(Get-Date -Format 'yyyy-MM-dd HH:mm')")
$os = Get-CimInstance Win32_OperatingSystem
$z.Add("Windows: $($os.Caption) $($os.Version) $($os.OSArchitecture)")
$z.Add('Widgets-Paket: ' + ((Get-AppxPackage -Name 'MicrosoftWindows.Client.WebExperience' | ForEach-Object { $_.Version }) -join ', '))
$dpi = (Get-ItemProperty 'HKCU:\Control Panel\Desktop\WindowMetrics' -ErrorAction SilentlyContinue).AppliedDPI
$z.Add("Skalierung (AppliedDPI): $dpi  = $([math]::Round($dpi / 96 * 100)) %")
foreach ($s in [System.Windows.Forms.Screen]::AllScreens) { $z.Add("Bildschirm $($s.DeviceName): $($s.Bounds.Width) x $($s.Bounds.Height) Pixel, Hauptbildschirm: $($s.Primary)") }
$p = Get-AppxPackage -Name 'StundenplanWidget.Probe'
if ($p) {
    $z.Add("Probe: $($p.PackageFullName)")
    $log = Join-Path $env:LOCALAPPDATA "Packages\$($p.PackageFamilyName)\LocalState\probe.log"
    $z.Add('--- %LOCALAPPDATA%\Packages\' + $p.PackageFamilyName + '\LocalState\probe.log ---')
    if (Test-Path $log) { $z.AddRange([string[]](Get-Content $log -Tail 300)) } else { $z.Add('(noch kein Protokoll: das Board hat den Anbieter noch nicht gestartet)') }
} else { $z.Add('Probe ist nicht installiert') }
$z | Set-Content -Path $ziel -Encoding UTF8
Write-Host "Geschrieben: $ziel"
Read-Host 'Zum Beenden Eingabetaste drücken'
