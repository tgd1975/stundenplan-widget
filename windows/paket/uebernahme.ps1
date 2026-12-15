<#
.SYNOPSIS
  Prüft auf einem GitHub-Runner, was das installierte Paket von den Daten der ZIP-Fassung sieht und wohin es schreibt (GU-5, SI-6, SI-11).
.DESCRIPTION
  Die ZIP-Fassung legt ihre Daten unter %APPDATA%\StundenplanWidget ab (config.txt, Passwörter mit DPAPI, Benutzer des Kontos). Ein Paket
  mit Identität bekommt von Windows einen eigenen, privaten Speicher: Schreiben unter %APPDATA% landet in
  %LOCALAPPDATA%\Packages\<Paketfamilie>\LocalCache\Roaming. Offen war, ob das Paket vorhandene Dateien der ZIP beim Lesen sieht und ob es
  ein DPAPI-Geheimnis des Benutzers lesen kann. Das Skript legt vor dem Installieren Dateien an (Platzhalter, nichts Echtes), startet danach
  ein Programm mit der Identität des Pakets (Invoke-CommandInDesktopPackage, das sieht dieselbe Dateisicht wie unsere EXE) und vergleicht.
  Alles Gefundene steht in uebernahme.txt; die Zeile „ERGEBNIS“ am Ende fasst es zusammen. Das Skript scheitert nicht an einem Befund.
#>
param(
    [Parameter(Mandatory)][string]$Artefakte,   # Ordner mit msix und cer
    [Parameter(Mandatory)][string]$Ausgabe
)
$ErrorActionPreference = 'Continue'
New-Item -ItemType Directory -Path $Ausgabe -Force | Out-Null
$befund = Join-Path $Ausgabe 'uebernahme.txt'
Remove-Item $befund -ErrorAction SilentlyContinue
function Zeile([string]$text) { Write-Host $text; Add-Content -Path $befund -Value $text -Encoding UTF8 }
function Versuche([string]$was, [scriptblock]$block) {
    try { & $block } catch { Zeile "  FEHLER bei ${was}: $($_.Exception.GetType().Name): $($_.Exception.Message)" }
}

$arch = if ([System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture -eq 'Arm64') { 'arm64' } else { 'x64' }
Zeile "System: $([System.Environment]::OSVersion.VersionString), Architektur $arch"

# 1. Daten wie die der ZIP-Fassung anlegen (Platzhalter, nichts Echtes)
Add-Type -AssemblyName System.Security
$echt = Join-Path ([Environment]::GetFolderPath('ApplicationData')) 'StundenplanWidget'
New-Item -ItemType Directory -Path $echt -Force | Out-Null
Set-Content -Path (Join-Path $echt 'config.txt') -Value 'marker=daten-der-zip' -Encoding UTF8
$blob = [Security.Cryptography.ProtectedData]::Protect([Text.Encoding]::UTF8.GetBytes('geheimnis-der-zip'), $null, [Security.Cryptography.DataProtectionScope]::CurrentUser)
[IO.File]::WriteAllBytes((Join-Path $echt 'geheimnis.bin'), $blob)
Zeile "Angelegt (außerhalb des Pakets): $echt\config.txt und geheimnis.bin (DPAPI, aktueller Benutzer)"

# 2. Paket installieren
$msix = Get-ChildItem $Artefakte -Filter "StundenplanWidget-Testpaket-$arch-*.msix" | Select-Object -First 1
Versuche 'Zertifikat' { Import-Certificate -FilePath (Join-Path $Artefakte 'StundenplanWidget-Testpaket.cer') -CertStoreLocation 'Cert:\LocalMachine\TrustedPeople' | Out-Null }
Versuche 'Add-AppxPackage' { Add-AppxPackage -Path $msix.FullName -ErrorAction Stop; Zeile 'Paket installiert' }
$paket = Get-AppxPackage -Name 'StundenplanWidget.Testpaket'
$ergebnis = @{ identitaet = $null; liest = $null; entschluesselt = $null; schreibtPrivat = $null; schreibtEcht = $null; veraendertEcht = $null }
if ($paket) {
    $familie = $paket.PackageFamilyName
    $privat = Join-Path $env:LOCALAPPDATA "Packages\$familie\LocalCache\Roaming\StundenplanWidget"
    Zeile "Paketfamilie: $familie"

    # 3. Ein Programm mit der Identität des Pakets sieht nach und schreibt
    $ziel = Join-Path $Ausgabe 'innen.txt'
    Remove-Item $ziel -ErrorAction SilentlyContinue
    $innen = Join-Path $Ausgabe 'innen.ps1'
    Set-Content -Path $innen -Encoding UTF8 -Value @'
param([string]$Ziel)
$z = @()
Add-Type -AssemblyName System.Security
# Beweis, dass dieses Programm wirklich mit der Identität des Pakets läuft (GetCurrentPackageFullName: 0 = ja, 15700 = kein Paket)
Add-Type -Namespace Probe -Name Paket -MemberDefinition '[DllImport("kernel32.dll", CharSet = CharSet.Unicode)] public static extern int GetCurrentPackageFullName(ref int laenge, System.Text.StringBuilder name);'
$laenge = 512; $pname = New-Object System.Text.StringBuilder 512
$rc = [Probe.Paket]::GetCurrentPackageFullName([ref]$laenge, $pname)
$z += "Paketidentität des Programms: Rückgabe $rc, $(if ($rc -eq 0) { $pname.ToString() } else { 'kein Paket' })"
$ordner = Join-Path ([Environment]::GetFolderPath('ApplicationData')) 'StundenplanWidget'
$z += "APPDATA gesehen als: $ordner"
$cfg = Join-Path $ordner 'config.txt'
$z += "config.txt sichtbar: $(Test-Path $cfg)"
if (Test-Path $cfg) { $z += "config.txt Inhalt: $((Get-Content $cfg -Raw).Trim())" }
$bin = Join-Path $ordner 'geheimnis.bin'
$z += "geheimnis.bin sichtbar: $(Test-Path $bin)"
if (Test-Path $bin) {
    try {
        $klar = [Text.Encoding]::UTF8.GetString([Security.Cryptography.ProtectedData]::Unprotect([IO.File]::ReadAllBytes($bin), $null, [Security.Cryptography.DataProtectionScope]::CurrentUser))
        $z += "geheimnis.bin entschlüsselt: $($klar -eq 'geheimnis-der-zip')"
    } catch { $z += "geheimnis.bin entschlüsselt: False ($($_.Exception.GetType().Name))" }
}
try { Set-Content -Path (Join-Path $ordner 'im-paket-neu.txt') -Value 'neu' -Encoding UTF8; $z += 'im-paket-neu.txt geschrieben' } catch { $z += "Schreiben fehlgeschlagen: $($_.Exception.Message)" }
try { Add-Content -Path $cfg -Value 'ergaenzt-im-paket=1' -Encoding UTF8; $z += 'config.txt ergänzt' } catch { $z += "Ergänzen fehlgeschlagen: $($_.Exception.Message)" }
$z | Set-Content -Path $Ziel -Encoding UTF8
'@
    Versuche 'Invoke-CommandInDesktopPackage' {
        Invoke-CommandInDesktopPackage -PackageFamilyName $familie -AppId 'App' -Command 'powershell.exe' `
            -Args "-NoProfile -ExecutionPolicy Bypass -File `"$innen`" -Ziel `"$ziel`"" -ErrorAction Stop
        Zeile 'Programm mit der Identität des Pakets gestartet'
    }
    for ($i = 0; $i -lt 60 -and -not (Test-Path $ziel); $i++) { Start-Sleep -Seconds 1 }
    if (Test-Path $ziel) {
        Zeile 'Das Paket sieht (Programm innerhalb des Pakets):'
        Get-Content $ziel -Encoding UTF8 | ForEach-Object { Zeile "  $_" }
        $innenText = Get-Content $ziel -Raw -Encoding UTF8
        $ergebnis.identitaet = $innenText -match 'Rückgabe 0,'
        $ergebnis.liest = $innenText -match 'config\.txt sichtbar: True' -and $innenText -match 'marker=daten-der-zip'
        $ergebnis.entschluesselt = $innenText -match 'geheimnis\.bin entschlüsselt: True'
    } else { Zeile 'Das Programm im Paket hat nichts geschrieben (Zeitgrenze 60 s).' }

    # 4. Von außen nachsehen: wohin hat das Paket geschrieben?
    $ergebnis.schreibtEcht = Test-Path (Join-Path $echt 'im-paket-neu.txt')
    $ergebnis.schreibtPrivat = Test-Path (Join-Path $privat 'im-paket-neu.txt')
    $ergebnis.veraendertEcht = (Get-Content (Join-Path $echt 'config.txt') -Raw) -match 'ergaenzt-im-paket'
    Zeile 'Von außen (normale Dateisicht):'
    Zeile "  im-paket-neu.txt im echten Ordner: $($ergebnis.schreibtEcht)"
    Zeile "  im-paket-neu.txt im privaten Speicher ($privat): $($ergebnis.schreibtPrivat)"
    Zeile "  config.txt im echten Ordner vom Paket verändert: $($ergebnis.veraendertEcht)"
    Versuche 'Privater Speicher' {
        if (Test-Path $privat) { Get-ChildItem $privat | ForEach-Object { Zeile "  privat: $($_.Name) ($($_.Length) Byte)" } }
        else { Zeile '  der private Speicher des Pakets ist leer oder fehlt' }
    }
} else { Zeile 'Das Paket ist nicht installiert.' }

Zeile ''
Versuche 'Aufräumen' {
    if ($paket) { $paket | Remove-AppxPackage }
    Remove-Item $echt -Recurse -Force -ErrorAction SilentlyContinue
}
Zeile ("ERGEBNIS: Programm lief mit Paketidentität: {5}; das Paket liest Dateien der ZIP unter %APPDATA%: {0}; liest das DPAPI-Geheimnis der ZIP: {1}; schreibt in den privaten Speicher: {2}; schreibt in den echten Ordner: {3}; verändert die ZIP-Datei: {4}" -f `
    $ergebnis.liest, $ergebnis.entschluesselt, $ergebnis.schreibtPrivat, $ergebnis.schreibtEcht, $ergebnis.veraendertEcht, $ergebnis.identitaet)
