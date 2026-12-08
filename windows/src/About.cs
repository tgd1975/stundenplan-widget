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

    /// Info-Fenster: Symbol, Name, Version, Beschreibung, Lizenz, Links, Fehlerbehandlung.
    public class AboutForm : DialogBase
    {
        readonly Config cfg;
        readonly Button bDiag;
        readonly Label lStatus;
        readonly System.Windows.Forms.Timer copyTimer;

        public AboutForm(Config c) : base(Texte.EinstInfoTitel)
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
            var ver = Lbl(Texte.EinstInfoVersion(AboutInfo.Version())); ver.ForeColor = SystemColors.GrayText; ver.Margin = new Padding(0, 2, 0, 0);
            names.Controls.Add(title); names.Controls.Add(ver);
            head.Controls.Add(names);
            AddWide(head);

            var desc = Lbl(AboutInfo.Description); desc.MaximumSize = new Size(420, 0); desc.Margin = new Padding(0, 0, 0, 4);
            AddWide(desc);
            var promise = Lbl(AboutInfo.Promise); promise.MaximumSize = new Size(420, 0); promise.Margin = new Padding(0, 0, 0, 8);
            AddWide(promise);

            AddWide(Link(Texte.EinstLinkWebsite, delegate { AboutInfo.Open(AboutInfo.Website); }));
            AddWide(Link(Texte.EinstLinkAnleitung, delegate { AboutInfo.Open(AboutInfo.Guide); }));
            AddWide(Link(Texte.EinstLinkQuelltext, delegate { AboutInfo.Open(AboutInfo.Source); }));
            AddWide(Link(Texte.EinstLinkProblemMelden, delegate { AboutInfo.Open(AboutInfo.Issues); }));
            AddWide(Link(AboutInfo.DeviceLinkText, delegate { AboutInfo.Open(AboutInfo.DeviceLinkHere()); }));

            var legal = new FlowLayoutPanel(); legal.AutoSize = true; legal.WrapContents = false; legal.Margin = new Padding(0, 8, 0, 0);
            var cr = Lbl(AboutInfo.CopyrightLine); cr.Margin = new Padding(0, 0, 8, 0);
            legal.Controls.Add(cr);
            legal.Controls.Add(Link(Texte.EinstLizenzAnzeigen, delegate { ShowLicense(); }));
            AddWide(legal);

            Heading(Texte.EinstFehlerbehandlungTitel);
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
            var bClose = Btn(Texte.EinstSchliessen); var bCopy = Btn(AboutInfo.Copy); bDiag = Btn(Texte.EinstDiagnoseErstellen);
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
                catch (Exception ex) { ShowStatus(Texte.EinstKopierenFehler(ex.Message), true); }   // im Fenster, nicht als Dialog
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
                dlg.Title = Texte.EinstDiagnoseSpeichernTitel;
                dlg.Filter = Texte.EinstDateifilterJson + "|*.json";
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
            public LicenseForm() : base(Texte.DialogLizenzTitel)
            {
                table.ColumnStyles[1].Width = 460;
                var box = new TextBox();
                box.Multiline = true; box.ReadOnly = true; box.ScrollBars = ScrollBars.Vertical; box.Size = new Size(460, 260);
                box.Text = AboutInfo.License.Replace("\r\n", "\n").Replace("\n", "\r\n");
                AddWide(box);
                Shown += delegate { box.Select(0, 0); };
                var close = Btn(Texte.EinstSchliessen);
                close.DialogResult = DialogResult.Cancel; CancelButton = close; AcceptButton = close;
                AddWide(ButtonRow(close));
                Controls.Add(table);
            }
        }
    }
}
