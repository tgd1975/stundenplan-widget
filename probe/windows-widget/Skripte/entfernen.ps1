<#
.SYNOPSIS
  Entfernt die Probe (GU-1) wieder: Paket, laufender Prozess und das Testzertifikat.
#>
$ErrorActionPreference = 'Stop'

$istAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $istAdmin) {
    Write-Host 'Starte mit Administratorrechten neu ...'
    Start-Process -FilePath (Get-Process -Id $PID).Path -Verb RunAs -Wait `
        -ArgumentList '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`""
    return
}

try {
    Get-Process -Name 'ProbeWidget' -ErrorAction SilentlyContinue | Stop-Process -Force
    $p = Get-AppxPackage -Name 'StundenplanWidget.Probe' -AllUsers
    if ($p) { $p | Remove-AppxPackage -AllUsers; Write-Host 'Paket entfernt.' } else { Write-Host 'Paket war nicht installiert.' }

    $zerts = Get-ChildItem 'Cert:\LocalMachine\TrustedPeople' | Where-Object { $_.Subject -eq 'CN=Stundenplan Widget Probe' }
    foreach ($z in $zerts) { Remove-Item $z.PSPath; Write-Host "Zertifikat $($z.Thumbprint) entfernt." }
    if (-not $zerts) { Write-Host 'Kein Testzertifikat gefunden.' }
} catch {
    Write-Host "FEHLER: $($_.Exception.Message)" -ForegroundColor Red
}
Read-Host 'Zum Beenden Eingabetaste drücken'
