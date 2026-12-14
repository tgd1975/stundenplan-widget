<#
.SYNOPSIS
  Prüft auf einem GitHub-Runner (windows-11-arm, windows-latest), wie weit die Probe kommt (GU-1, Frage 4):
  Gibt es den Widgets-Host? Lässt sich das Paket installieren? Aktiviert Windows unseren COM-Server?
  Öffnet Win+W ein Board? Alles Gefundene steht in befund.txt, dazu Bildschirmfotos und das Protokoll der Probe.
  Das Skript scheitert nicht an einem Befund („gibt es nicht“ ist eine Antwort), nur an eigenen Fehlern.
#>
param(
    [Parameter(Mandatory)][string]$Artefakte,   # Ordner mit msix und cer
    [Parameter(Mandatory)][string]$Ausgabe
)
$ErrorActionPreference = 'Continue'
$beginn = (Get-Date).AddMinutes(-2)
New-Item -ItemType Directory -Path $Ausgabe -Force | Out-Null
$befund = Join-Path $Ausgabe 'befund.txt'
Remove-Item $befund -ErrorAction SilentlyContinue

function Zeile([string]$text) { Write-Host $text; Add-Content -Path $befund -Value $text -Encoding UTF8 }
function Abschnitt([string]$titel) { Zeile ''; Zeile "== $titel ==" }
function Zeige($objekt) { ($objekt | Format-List | Out-String).Trim() -split "`r?`n" | ForEach-Object { Zeile "  $_" } }
function Versuche([string]$was, [scriptblock]$block) {
    try { & $block } catch { Zeile "  FEHLER bei ${was}: $($_.Exception.GetType().Name): $($_.Exception.Message)" }
}

Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type @'
using System;
using System.Runtime.InteropServices;
public static class Tasten {
    [DllImport("user32.dll")] public static extern void keybd_event(byte vk, byte scan, uint flags, UIntPtr extra);
    [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
    [DllImport("user32.dll")] public static extern void mouse_event(uint flags, uint dx, uint dy, uint data, UIntPtr extra);
    [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
    public static void Klick(int x, int y) { SetCursorPos(x, y); mouse_event(2, 0, 0, 0, UIntPtr.Zero); mouse_event(4, 0, 0, 0, UIntPtr.Zero); }
    public static void WinW() {
        keybd_event(0x5B, 0, 0, UIntPtr.Zero);      // Win unten
        keybd_event(0x57, 0, 0, UIntPtr.Zero);      // W unten
        keybd_event(0x57, 0, 2, UIntPtr.Zero);      // W los
        keybd_event(0x5B, 0, 2, UIntPtr.Zero);      // Win los
    }
}
'@
[void][Tasten]::SetProcessDPIAware()

function Foto([string]$name) {
    Versuche "Bildschirmfoto $name" {
        $r = [System.Windows.Forms.SystemInformation]::VirtualScreen
        $bild = New-Object System.Drawing.Bitmap $r.Width, $r.Height
        $g = [System.Drawing.Graphics]::FromImage($bild)
        $g.CopyFromScreen($r.Left, $r.Top, 0, 0, $bild.Size)
        $datei = Join-Path $Ausgabe $name
        $bild.Save($datei, [System.Drawing.Imaging.ImageFormat]::Png)
        $g.Dispose(); $bild.Dispose()
        Zeile "  Bildschirmfoto $name ($($r.Width) x $($r.Height))"
    }
}

Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
# Sucht auf dem ganzen Bildschirm einen Knopf mit einem der Namen und löst ihn aus (zum Beispiel „Next“ der ersten Anmeldung).
function Klicke-Knopf([string[]]$namen) {
    $wurzel = [System.Windows.Automation.AutomationElement]::RootElement
    $bedingung = New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::ControlTypeProperty, [System.Windows.Automation.ControlType]::Button)
    foreach ($k in $wurzel.FindAll([System.Windows.Automation.TreeScope]::Descendants, $bedingung)) {
        $n = $k.Current.Name
        if ($namen -contains $n) {
            try { $k.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke(); return $n } catch { }
        }
    }
    return $null
}

function Ereignisse([datetime]$seit) {
    Versuche 'Ereignisprotokoll' {
        $roh = @()
        $roh += Get-WinEvent -FilterHashtable @{ LogName = 'Application'; StartTime = $seit } -ErrorAction SilentlyContinue |
            Where-Object { $_.ProviderName -match 'Application Error|\.NET Runtime|Windows Error Reporting|SideBySide|AppModel|ProbeWidget' -or $_.Message -match 'ProbeWidget' }
        $roh += Get-WinEvent -FilterHashtable @{ LogName = 'System'; StartTime = $seit } -ErrorAction SilentlyContinue |
            Where-Object { $_.ProviderName -match 'DistributedCOM' -or $_.Message -match 'ProbeWidget|7A0C6B52' }
        if (-not $roh) { Zeile '  (keine passenden Ereignisse)' }
        foreach ($e in ($roh | Sort-Object TimeCreated | Select-Object -First 12)) {
            $text = ($e.Message -replace '\s+', ' ')
            if ($text.Length -gt 600) { $text = $text.Substring(0, 600) }
            Zeile "  [$($e.TimeCreated.ToString('HH:mm:ss')) $($e.ProviderName) $($e.Id)] $text"
        }
    }
}


# ---- Board bedienen (Windows-Client): Elemente der Bedienungshilfen auflisten, nach Namen anklicken ----
function Fenster-Liste {
    $wurzel = [System.Windows.Automation.AutomationElement]::RootElement
    foreach ($f in $wurzel.FindAll([System.Windows.Automation.TreeScope]::Children, [System.Windows.Automation.Condition]::TrueCondition)) {
        $pn = (Get-Process -Id $f.Current.ProcessId -ErrorAction SilentlyContinue).ProcessName
        $b = $f.Current.BoundingRectangle
        Zeile "    Fenster '$($f.Current.Name)' Klasse $($f.Current.ClassName) Prozess $pn ($([int]$b.Left),$([int]$b.Top) $([int]$b.Width)x$([int]$b.Height))"
    }
}
function Board-Fenster {
    foreach ($p in (Get-Process -Name 'WidgetBoard', 'Widgets' -ErrorAction SilentlyContinue)) {
        if ($p.MainWindowHandle -ne 0) { try { return [System.Windows.Automation.AutomationElement]::FromHandle($p.MainWindowHandle) } catch { } }
    }
    $wurzel = [System.Windows.Automation.AutomationElement]::RootElement
    $proz = @(Get-Process | Where-Object { $_.ProcessName -match 'Widget' } | ForEach-Object { $_.Id })
    foreach ($f in $wurzel.FindAll([System.Windows.Automation.TreeScope]::Children, [System.Windows.Automation.Condition]::TrueCondition)) {
        if ($proz -contains $f.Current.ProcessId -or $f.Current.Name -match '^Widgets?$|Widget') { return $f }
    }
    return $null
}
function Board-Elemente([int]$max = 150) {
    $f = Board-Fenster
    if (-not $f) { Zeile '  (kein Board-Fenster für die Bedienungshilfen gefunden)'; return @() }
    $r = $f.Current.BoundingRectangle
    Zeile "  Board-Fenster '$($f.Current.Name)' ($([int]$r.Left),$([int]$r.Top) $([int]$r.Width)x$([int]$r.Height))"
    $alle = $f.FindAll([System.Windows.Automation.TreeScope]::Descendants, [System.Windows.Automation.Condition]::TrueCondition)
    $liste = @()
    foreach ($e in $alle) { if ($e.Current.Name) { $liste += $e } }
    Zeile "  $($alle.Count) Elemente, $($liste.Count) mit Namen"
    $liste | Select-Object -First $max | ForEach-Object {
        $b = $_.Current.BoundingRectangle
        Zeile "    [$($_.Current.ControlType.ProgrammaticName -replace 'ControlType\.','')] '$($_.Current.Name)' ($([int]$b.Left),$([int]$b.Top) $([int]$b.Width)x$([int]$b.Height))"
    }
    return $liste
}
function Board-Klick([string]$muster) {
    $f = Board-Fenster
    if (-not $f) { return $false }
    foreach ($e in $f.FindAll([System.Windows.Automation.TreeScope]::Descendants, [System.Windows.Automation.Condition]::TrueCondition)) {
        if ($e.Current.Name -match $muster -and -not $e.Current.IsOffscreen) {
            $b = $e.Current.BoundingRectangle
            if ($b.Width -gt 0) {
                [Tasten]::Klick([int]($b.Left + $b.Width / 2), [int]($b.Top + $b.Height / 2))
                Zeile "  Klick auf '$($e.Current.Name)' ($([int]($b.Left + $b.Width / 2)),$([int]($b.Top + $b.Height / 2)))"
                return $true
            }
        }
    }
    Zeile "  nichts gefunden für /$muster/"
    return $false
}

Abschnitt 'Runner'
Zeile "Zeit: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
Zeile "Runner-Abbild: $env:ImageOS $env:ImageVersion"
Versuche 'Betriebssystem' {
    $script:os = Get-CimInstance Win32_OperatingSystem
    $os = $script:os
    Zeile "Windows: $($os.Caption), Version $($os.Version), Build $($os.BuildNumber), $($os.OSArchitecture), ProductType $($os.ProductType) (1 = Windows 11/10 Client, 3 = Server)"
}
Versuche 'Sitzung' { Zeile "Sitzung: $([System.Diagnostics.Process]::GetCurrentProcess().SessionId), Benutzer $env:USERNAME, interaktiv: $([Environment]::UserInteractive)" }
Zeige ([System.Windows.Forms.Screen]::AllScreens | ForEach-Object { [pscustomobject]@{ Bildschirm = $_.DeviceName; Breite = $_.Bounds.Width; Hoehe = $_.Bounds.Height } })

Abschnitt 'Widgets-Host (Windows Web Experience Pack)'
Versuche 'Appx' {
    $pakete = Get-AppxPackage -AllUsers | Where-Object { $_.Name -match 'WebExperience|Widgets' }
    if ($pakete) { Zeige ($pakete | Select-Object Name, Version, Architecture, Status) } else { Zeile '  Kein Paket mit WebExperience/Widgets im Namen installiert.' }
}
Versuche 'SystemApps' {
    $ordner = Get-ChildItem "$env:windir\SystemApps" -Directory -ErrorAction SilentlyContinue | Where-Object { $_.Name -match 'WebExperience' }
    if ($ordner) { Zeile "  SystemApps: $($ordner.Name -join ', ')" } else { Zeile '  Kein WebExperience-Ordner unter SystemApps.' }
}
Versuche 'Prozesse' {
    $proz = Get-Process | Where-Object { $_.ProcessName -match 'Widgets|WebExperience' }
    if ($proz) { Zeile "  Laufend: $($proz.ProcessName -join ', ')" } else { Zeile '  Kein Widgets-Prozess läuft.' }
}
Versuche 'Richtlinie' {
    $r = Get-ItemProperty 'HKLM:\SOFTWARE\Policies\Microsoft\Dsh' -ErrorAction SilentlyContinue
    Zeile "  Richtlinie AllowNewsAndInterests: $(if ($r) { $r.AllowNewsAndInterests } else { '(nicht gesetzt)' })"
}

Abschnitt 'Installation'
$arch = if ([System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture -eq 'Arm64') { 'arm64' } else { 'x64' }
$msix = Get-ChildItem $Artefakte -Filter "StundenplanWidget-Probe-$arch-*.msix" | Select-Object -First 1
$cer = Join-Path $Artefakte 'StundenplanWidget-Probe.cer'
Zeile "Architektur $arch, Paket: $($msix.Name)"
$installiert = $false
Versuche 'Zertifikat' {
    $z = Import-Certificate -FilePath $cer -CertStoreLocation 'Cert:\LocalMachine\TrustedPeople'
    Zeile "  Zertifikat in TrustedPeople: $($z.Thumbprint)"
}
Versuche 'Add-AppxPackage' {
    Add-AppxPackage -Path $msix.FullName -ErrorAction Stop
    $installiert = $true
    Zeile '  Add-AppxPackage: ok'
}
$paket = Get-AppxPackage -Name 'StundenplanWidget.Probe'
if ($paket) {
    Zeige ($paket | Select-Object Name, Version, Architecture, PackageFamilyName, InstallLocation, Status)
    Versuche 'Manifest' {
        $m = Get-AppxPackageManifest -Package $paket
        $ext = $m.Package.Applications.Application.Extensions.Extension | ForEach-Object { $_.Category }
        Zeile "  Erweiterungen im installierten Manifest: $($ext -join ', ')"
    }
    Versuche 'Dateien' {
        $dll = Get-ChildItem $paket.InstallLocation -Filter 'Microsoft.Windows.Widgets.dll' -ErrorAction SilentlyContinue
        Zeile "  Microsoft.Windows.Widgets.dll im Paket: $([bool]$dll)"
    }
}

Abschnitt 'COM-Server aktivieren (wie es das Board tut)'
if ($paket) {
    Versuche 'CoCreateInstance' {
        $t = [type]::GetTypeFromCLSID([guid]'7A0C6B52-9D43-4B7F-A6E5-1F2C3B4D5E60')
        $o = [Activator]::CreateInstance($t)
        Zeile "  Aktiviert: $($null -ne $o)"
        Start-Sleep -Seconds 4
        if ($o) { [void][System.Runtime.InteropServices.Marshal]::ReleaseComObject($o) }
    }
    Zeile "  Prozess ProbeWidget läuft: $([bool](Get-Process -Name 'ProbeWidget' -ErrorAction SilentlyContinue))"
    Versuche 'Protokoll' {
        $log = Join-Path $env:LOCALAPPDATA "Packages\$($paket.PackageFamilyName)\LocalState\probe.log"
        Zeile "  Protokoll: $log"
        if (Test-Path $log) { Copy-Item $log (Join-Path $Ausgabe 'probe.log'); Get-Content $log | ForEach-Object { Zeile "    | $_" } } else { Zeile '  (keine Protokolldatei)' }
    }
}

if ($paket) {
    Abschnitt 'Direktstart ProbeWidget.exe --selbsttest (ohne Paketidentität)'
    Versuche 'Direktstart' {
        $exe = Join-Path $paket.InstallLocation 'ProbeWidget.exe'
        $ziel = Join-Path $Ausgabe 'direkt'
        $p = Start-Process -FilePath $exe -ArgumentList '--selbsttest', "`"$ziel`"" -Wait -PassThru -ErrorAction Stop
        Zeile "  Exit-Code: $($p.ExitCode) (0x$('{0:X8}' -f $p.ExitCode))"
        Zeile "  Befund geschrieben: $(Test-Path (Join-Path $ziel 'befund.txt'))"
        Remove-Item $ziel -Recurse -Force -ErrorAction SilentlyContinue
    }
    Abschnitt 'Ereignisprotokoll seit Beginn'
    Ereignisse $beginn
}

Abschnitt 'Erste-Anmeldung-Dialog wegklicken (nur Windows-Client)'
if ($os -and $os.ProductType -eq 1) {
    $leer = 0
    Zeile "  Prozesse mit Fenster: $((Get-Process | Where-Object { $_.MainWindowTitle } | ForEach-Object { $_.ProcessName + ' (' + $_.MainWindowTitle + ')' }) -join '; ')"
    for ($i = 1; $i -le 5; $i++) {
        $oobe = [System.Windows.Automation.AutomationElement]::RootElement.FindAll([System.Windows.Automation.TreeScope]::Children,
            (New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::ClassNameProperty, 'Shell_OOBEProxy')))
        if ($oobe.Count -eq 0) { Zeile "  Runde ${i}: kein Anmeldedialog (Shell_OOBEProxy) mehr"; break }
        Foto "anmeldung-$i.png"
        $n = Klicke-Knopf @('Next', 'Accept', 'Continue', 'Skip for now', 'Not now', 'Done', 'Weiter', 'Akzeptieren')
        if ($n) { Zeile "  Runde ${i}: Knopf '$n' ausgelöst"; $leer = 0 }
        else {
            # Die Seite ist eine Webansicht ohne Knopf für die Bedienungshilfen: auf den blauen Knopf unten rechts klicken.
            $r = [System.Windows.Forms.SystemInformation]::PrimaryMonitorSize
            [Tasten]::Klick([int]($r.Width * 0.847), [int]($r.Height * 0.854))
            Zeile "  Runde ${i}: kein Knopf gefunden, Klick unten rechts ($([int]($r.Width * 0.847)), $([int]($r.Height * 0.854)))"
        }
        Start-Sleep -Seconds 8
    }
    Start-Sleep -Seconds 10
} else { Zeile '  übersprungen (Server)' }

Abschnitt 'Widget-Board öffnen (Win+W)'
Foto 'vor-board.png'
Versuche 'Win+W' {
    [Tasten]::WinW()
    Start-Sleep -Seconds 10
}
Foto 'nach-win-w.png'
Versuche 'Prozesse' {
    $proz = Get-Process | Where-Object { $_.ProcessName -match 'Widget|WebExperience' }
    if ($proz) { Zeile "  Laufend nach Win+W: $(($proz | ForEach-Object { $_.ProcessName } | Sort-Object -Unique) -join ', ')" } else { Zeile '  Nach Win+W läuft kein Widgets-Prozess.' }
}
Start-Sleep -Seconds 20
Foto 'board-30s.png'
Versuche 'Fensterliste' { Zeile '  Fenster auf dem Bildschirm:'; Fenster-Liste }
Start-Sleep -Seconds 30
Foto 'board-60s.png'
Start-Sleep -Seconds 30
Foto 'board-90s.png'

if ($os -and $os.ProductType -eq 1) {
    Abschnitt 'Board erkunden und unsere Widgets anheften (Bedienungshilfen und Mausklicks)'
    Versuche 'Elemente 1' { [void](Board-Elemente 120) }
    Versuche 'Hinzufügen' {
        [void](Board-Klick '^(Add widgets?|Widgets? hinzufügen|Add)$|Add widget')
        Start-Sleep -Seconds 8
        Foto 'picker-1.png'
        [void](Board-Elemente 150)
    }
    Versuche 'Probe wählen' {
        [void](Board-Klick 'Stundenplan Widget Probe|Probe: Bild')
        Start-Sleep -Seconds 5
        Foto 'picker-2.png'
        [void](Board-Elemente 150)
    }
    Versuche 'Anheften' {
        [void](Board-Klick '^(Pin|Add|Anheften|Hinzufügen|Pin widget)$|Pin')
        Start-Sleep -Seconds 12
        Foto 'angeheftet-1.png'
        [void](Board-Elemente 100)
    }
    Versuche 'Protokoll' {
        $log = Join-Path $env:LOCALAPPDATA "Packages\$($paket.PackageFamilyName)\LocalState\probe.log"
        if (Test-Path $log) { Copy-Item $log (Join-Path $Ausgabe 'probe-nach-board.log') -Force; Get-Content $log | ForEach-Object { Zeile "    | $_" } }
    }
}
else {
    Versuche 'Protokoll nach Win+W' {
        $log = Join-Path $env:LOCALAPPDATA "Packages\$($paket.PackageFamilyName)\LocalState\probe.log"
        if (Test-Path $log) { Copy-Item $log (Join-Path $Ausgabe 'probe-nach-board.log') -Force; Zeile "  Protokollzeilen: $((Get-Content $log).Count)" }
    }
}

Abschnitt 'Aufräumen'
Versuche 'Entfernen' {
    Get-Process -Name 'ProbeWidget' -ErrorAction SilentlyContinue | Stop-Process -Force
    if ($paket) { $paket | Remove-AppxPackage; Zeile '  Paket entfernt' }
}
Zeile ''
Zeile 'Fertig.'
