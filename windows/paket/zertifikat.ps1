<#
.SYNOPSIS
  Erzeugt das selbst signierte Testzertifikat des Testpakets (nur im Lauf der CI, nie im Repo).
.DESCRIPTION
  Der private Schlüssel bleibt im Zertifikatspeicher des Benutzers (Cert:\CurrentUser\My) und vergeht mit dem Lauf.
  Es entsteht keine .pfx-Datei und kein Passwort (SI-8). Ausgegeben und gespeichert wird nur der öffentliche Teil (.cer).
.OUTPUTS
  Schreibt den Fingerabdruck nach $env:GITHUB_OUTPUT (thumbprint), wenn gesetzt, sonst auf die Ausgabe.
#>
param(
    [Parameter(Mandatory)][string]$Ausgabe,
    [string]$Betreff = ''   # leer: der Publisher des Profils „test“ aus identitaet.json (derselbe wie in AppxManifest.xml, manifest.py)
)
$ErrorActionPreference = 'Stop'
if (-not $Betreff) { $Betreff = (Get-Content (Join-Path $PSScriptRoot 'identitaet.json') -Raw -Encoding UTF8 | ConvertFrom-Json).test.publisher }
if (-not $Betreff) { throw 'Kein Publisher für das Testpaket (identitaet.json, Profil test)' }
New-Item -ItemType Directory -Path $Ausgabe -Force | Out-Null

$zert = New-SelfSignedCertificate -Type Custom -Subject $Betreff -KeyUsage DigitalSignature `
    -FriendlyName 'Stundenplan Widget Testpaket' -CertStoreLocation 'Cert:\CurrentUser\My' -KeyExportPolicy NonExportable `
    -NotAfter (Get-Date).AddMonths(3) `
    -TextExtension @('2.5.29.37={text}1.3.6.1.5.5.7.3.3', '2.5.29.19={text}')

$cer = Join-Path $Ausgabe 'StundenplanWidget-Testpaket.cer'
Export-Certificate -Cert $zert -FilePath $cer -Type CERT | Out-Null
Write-Host "Zertifikat $($zert.Subject), Fingerabdruck $($zert.Thumbprint), öffentlicher Teil: $cer"
if ($env:GITHUB_OUTPUT) { "thumbprint=$($zert.Thumbprint)" | Out-File -FilePath $env:GITHUB_OUTPUT -Append -Encoding utf8 }
else { $zert.Thumbprint }
