<#
.SYNOPSIS
  Erzeugt das selbst signierte Testzertifikat der Probe (nur im Lauf der CI, nie im Repo).
.DESCRIPTION
  Der private Schlüssel bleibt im Zertifikatspeicher des Benutzers (Cert:\CurrentUser\My) und vergeht mit dem Lauf.
  Es entsteht keine .pfx-Datei und kein Passwort. Ausgegeben und gespeichert wird nur der öffentliche Teil (.cer).
.OUTPUTS
  Schreibt den Fingerabdruck nach $env:GITHUB_OUTPUT (thumbprint), wenn gesetzt, sonst auf die Ausgabe.
#>
param(
    [Parameter(Mandatory)][string]$Ausgabe,
    [string]$Betreff = 'CN=Stundenplan Widget Probe'
)
$ErrorActionPreference = 'Stop'
New-Item -ItemType Directory -Path $Ausgabe -Force | Out-Null

$zert = New-SelfSignedCertificate -Type Custom -Subject $Betreff -KeyUsage DigitalSignature `
    -FriendlyName 'Stundenplan Widget Probe (Test)' -CertStoreLocation 'Cert:\CurrentUser\My' -KeyExportPolicy NonExportable `
    -NotAfter (Get-Date).AddMonths(3) `
    -TextExtension @('2.5.29.37={text}1.3.6.1.5.5.7.3.3', '2.5.29.19={text}')

$cer = Join-Path $Ausgabe 'StundenplanWidget-Probe.cer'
Export-Certificate -Cert $zert -FilePath $cer -Type CERT | Out-Null
Write-Host "Zertifikat $($zert.Subject), Fingerabdruck $($zert.Thumbprint), öffentlicher Teil: $cer"
if ($env:GITHUB_OUTPUT) { "thumbprint=$($zert.Thumbprint)" | Out-File -FilePath $env:GITHUB_OUTPUT -Append -Encoding utf8 }
else { $zert.Thumbprint }
