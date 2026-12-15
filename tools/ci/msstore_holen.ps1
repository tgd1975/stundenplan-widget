<#
.SYNOPSIS
  Holt die Microsoft Store Developer CLI (msstore) in fester Version, prüft sie und legt sie in den PATH (GU-5, SI-8, SI-10).
.DESCRIPTION
  Statt einer fremden Aktion lädt dieser Schritt MSStoreCLI-win-x64.zip selbst von der Release-Seite des Herstellers (nur https), rechnet SHA-256
  nach und vergleicht mit dem festen Wert aus dem Workflow (MSSTORE_CLI_SHA256 in release.yml). Danach prüft er die Authenticode-Signatur
  von msstore.exe (gültig, Herausgeber Microsoft). Bei jeder Abweichung bricht er ab; eine ungeprüfte Datei wird nie ausgeführt. Zum
  Schluss wird die Telemetrie der CLI ausgeschaltet.
  Version und Prüfsumme ändert nur, wer die Datei der neuen Version selbst nachgerechnet hat (sha256sum der heruntergeladenen ZIP, und der
  Wert in der Datei MSStoreCLI-win-x64.zip.sha256.txt der Release-Seite muss gleich sein).
#>
param(
    [Parameter(Mandatory)][ValidatePattern('^v\d+\.\d+\.\d+$')][string]$Version,
    [Parameter(Mandatory)][ValidatePattern('^[0-9a-f]{64}$')][string]$Sha256,
    [Parameter(Mandatory)][string]$Ziel
)
$ErrorActionPreference = 'Stop'
$adresse = "https://github.com/microsoft/msstore-cli/releases/download/$Version/MSStoreCLI-win-x64.zip"
$zip = Join-Path $Ziel 'MSStoreCLI-win-x64.zip'
$ordner = Join-Path $Ziel 'cli'
New-Item -ItemType Directory -Path $Ziel -Force | Out-Null
Remove-Item $ordner -Recurse -Force -ErrorAction SilentlyContinue

Invoke-WebRequest -Uri $adresse -OutFile $zip -UseBasicParsing
$ist = (Get-FileHash -Path $zip -Algorithm SHA256).Hash.ToLowerInvariant()
if ($ist -ne $Sha256) {
    Remove-Item $zip -Force
    throw "Prüfsumme der Store-CLI $Version stimmt nicht: erwartet $Sha256, geladen $ist. Nichts wird ausgeführt."
}
Write-Host "Prüfsumme der Store-CLI $Version stimmt ($ist)"

Expand-Archive -Path $zip -DestinationPath $ordner
$exe = Join-Path $ordner 'msstore.exe'
if (-not (Test-Path $exe)) { throw 'msstore.exe fehlt im Archiv der Store-CLI' }
$sig = Get-AuthenticodeSignature -FilePath $exe
if ($sig.Status -ne 'Valid') { throw "Signatur von msstore.exe ist nicht gültig: $($sig.Status) ($($sig.StatusMessage))" }
if ($sig.SignerCertificate.Subject -notmatch '(^|, )O=Microsoft Corporation(,|$)') { throw "msstore.exe ist nicht von Microsoft signiert: $($sig.SignerCertificate.Subject)" }
Write-Host "Signatur von msstore.exe gültig: $($sig.SignerCertificate.Subject)"

if ($env:GITHUB_PATH) { Add-Content -Path $env:GITHUB_PATH -Value $ordner -Encoding utf8 }
$env:PATH = "$ordner;$env:PATH"
& $exe --version
if ($LASTEXITCODE -ne 0) { throw "msstore --version ist gescheitert ($LASTEXITCODE)" }
& $exe settings --enableTelemetry false
if ($LASTEXITCODE -ne 0) { throw "Telemetrie der Store-CLI ließ sich nicht ausschalten ($LASTEXITCODE)" }
