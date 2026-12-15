<#
.SYNOPSIS
  Packt die beiden MSIX des Store-Pakets (x64 und arm64) zu einem MSIX-Bundle für die Einreichung im Microsoft Store (GU-5).
.DESCRIPTION
  makeappx bundle über alle StundenplanWidget-Store-*.msix im Ordner. Das Bundle trägt dieselbe Version wie die Pakete und ist, wie diese,
  nicht signiert: Der Store signiert nach der Prüfung selbst. Es prüft vorher, dass beide Architekturen da sind und Name, Publisher und
  Version in beiden Paketen gleich sind (Microsoft: in einem Bundle unterscheiden sich die Pakete nur in der Architektur).
#>
param(
    [Parameter(Mandatory)][string]$Eingabe,    # Ordner mit den beiden .msix
    [Parameter(Mandatory)][string]$Version,    # a.b.c.0
    [Parameter(Mandatory)][string]$Ausgabe     # Datei .msixbundle
)
$ErrorActionPreference = 'Stop'
if ($Version -notmatch '^[1-9][0-9]*\.[0-9]+\.[0-9]+\.0$') { throw "Die Version des Bundles ist a.b.c.0 mit a größer 0, nicht $Version" }

function Finde-Werkzeug([string]$werkzeug) {
    $treffer = Get-ChildItem "${env:ProgramFiles(x86)}\Windows Kits\10\bin\10.*\x64\$werkzeug" -ErrorAction SilentlyContinue |
        Sort-Object { [version]$_.Directory.Parent.Name } | Select-Object -Last 1
    if (-not $treffer) { throw "$werkzeug nicht gefunden (Windows SDK fehlt)" }
    $treffer.FullName
}

$pakete = @(Get-ChildItem $Eingabe -Filter 'StundenplanWidget-Store-*.msix')
if ($pakete.Count -ne 2) { throw "Erwartet zwei Pakete (x64 und arm64) in $Eingabe, gefunden: $($pakete.Count)" }

# Kopf jedes Pakets lesen: AppxManifest.xml aus der Zip-Datei
Add-Type -AssemblyName System.IO.Compression.FileSystem
$identitaeten = foreach ($p in $pakete) {
    $zip = [IO.Compression.ZipFile]::OpenRead($p.FullName)
    try {
        $e = $zip.GetEntry('AppxManifest.xml')
        $r = New-Object IO.StreamReader($e.Open())
        try { [xml]$m = $r.ReadToEnd() } finally { $r.Dispose() }
        $m.Package.Identity
    } finally { $zip.Dispose() }
}
$archs = @($identitaeten | ForEach-Object { $_.ProcessorArchitecture } | Sort-Object)
if (($archs -join ',') -ne 'arm64,x64') { throw "Erwartet arm64 und x64, gefunden: $($archs -join ', ')" }
foreach ($feld in 'Name', 'Publisher', 'Version') {
    if (@($identitaeten | ForEach-Object { $_.$feld } | Select-Object -Unique).Count -ne 1) { throw "In den beiden Paketen ist $feld nicht gleich" }
}
if ($identitaeten[0].Version -ne $Version) { throw "Die Pakete tragen die Version $($identitaeten[0].Version), erwartet $Version" }

$arbeit = Join-Path ([IO.Path]::GetTempPath()) ("buendel-" + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $arbeit | Out-Null
try {
    foreach ($p in $pakete) { Copy-Item $p.FullName $arbeit }
    New-Item -ItemType Directory -Path (Split-Path -Parent $Ausgabe) -Force | Out-Null
    Remove-Item $Ausgabe -ErrorAction SilentlyContinue
    & (Finde-Werkzeug 'makeappx.exe') bundle /d $arbeit /p $Ausgabe /bv $Version /o
    if ($LASTEXITCODE -ne 0) { throw "makeappx bundle ist fehlgeschlagen ($LASTEXITCODE)" }
} finally { Remove-Item $arbeit -Recurse -Force -ErrorAction SilentlyContinue }
$groesse = [math]::Round((Get-Item $Ausgabe).Length / 1MB, 1)
Write-Host "Fertig: $Ausgabe ($groesse MB)"
