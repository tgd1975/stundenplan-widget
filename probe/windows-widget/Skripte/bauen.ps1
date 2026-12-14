<#
.SYNOPSIS
  Baut und signiert das MSIX der Probe für eine Architektur.
.DESCRIPTION
  1. dotnet publish (eigenständig, mit gesperrten Paketversionen aus packages.lock.json)
  2. Bilder des Pakets zeichnen (die x64-Fassung ruft ProbeWidget.exe --assets; für arm64 werden sie übernommen)
  3. AppxManifest.xml mit Version und Architektur ins Paketverzeichnis legen
  4. makeappx pack, signtool sign mit dem Zertifikat aus Cert:\CurrentUser\My (Fingerabdruck)
#>
param(
    [Parameter(Mandatory)][ValidateSet('x64', 'arm64')][string]$Architektur,
    [Parameter(Mandatory)][string]$Version,
    [Parameter(Mandatory)][string]$Fingerabdruck,
    [Parameter(Mandatory)][string]$Ausgabe,
    [string]$Bilder   # fertige Paketbilder (Ordner); ohne Angabe zeichnet die x64-Fassung sie
)
$ErrorActionPreference = 'Stop'
$wurzel = Split-Path -Parent $PSScriptRoot
$projekt = Join-Path $wurzel 'ProbeWidget.csproj'
$arbeit = Join-Path $wurzel "bin\paket-$Architektur"
$veroeffentlicht = Join-Path $arbeit 'inhalt'
Remove-Item $arbeit -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Path $veroeffentlicht, $Ausgabe -Force | Out-Null

function Finde-Werkzeug([string]$name) {
    $treffer = Get-ChildItem "${env:ProgramFiles(x86)}\Windows Kits\10\bin\10.*\x64\$name" -ErrorAction SilentlyContinue |
        Sort-Object { [version]$_.Directory.Parent.Name } | Select-Object -Last 1
    if (-not $treffer) { throw "$name nicht gefunden (Windows SDK fehlt)" }
    $treffer.FullName
}

Write-Host "::group::dotnet publish ($Architektur)"
dotnet publish $projekt -c Release -r "win-$Architektur" -o $veroeffentlicht -p:RestoreLockedMode=true
if ($LASTEXITCODE -ne 0) { throw "dotnet publish ist fehlgeschlagen ($LASTEXITCODE)" }
Write-Host '::endgroup::'

$assets = Join-Path $veroeffentlicht 'Assets'
if ($Bilder) {
    Copy-Item $Bilder $assets -Recurse
} elseif ($Architektur -eq 'x64') {
    $p = Start-Process -FilePath (Join-Path $veroeffentlicht 'ProbeWidget.exe') -ArgumentList '--assets', "`"$assets`"" -Wait -PassThru
    if ($p.ExitCode -ne 0 -or -not (Test-Path (Join-Path $assets 'StoreLogo.png'))) { throw "Paketbilder konnten nicht gezeichnet werden (Exit $($p.ExitCode))" }
} else {
    throw 'Für arm64 den Ordner mit den Paketbildern über -Bilder angeben'
}

$manifest = Get-Content (Join-Path $wurzel 'Paket\AppxManifest.xml') -Raw -Encoding UTF8
$manifest = $manifest.Replace('@VERSION@', $Version).Replace('@ARCH@', $Architektur)
[System.IO.File]::WriteAllText((Join-Path $veroeffentlicht 'AppxManifest.xml'), $manifest, (New-Object System.Text.UTF8Encoding($false)))

$msix = Join-Path $Ausgabe "StundenplanWidget-Probe-$Architektur-$Version.msix"
Remove-Item $msix -ErrorAction SilentlyContinue
& (Finde-Werkzeug 'makeappx.exe') pack /d $veroeffentlicht /p $msix /o
if ($LASTEXITCODE -ne 0) { throw "makeappx ist fehlgeschlagen ($LASTEXITCODE)" }

& (Finde-Werkzeug 'signtool.exe') sign /fd SHA256 /sha1 $Fingerabdruck /s My $msix
if ($LASTEXITCODE -ne 0) { throw "signtool ist fehlgeschlagen ($LASTEXITCODE)" }

$groesse = [math]::Round((Get-Item $msix).Length / 1MB, 1)
Write-Host "Fertig: $msix ($groesse MB)"
