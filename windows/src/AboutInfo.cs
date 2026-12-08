// Texte, Links und Versionsangaben der Info – ohne Fenster (das Fenster steht in About.cs).
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.Threading;
using Microsoft.Win32;

namespace StundenplanWidget
{
    /// Texte, Links und Versionsangaben der Info. Alles ohne Namen, Schulen oder Zugänge.
    public static class AboutInfo
    {
        public const string Name = Texte.EinstName;
        public const string Copyright = "© 2026 tgd1975";   // Eigentümerzeile, kein übersetzter Text
        public const string Description = Texte.EinstInfoBeschreibung
            + "\n\n" + Texte.EinstInfoInoffiziell;
        public const string Promise = Texte.EinstInfoVersprechen;
        public const string DebugHint = Texte.EinstInfoVersionen;
        public const string DiagnoseHint = Texte.DiagnoseVorher;
        public const string Copy = Texte.EinstKopieren;
        public const string Copied = Texte.EinstKopiert;
        public const int CopiedMs = 2000;
        public const string CopyrightLine = Copyright + " · MIT-Lizenz";
        /// Fester Text, wenn die Diagnose scheitert: nie Text oder Typ einer Ausnahme (SI-7), wie linux DIAGNOSE_FEHLER.
        public const string DiagnoseFailed = Texte.DiagnoseFehler;
        public const string NoAccount = Texte.DiagnoseOhneZugang;
        public const string DiagnoseRunning = Texte.DiagnoseLaeuft;
        public const string Website = "https://tgd1975.github.io/stundenplan-widget/";
        public const string Guide = "https://tgd1975.github.io/stundenplan-widget/anleitung/windows/";
        public const string Source = "https://github.com/tgd1975/stundenplan-widget";
        public const string Issues = "https://github.com/tgd1975/stundenplan-widget/issues/new/choose";
        public const string DeviceLinkText = Texte.GeraetLinkText;
        public const string DeviceTemplate = "https://github.com/tgd1975/stundenplan-widget/issues/new?template=geraet.yml";
        /// Wert des Felds „Plattform“ in .github/ISSUE_TEMPLATE/geraet.yml (wie im Platzhalter dort).
        public const string Platform = Texte.PlattformWindows;

        /// Bezeichnung der Vorabversion in X.Y.Z.N – wie VORAB in tools/versionen.py (die CI trägt „X.Y.Z-beta.N“ als X.Y.Z.N ein).
        public const string PreRelease = "beta";

        /// MIT-Lizenz, Text wie die Datei LICENSE im Repository (ein Test vergleicht beide).
        public const string License = @"MIT License

Copyright (c) 2026 tgd1975

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the ""Software""), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED ""AS IS"", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.";

        /// Version aus der Programmdatei: die CI schreibt sie bei Releases in Program.cs (AssemblyVersion).
        public static string Version()
        {
            return FormatVersion(typeof(AboutInfo).Assembly.GetName().Version);
        }

        /// 2.0.0.0 → 2.0.0, 2.0.0.3 → 2.0.0-beta.3
        public static string FormatVersion(Version v)
        {
            string core = v.Major + "." + v.Minor + "." + Math.Max(0, v.Build);
            return v.Revision > 0 ? core + "-" + PreRelease + "." + v.Revision : core;
        }

        /// Release-Nummer aus der Registry → Version von .NET Framework (Tabelle von Microsoft).
        public static string DotNetName(int release)
        {
            if (release >= 533320) return "4.8.1";
            if (release >= 528040) return "4.8";
            if (release >= 461808) return "4.7.2";
            if (release >= 461308) return "4.7.1";
            if (release >= 460798) return "4.7";
            if (release >= 394802) return "4.6.2";
            if (release >= 394254) return "4.6.1";
            if (release >= 393295) return "4.6";
            if (release >= 379893) return "4.5.2";
            if (release >= 378675) return "4.5.1";
            if (release >= 378389) return "4.5";
            return "";
        }

        /// „Windows 11 23H2, Build 22631.3007, 64-Bit“; Teile, die es nicht gibt, fehlen.
        public static string WindowsText(string build, string ubr, string display, bool is64)
        {
            int b;
            if (!int.TryParse(build, NumberStyles.Integer, CultureInfo.InvariantCulture, out b) || b <= 0) return Texte.WinDebugWindowsUnlesbar;
            string name = b >= 22000 ? Texte.WinNameWindows11 : b >= 10240 ? Texte.WinNameWindows10 : Texte.PlattformWindows;
            return Texte.WinDebugWindows(name + (string.IsNullOrEmpty(display) ? "" : " " + display),
                                         b + (string.IsNullOrEmpty(ubr) ? "" : "." + ubr), is64 ? Texte.WinBit64 : Texte.WinBit32);
        }

        /// Adresse der Issue-Vorlage geraet.yml, schon ausgefüllt (wie geraet_link in linux/stundenplan.py; die Namen sind die
        /// ids der Felder). Werte getrimmt, UTF-8, jedes Byte außer A-Z a-z 0-9 - . _ ~ als %XX; ein leerer Wert fällt weg.
        /// Nie Rechner-, Benutzername, Seriennummer oder Zugang (SI-7).
        public static string DeviceLink(string platform, string device, string system, string version)
        {
            var sb = new System.Text.StringBuilder(DeviceTemplate);
            string[] names = { "plattform", "geraet", "system", "version" };
            string[] values = { platform, device, system, version };
            for (int i = 0; i < names.Length; i++)
            {
                string v = (values[i] ?? "").Trim();
                if (v.Length > 0) sb.Append('&').Append(names[i]).Append('=').Append(Percent(v));
            }
            return sb.ToString();
        }

        /// Eigene Kodierung statt Uri.EscapeDataString: deren Ergebnis hängt von der .NET-Version ab.
        static string Percent(string text)
        {
            var sb = new System.Text.StringBuilder();
            foreach (byte b in System.Text.Encoding.UTF8.GetBytes(text))
            {
                char c = (char)b;
                if ((c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c == '-' || c == '.' || c == '_' || c == '~') sb.Append(c);
                else sb.Append('%').Append("0123456789ABCDEF"[b >> 4]).Append("0123456789ABCDEF"[b & 15]);
            }
            return sb.ToString();
        }

        /// Hersteller und Modell zu einem Gerätenamen; steht der Hersteller schon am Anfang des Modells, nicht doppelt.
        public static string DeviceModel(string vendor, string product)
        {
            string v = (vendor ?? "").Trim(), p = (product ?? "").Trim();
            if (v.Length == 0 || p.StartsWith(v, StringComparison.OrdinalIgnoreCase)) return p;
            return (v + " " + p).Trim();
        }

        /// „Windows 11 23H2“ für die Vorlage; ohne lesbare Buildnummer nur „Windows“.
        public static string SystemShort(string build, string display)
        {
            int b;
            if (!int.TryParse(build, NumberStyles.Integer, CultureInfo.InvariantCulture, out b) || b <= 0) return Texte.PlattformWindows;
            string name = b >= 22000 ? Texte.WinNameWindows11 : b >= 10240 ? Texte.WinNameWindows10 : Texte.PlattformWindows;
            return name + (string.IsNullOrEmpty(display) ? "" : " " + display);
        }

        /// Die Vorlage für diesen Rechner: Gerät aus der Firmware (BIOS-Angaben), kein Rechner- oder Benutzername.
        public static string DeviceLinkHere()
        {
            const string nt = @"SOFTWARE\Microsoft\Windows NT\CurrentVersion";
            string display = RegString(nt, "DisplayVersion");
            if (display.Length == 0) display = RegString(nt, "ReleaseId");
            const string bios = @"HARDWARE\DESCRIPTION\System\BIOS";
            return DeviceLink(Platform, DeviceModel(RegString(bios, "SystemManufacturer"), RegString(bios, "SystemProductName")),
                SystemShort(RegString(nt, "CurrentBuildNumber"), display), Version());
        }

        static string RegString(string path, string name)
        {
            try
            {
                using (var k = Registry.LocalMachine.OpenSubKey(path))
                {
                    object v = k == null ? null : k.GetValue(name);
                    return v == null ? "" : Convert.ToString(v, CultureInfo.InvariantCulture);
                }
            }
            catch { return ""; }
        }

        /// Für Fehlermeldungen: Versionen von Widget, Windows und .NET Framework – keine Namen, Schulen oder Zugänge.
        public static string DebugInfo()
        {
            const string nt = @"SOFTWARE\Microsoft\Windows NT\CurrentVersion";
            string display = RegString(nt, "DisplayVersion");
            if (display.Length == 0) display = RegString(nt, "ReleaseId");
            string windows = Environment.OSVersion.Platform == PlatformID.Win32NT
                ? WindowsText(RegString(nt, "CurrentBuildNumber"), RegString(nt, "UBR"), display, Environment.Is64BitOperatingSystem)
                : Environment.OSVersion.Platform.ToString();
            int release;
            int.TryParse(RegString(@"SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full", "Release"), NumberStyles.Integer, CultureInfo.InvariantCulture, out release);
            string net = DotNetName(release);
            return Name + " " + Version() + "\r\n" + windows + "\r\n"
                + Texte.WinDebugDotnet(net.Length > 0 ? net : Environment.Version.ToString());
        }

        public static void Open(string url)
        {
            try { Process.Start(url); } catch { }
        }
    }
}
