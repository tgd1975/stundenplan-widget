<#
.SYNOPSIS
  Baut das MSIX der Windows-App mit dem Widget-Anbieter für eine Architektur: das signierte Testpaket oder das Paket für den Store.
.DESCRIPTION
  1. dotnet publish (eigenständig, mit gesperrten Paketversionen aus der Lock-Datei)
  2. Prüft die Architektur von Startdatei und Laufzeit im Paket (PE-Kopf)
  3. Bilder des Pakets (-Bilder: Ordner, gezeichnet von den Tests, „Karten: Bilder des Pakets“) nach Assets
  4. AppxManifest.xml aus windows/paket/manifest.py
  5. makeappx pack; Profil test: signtool sign mit dem Zertifikat aus Cert:\CurrentUser\My (Fingerabdruck)
  Profil test (Vorgabe): das Testpaket der CI mit Testzertifikat. Profil store (GU-5): Identität aus Partner Center, nicht signiert –
  der Store signiert nach der Prüfung selbst. Beide Profile unterscheiden sich nur in windows/paket/identitaet.json und in der Signatur.
#>
param(
    [Parameter(Mandatory)][ValidateSet('x64', 'arm64')][string]$Architektur,
    [Parameter(Mandatory)][string]$Version,          # vier Zahlen, zum Beispiel 0.1.12.0 (Store: a.b.c.0 mit a > 0, tools/versionen.py msix)
    [ValidateSet('test', 'store')][string]$Profil = 'test',
    [string]$Fingerabdruck = '',                     # nur Profil test
    [Parameter(Mandatory)][string]$Ausgabe,
    [Parameter(Mandatory)][string]$Bilder
)
$ErrorActionPreference = 'Stop'
if ($Profil -eq 'test' -and -not $Fingerabdruck) { throw 'Das Testpaket braucht -Fingerabdruck des Testzertifikats' }
if ($Profil -eq 'store' -and $Fingerabdruck) { throw 'Das Paket für den Store wird nicht selbst signiert (-Fingerabdruck gehört nur zum Profil test)' }
if ($Profil -eq 'store' -and $Version -notmatch '^[1-9][0-9]*\.[0-9]+\.[0-9]+\.0$') { throw "Die Version fürs Store-Paket ist a.b.c.0 mit a größer 0 (Microsoft: die vierte Stelle gehört dem Store), nicht $Version" }
$windows = Split-Path -Parent $PSScriptRoot
$projekt = Join-Path $windows 'StundenplanWidget.csproj'
$arbeit = Join-Path $windows "bin\paket-$Architektur"
$inhalt = Join-Path $arbeit 'inhalt'
Remove-Item $arbeit -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Path $inhalt, $Ausgabe -Force | Out-Null

function Finde-Werkzeug([string]$name) {
    $treffer = Get-ChildItem "${env:ProgramFiles(x86)}\Windows Kits\10\bin\10.*\x64\$name" -ErrorAction SilentlyContinue |
        Sort-Object { [version]$_.Directory.Parent.Name } | Select-Object -Last 1
    if (-not $treffer) { throw "$name nicht gefunden (Windows SDK fehlt)" }
    $treffer.FullName
}

# Zwischenstände der anderen Architektur dürfen nicht wiederverwendet werden (sonst steckt eine x64-Startdatei im arm64-Paket).
Remove-Item (Join-Path $windows 'obj') -Recurse -Force -ErrorAction SilentlyContinue

Write-Host "::group::dotnet publish ($Architektur)"
dotnet publish $projekt -c Release -r "win-$Architektur" --self-contained true -p:Paket=true -p:DebugType=none -o $inhalt -p:RestoreLockedMode=true
if ($LASTEXITCODE -ne 0) { throw "dotnet publish ist fehlgeschlagen ($LASTEXITCODE)" }
Write-Host '::endgroup::'

# PE-Kopf: 0x8664 = x64, 0xAA64 = arm64
function Maschine([string]$datei) {
    $b = [System.IO.File]::ReadAllBytes($datei)
    $pe = [BitConverter]::ToInt32($b, 0x3C)
    '0x{0:X4}' -f [BitConverter]::ToUInt16($b, $pe + 4)
}
$erwartet = if ($Architektur -eq 'arm64') { '0xAA64' } else { '0x8664' }
foreach ($d in 'StundenplanWidget.exe', 'hostfxr.dll', 'coreclr.dll', 'Microsoft.Windows.Widgets.dll') {
    $pfad = Join-Path $inhalt $d
    if (-not (Test-Path $pfad)) { throw "$d fehlt im Paketinhalt" }
    $m = Maschine $pfad
    Write-Host "  $d : $m"
    if ($m -ne $erwartet) { throw "$d hat die Architektur $m, erwartet $erwartet" }
}

$assets = Join-Path $inhalt 'Assets'
New-Item -ItemType Directory -Path $assets -Force | Out-Null
Copy-Item (Join-Path $Bilder '*.png') $assets
# Alle Bilder, die das Manifest nennt, müssen da sein (sonst lehnt makeappx das Paket ab oder das Board zeigt kein Symbol).
python (Join-Path $PSScriptRoot 'manifest.py') --profil $Profil --version $Version --arch $Architektur --ausgabe (Join-Path $inhalt 'AppxManifest.xml')
if ($LASTEXITCODE -ne 0) { throw "manifest.py ist fehlgeschlagen ($LASTEXITCODE)" }
python (Join-Path $PSScriptRoot 'manifest.py') --bilder-pruefen $assets
if ($LASTEXITCODE -ne 0) { throw 'Bilder des Pakets unvollständig' }

$art = if ($Profil -eq 'store') { 'Store' } else { 'Testpaket' }
$msix = Join-Path $Ausgabe "StundenplanWidget-$art-$Architektur-$Version.msix"
Remove-Item $msix -ErrorAction SilentlyContinue
& (Finde-Werkzeug 'makeappx.exe') pack /d $inhalt /p $msix /o
if ($LASTEXITCODE -ne 0) { throw "makeappx ist fehlgeschlagen ($LASTEXITCODE)" }

if ($Profil -eq 'test') {
    & (Finde-Werkzeug 'signtool.exe') sign /fd SHA256 /sha1 $Fingerabdruck /s My $msix
    if ($LASTEXITCODE -ne 0) { throw "signtool ist fehlgeschlagen ($LASTEXITCODE)" }
}

$groesse = [math]::Round((Get-Item $msix).Length / 1MB, 1)
Write-Host "Fertig: $msix ($groesse MB)"
