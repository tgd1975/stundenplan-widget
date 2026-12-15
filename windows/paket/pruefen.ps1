<#
.SYNOPSIS
  Prüft auf einem GitHub-Runner, ob Windows das Testpaket installiert und unseren COM-Server startet (GU-4).
.DESCRIPTION
  Installiert das MSIX, aktiviert die Klasse des Anbieters so wie es das Widget-Board tut (CoCreateInstance auf die Klasse aus dem
  Manifest) und sieht nach, ob das Programm ohne Fenster läuft. Ob die Widgets im Board erscheinen und wie die Karten aussehen,
  kann nur ein echter PC zeigen (windows/paket/README.md). Alles Gefundene steht in befund.txt. Das Skript scheitert nicht an einem
  Befund, nur an eigenen Fehlern; die Zeile „ERGEBNIS“ am Ende nennt, ob die Aktivierung gelang.
#>
param(
    [Parameter(Mandatory)][string]$Artefakte,   # Ordner mit msix und cer
    [Parameter(Mandatory)][string]$Ausgabe
)
$ErrorActionPreference = 'Continue'
New-Item -ItemType Directory -Path $Ausgabe -Force | Out-Null
$befund = Join-Path $Ausgabe 'befund.txt'
Remove-Item $befund -ErrorAction SilentlyContinue
function Zeile([string]$text) { Write-Host $text; Add-Content -Path $befund -Value $text -Encoding UTF8 }
function Versuche([string]$was, [scriptblock]$block) {
    try { & $block } catch { Zeile "  FEHLER bei ${was}: $($_.Exception.GetType().Name): $($_.Exception.Message)" }
}

$klasse = '5B8E2C4A-6F13-4D97-A0C5-3E7B91D2F864'   # Anbieter.Klasse (windows/anbieter/Anbieter.cs), geprüft von test_manifest.py
$arch = if ([System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture -eq 'Arm64') { 'arm64' } else { 'x64' }
$msix = Get-ChildItem $Artefakte -Filter "StundenplanWidget-Testpaket-$arch-*.msix" | Select-Object -First 1
$cer = Join-Path $Artefakte 'StundenplanWidget-Testpaket.cer'
Zeile "Architektur $arch, Paket: $($msix.Name)"
Versuche 'Zertifikat' {
    $z = Import-Certificate -FilePath $cer -CertStoreLocation 'Cert:\LocalMachine\TrustedPeople'
    Zeile "  Zertifikat in TrustedPeople: $($z.Thumbprint)"
}
Versuche 'Add-AppxPackage' {
    Add-AppxPackage -Path $msix.FullName -ErrorAction Stop
    Zeile '  Add-AppxPackage: ok'
}
$paket = Get-AppxPackage -Name 'StundenplanWidget.Testpaket'
$script:aktiviert = $false   # der Block von Versuche läuft in einem eigenen Bereich: nur mit $script: bleibt der Wert
if ($paket) {
    Zeile "Installiert: $($paket.PackageFullName)"
    Versuche 'Manifest' {
        $m = Get-AppxPackageManifest -Package $paket
        $app = $m.Package.Applications.Application
        $defs = $app.Extensions.Extension | Where-Object { $_.Category -eq 'windows.appExtension' } | ForEach-Object { $_.AppExtension.Properties.WidgetProvider.Definitions.Definition.Id }
        Zeile "  Widget-Definitionen im installierten Manifest: $($defs -join ', ')"
    }
    Versuche 'CoCreateInstance' {
        $t = [type]::GetTypeFromCLSID([guid]$klasse)
        $o = [Activator]::CreateInstance($t)
        $script:aktiviert = ($null -ne $o)
        Zeile "  Klasse aktiviert: $script:aktiviert"
        Start-Sleep -Seconds 4
        if ($o) { [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($o) }
    }
    $proz = Get-Process -Name 'StundenplanWidget' -ErrorAction SilentlyContinue
    Zeile "  Prozess StundenplanWidget läuft: $([bool]$proz); Fenster: $(($proz | Where-Object { $_.MainWindowHandle -ne 0 } | Measure-Object).Count)"
    Zeile '  (ohne Fenster ist richtig: vom Board gestartet läuft das Programm ohne Oberfläche)'
} else { Zeile 'Das Paket ist nicht installiert.' }

Zeile ''
Versuche 'Aufräumen' {
    Get-Process -Name 'StundenplanWidget' -ErrorAction SilentlyContinue | Stop-Process -Force
    if ($paket) { $paket | Remove-AppxPackage; Zeile 'Paket entfernt' }
}
Zeile "ERGEBNIS: Aktivierung des COM-Servers $(if ($script:aktiviert) { 'gelungen' } else { 'nicht gelungen' })"
