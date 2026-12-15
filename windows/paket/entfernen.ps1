<#
.SYNOPSIS
  Entfernt das Testpaket (GU-4) wieder: Paket, laufender Prozess und das Testzertifikat.
  Die Daten des Pakets (Einstellungen, Passwort im Schlüsselspeicher des Pakets) gehen mit dem Paket. Die ZIP-Fassung bleibt unberührt.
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
    $p = Get-AppxPackage -Name 'StundenplanWidget.Testpaket' -AllUsers
    # nur den Prozess des Pakets beenden, nicht die ZIP-Fassung (gleicher Programmname)
    if ($p) {
        foreach ($proz in (Get-Process -Name 'StundenplanWidget' -ErrorAction SilentlyContinue)) {
            if ($proz.Path -and $proz.Path.StartsWith($p[0].InstallLocation, [StringComparison]::OrdinalIgnoreCase)) { $proz | Stop-Process -Force }
        }
        $p | Remove-AppxPackage -AllUsers; Write-Host 'Paket entfernt.'
    } else { Write-Host 'Paket war nicht installiert.' }

    $zerts = Get-ChildItem 'Cert:\LocalMachine\TrustedPeople' | Where-Object { $_.Subject -eq 'CN=Stundenplan Widget Testpaket' }
    foreach ($z in $zerts) { Remove-Item $z.PSPath; Write-Host "Zertifikat $($z.Thumbprint) entfernt." }
    if (-not $zerts) { Write-Host 'Kein Testzertifikat gefunden.' }
} catch {
    Write-Host "FEHLER: $($_.Exception.Message)" -ForegroundColor Red
}
Read-Host 'Zum Beenden Eingabetaste drücken'
