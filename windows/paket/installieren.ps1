<#
.SYNOPSIS
  Installiert das Testpaket (Windows-App mit Widget-Anbieter, GU-4) auf einem Windows-11-PC im Entwicklermodus.
.DESCRIPTION
  1. Vertraut dem Testzertifikat (nur dem öffentlichen Teil, .cer) im Speicher „Vertrauenswürdige Personen“ des Rechners.
  2. Installiert das MSIX zur Architektur dieses PCs (x64 oder arm64).
  Rückgängig machen: entfernen.ps1. Das Testpaket ist eine eigene Installation neben der ZIP-Fassung. Gemessen in der CI (uebernahme.ps1,
  GU-5): Ein Programm im Paket sieht die Dateien der ZIP unter %APPDATA%\StundenplanWidget, entschlüsselt deren DPAPI-Geheimnis und schreibt
  in denselben Ordner. Das Testpaket übernimmt die Zugänge der ZIP danach ohne Umweg, ändert aber auch deren Dateien (windows/paket/README.md, „Daten der
  ZIP“); für die EXE im Paket ist das am echten PC zu bestätigen.
  Das Skript fordert bei Bedarf Administratorrechte an (nötig für den Zertifikatsspeicher des Rechners).
#>
$ErrorActionPreference = 'Stop'
$neuesZertifikat = $null

$istAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $istAdmin) {
    Write-Host 'Starte mit Administratorrechten neu ...'
    Start-Process -FilePath (Get-Process -Id $PID).Path -Verb RunAs -Wait `
        -ArgumentList '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`""
    return
}

try {
    $arch = if ([System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture -eq 'Arm64') { 'arm64' } else { 'x64' }
    $msix = Get-ChildItem $PSScriptRoot -Filter "StundenplanWidget-Testpaket-$arch-*.msix" | Sort-Object Name | Select-Object -Last 1
    $cer = Join-Path $PSScriptRoot 'StundenplanWidget-Testpaket.cer'
    if (-not $msix) { throw "Kein MSIX für $arch neben dem Skript gefunden" }
    if (-not (Test-Path $cer)) { throw 'StundenplanWidget-Testpaket.cer fehlt neben dem Skript' }

    $entwickler = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\AppModelUnlock' -ErrorAction SilentlyContinue
    if (-not $entwickler -or $entwickler.AllowDevelopmentWithoutDevLicense -ne 1) {
        Write-Warning 'Der Entwicklermodus ist nicht eingeschaltet (Einstellungen > System > Für Entwickler). Die Installation klappt eventuell trotzdem.'
    }

    Write-Host "Vertraue dem Testzertifikat: $cer"
    $z = Import-Certificate -FilePath $cer -CertStoreLocation 'Cert:\LocalMachine\TrustedPeople'
    $neuesZertifikat = $z
    Write-Host "  Fingerabdruck $($z.Thumbprint)"

    Get-Process -Name 'StundenplanWidget' -ErrorAction SilentlyContinue | Stop-Process -Force
    $alt = Get-AppxPackage -Name 'StundenplanWidget.Testpaket'
    if ($alt) { Write-Host "Entferne die bisherige Fassung $($alt.Version) ..."; $alt | Remove-AppxPackage }

    Write-Host "Installiere $($msix.Name) ..."
    Add-AppxPackage -Path $msix.FullName
    $p = Get-AppxPackage -Name 'StundenplanWidget.Testpaket'
    Write-Host "Installiert: $($p.PackageFullName)"
    Write-Host ''
    Write-Host 'Weiter: Win+W drücken, im Board oben rechts auf „+“ (Widgets hinzufügen), ganz unten die „Stundenplan“-Widgets suchen.'
    Write-Host 'Danach in der README (windows\paket\README.md, „Am echten PC“) nachlesen, was zu prüfen und zu fotografieren ist.'
} catch {
    Write-Host "FEHLER: $($_.Exception.Message)" -ForegroundColor Red
    if ($neuesZertifikat) {
        Remove-Item "Cert:\LocalMachine\TrustedPeople\$($neuesZertifikat.Thumbprint)" -ErrorAction SilentlyContinue
        Write-Host 'Das Testzertifikat wurde wieder entfernt, weil die Installation scheiterte.'
    }
}
Read-Host 'Zum Beenden Eingabetaste drücken'
