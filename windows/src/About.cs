// Info zum Programm: Version, Beschreibung, Lizenz, Links und „Fehlerbehandlung“ – gleicher Inhalt wie
// unter Linux (linux/einstellungen.py: show_about, debug_info). Die Diagnose (Diagnose.cs) hängt am Fenster.
using System;
using System.Diagnostics;
using System.Collections.Generic;
using System.Drawing;
using System.Globalization;
using System.Threading;
using System.Windows.Forms;
using Microsoft.Win32;

namespace StundenplanWidget
{
    /// Texte, Links und Versionsangaben der Info. Alles ohne Namen, Schulen oder Zugänge.
    public static class AboutInfo
    {
        public const string Name = "Stundenplan-Widget";
        public const string Copyright = "© 2026 tgd1975";
        public const string Description = "Stundenplan, Hausübungen, Tests und Klassenbuch aus WebUntis als Widgets auf dem Schreibtisch."
            + "\n\nInoffizielles Projekt, nicht mit der Untis GmbH verbunden.";
        public const string Promise = "Keine Werbung, kein Tracking, keine Server außer WebUntis.";
        public const string DebugHint = "Für Fehlermeldungen: Versionen, ohne Namen, Schulen oder Zugänge.";
        public const string DiagnoseHint = "Die Diagnose zeichnet auf, wie WebUntis auf deine Zugänge antwortet. Namen und Texte werden durch Platzhalter ersetzt, Kennungen durch fortlaufende Nummern; Passwörter kommen nie hinein. Das Ergebnis lässt sich speichern und an eine Fehlermeldung anhängen.";
        public const string Copy = "Kopieren";
        public const string Copied = "Kopiert";
        public const int CopiedMs = 2000;
        public const string CopyrightLine = Copyright + " · MIT-Lizenz";
        /// Fester Text, wenn die Diagnose scheitert: nie Text oder Typ einer Ausnahme (SI-7), wie linux DIAGNOSE_FEHLER.
        public const string DiagnoseFailed = "Die Diagnose konnte nicht erstellt werden.";
        public const string NoAccount = "Bitte zuerst einen Zugang hinzufügen.";
        public const string DiagnoseRunning = "Diagnose wird erstellt … (kann eine halbe Minute dauern)";
        public const string Website = "https://tgd1975.github.io/stundenplan-widget/";
        public const string Guide = "https://tgd1975.github.io/stundenplan-widget/anleitung/windows/";
        public const string Source = "https://github.com/tgd1975/stundenplan-widget";
        public const string Issues = "https://github.com/tgd1975/stundenplan-widget/issues/new/choose";
        public const string DeviceLinkText = "Auf meinem Gerät geprüft";
        public const string DeviceTemplate = "https://github.com/tgd1975/stundenplan-widget/issues/new?template=geraet.yml";
        /// Wert des Felds „Plattform“ in .github/ISSUE_TEMPLATE/geraet.yml (wie im Platzhalter dort).
        public const string Platform = "Windows";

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
            if (!int.TryParse(build, NumberStyles.Integer, CultureInfo.InvariantCulture, out b) || b <= 0) return "Windows (Version nicht lesbar)";
            string name = b >= 22000 ? "Windows 11" : b >= 10240 ? "Windows 10" : "Windows";
            string text = name + (string.IsNullOrEmpty(display) ? "" : " " + display)
                        + ", Build " + b + (string.IsNullOrEmpty(ubr) ? "" : "." + ubr);
            return text + ", " + (is64 ? "64-Bit" : "32-Bit");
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
            if (!int.TryParse(build, NumberStyles.Integer, CultureInfo.InvariantCulture, out b) || b <= 0) return "Windows";
            string name = b >= 22000 ? "Windows 11" : b >= 10240 ? "Windows 10" : "Windows";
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
                + ".NET Framework " + (net.Length > 0 ? net : Environment.Version.ToString());
        }

        public static void Open(string url)
        {
            try { Process.Start(url); } catch { }
        }
    }

    /// Info-Fenster: Symbol, Name, Version, Beschreibung, Lizenz, Links, Fehlerbehandlung.
    public class AboutForm : DialogBase
    {
        readonly Config cfg;
        readonly Button bDiag;
        readonly Label lStatus;
        readonly System.Windows.Forms.Timer copyTimer;

        public AboutForm(Config c) : base("Info zu Stundenplan-Widget")
        {
            cfg = c;
            table.ColumnStyles[1].Width = 420;

            var head = new FlowLayoutPanel();
            head.AutoSize = true; head.WrapContents = false; head.Margin = new Padding(0, 0, 0, 8);
            var pic = new PictureBox();
            pic.Size = new Size(48, 48); pic.SizeMode = PictureBoxSizeMode.Zoom; pic.Margin = new Padding(0, 0, 12, 0);
            try { using (var ico = new Icon(WidgetApp.AppIcon(), 48, 48)) pic.Image = ico.ToBitmap(); } catch { }
            head.Controls.Add(pic);
            var names = new FlowLayoutPanel();
            names.FlowDirection = FlowDirection.TopDown; names.AutoSize = true; names.WrapContents = false; names.Margin = new Padding(0);
            var title = Lbl(AboutInfo.Name); title.Font = new Font(Font.FontFamily, 15f, FontStyle.Bold); title.Margin = new Padding(0);
            var ver = Lbl("Version " + AboutInfo.Version()); ver.ForeColor = SystemColors.GrayText; ver.Margin = new Padding(0, 2, 0, 0);
            names.Controls.Add(title); names.Controls.Add(ver);
            head.Controls.Add(names);
            AddWide(head);

            var desc = Lbl(AboutInfo.Description); desc.MaximumSize = new Size(420, 0); desc.Margin = new Padding(0, 0, 0, 4);
            AddWide(desc);
            var promise = Lbl(AboutInfo.Promise); promise.MaximumSize = new Size(420, 0); promise.Margin = new Padding(0, 0, 0, 8);
            AddWide(promise);

            AddWide(Link("Website", delegate { AboutInfo.Open(AboutInfo.Website); }));
            AddWide(Link("Anleitung für Windows", delegate { AboutInfo.Open(AboutInfo.Guide); }));
            AddWide(Link("Quelltext", delegate { AboutInfo.Open(AboutInfo.Source); }));
            AddWide(Link("Problem melden", delegate { AboutInfo.Open(AboutInfo.Issues); }));
            AddWide(Link(AboutInfo.DeviceLinkText, delegate { AboutInfo.Open(AboutInfo.DeviceLinkHere()); }));

            var legal = new FlowLayoutPanel(); legal.AutoSize = true; legal.WrapContents = false; legal.Margin = new Padding(0, 8, 0, 0);
            var cr = Lbl(AboutInfo.CopyrightLine); cr.Margin = new Padding(0, 0, 8, 0);
            legal.Controls.Add(cr);
            legal.Controls.Add(Link("Lizenztext anzeigen", delegate { ShowLicense(); }));
            AddWide(legal);

            Heading("Fehlerbehandlung");
            var hint = Lbl(AboutInfo.DebugHint);
            hint.ForeColor = SystemColors.GrayText; hint.MaximumSize = new Size(420, 0); hint.Margin = new Padding(0, 0, 0, 6);
            AddWide(hint);
            var info = new TextBox();
            info.Multiline = true; info.ReadOnly = true; info.Text = AboutInfo.DebugInfo(); info.Height = 56; info.Width = 420;
            info.ScrollBars = ScrollBars.None; info.TabStop = false;
            AddWide(info);
            Shown += delegate { info.Select(0, 0); };

            // Reihenfolge wie unter Linux: Versionen, Kopieren, Erklärung, Status, „Diagnose erstellen …“.
            // „Schließen“ bleibt nach Systemkonvention unten rechts (docs/gestaltung/README.md, Plattformgrenzen).
            var bClose = Btn("Schließen"); var bCopy = Btn(AboutInfo.Copy); bDiag = Btn("Diagnose erstellen …");
            bClose.DialogResult = DialogResult.Cancel; AcceptButton = bClose; CancelButton = bClose;
            copyTimer = new System.Windows.Forms.Timer(); copyTimer.Interval = AboutInfo.CopiedMs;
            copyTimer.Tick += delegate { copyTimer.Stop(); bCopy.Text = AboutInfo.Copy; };
            Disposed += delegate { copyTimer.Dispose(); };
            bDiag.Click += delegate { CreateDiagnose(); };
            bCopy.Click += delegate
            {
                try
                {
                    Clipboard.SetText(info.Text); bCopy.Text = AboutInfo.Copied;
                    copyTimer.Stop(); copyTimer.Start();   // nach 2 s wieder „Kopieren“ (wie unter Linux, Mac und iPhone)
                }
                catch (Exception ex) { ShowStatus("Kopieren nicht möglich: " + ex.Message, true); }   // im Fenster, nicht als Dialog
            };
            bCopy.Margin = new Padding(0, 4, 0, 0);
            AddWide(bCopy);
            var dhint = Lbl(AboutInfo.DiagnoseHint);
            dhint.ForeColor = SystemColors.GrayText; dhint.MaximumSize = new Size(420, 0); dhint.Margin = new Padding(0, 8, 0, 0);
            AddWide(dhint);
            lStatus = Lbl(""); lStatus.MaximumSize = new Size(420, 0); lStatus.Margin = new Padding(0, 4, 0, 0);
            AddWide(lStatus);
            bDiag.Margin = new Padding(0, 4, 0, 0);
            AddWide(bDiag);
            AddWide(ButtonRow(bClose));
            Controls.Add(table);
        }

        /// Diagnose: Speichern-Dialog, dann alle Zugänge nacheinander abrufen, anonymisieren und speichern.
        void CreateDiagnose()
        {
            var accounts = new List<Account>();
            foreach (var a in cfg.Accounts) if (a.IsComplete) accounts.Add(a.Clone());
            if (accounts.Count == 0)
            {
                ShowStatus(AboutInfo.NoAccount, true);
                return;
            }
            string path;
            using (var dlg = new SaveFileDialog())
            {
                dlg.Title = "Diagnose speichern";
                dlg.Filter = "JSON-Datei (*.json)|*.json";
                dlg.FileName = Diagnose.DefaultFileName;
                dlg.InitialDirectory = Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments);
                dlg.OverwritePrompt = true;
                if (dlg.ShowDialog(this) != DialogResult.OK) return;
                path = dlg.FileName;
            }
            bDiag.Enabled = false;
            ShowStatus(AboutInfo.DiagnoseRunning, false);
            DateTime now = DateTime.Now, today = DateTime.Today;
            ThreadPool.QueueUserWorkItem(delegate
            {
                bool failed = false;
                try { Diagnose.Write(path, Diagnose.Report(accounts, now, today)); }
                catch (Exception) { failed = true; }   // fester Text, nie die Meldung der Ausnahme (SI-7)
                try
                {
                    BeginInvoke((MethodInvoker)delegate
                    {
                        bDiag.Enabled = true;
                        if (failed) ShowStatus(AboutInfo.DiagnoseFailed, true);   // fester Text, rot (SI-7)
                        else ShowStatus(Diagnose.SavedNote(path), false);
                    });
                }
                catch { }
            });
        }

        /// Meldung im Fenster (wie bei Linux, Android, iPhone und Mac): Fehler rot, sonst in der Textfarbe.
        void ShowStatus(string text, bool error)
        {
            lStatus.ForeColor = error ? ColorTranslator.FromHtml(Brand.CancelLight) : SystemColors.ControlText;
            lStatus.Text = text;
        }

        static LinkLabel Link(string text, MethodInvoker action)
        {
            var l = new LinkLabel(); l.Text = text; l.AutoSize = true; l.UseMnemonic = false; l.Margin = new Padding(0, 0, 0, 3);
            var accent = ColorTranslator.FromHtml(Brand.AccentLight);   // Tinte (tokens.json)
            l.LinkColor = accent; l.ActiveLinkColor = accent; l.VisitedLinkColor = accent;
            l.LinkClicked += delegate { action(); };
            return l;
        }

        void ShowLicense()
        {
            using (var f = new LicenseForm()) f.ShowDialog(this);
        }

        /// Der Text der MIT-Lizenz zum Lesen.
        class LicenseForm : DialogBase
        {
            public LicenseForm() : base("MIT-Lizenz")
            {
                table.ColumnStyles[1].Width = 460;
                var box = new TextBox();
                box.Multiline = true; box.ReadOnly = true; box.ScrollBars = ScrollBars.Vertical; box.Size = new Size(460, 260);
                box.Text = AboutInfo.License.Replace("\r\n", "\n").Replace("\n", "\r\n");
                AddWide(box);
                Shown += delegate { box.Select(0, 0); };
                var close = Btn("Schließen");
                close.DialogResult = DialogResult.Cancel; CancelButton = close; AcceptButton = close;
                AddWide(ButtonRow(close));
                Controls.Add(table);
            }
        }
    }
}
