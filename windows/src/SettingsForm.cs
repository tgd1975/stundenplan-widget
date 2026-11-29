using System;
using System.Collections.Generic;
using System.Drawing;
using System.Threading;
using System.Windows.Forms;

namespace StundenplanWidget
{
    public class SettingsForm : Form
    {
        public Config Result;
        readonly Config orig;
        TextBox tSearch, tServer, tSchool, tUser, tPass, tClass;
        ListBox lResults;
        Button bSearch, bTest, bOk, bCancel;
        NumericUpDown nRefresh, nWidth, nOpacity;
        ComboBox cTheme;
        CheckBox cShort, cTeacher, cAutostart;
        Label lStatus;
        TableLayoutPanel table;

        public SettingsForm(Config c)
        {
            orig = c;
            Text = "Stundenplan – Einstellungen";
            FormBorderStyle = FormBorderStyle.FixedDialog;
            MaximizeBox = false; MinimizeBox = false;
            StartPosition = FormStartPosition.CenterScreen;
            ShowInTaskbar = true;
            AutoScaleMode = AutoScaleMode.Font;
            Font = new Font("Segoe UI", 9f);
            AutoSize = true; AutoSizeMode = AutoSizeMode.GrowAndShrink;
            Padding = new Padding(12);

            table = new TableLayoutPanel();
            table.ColumnCount = 3; table.AutoSize = true; table.AutoSizeMode = AutoSizeMode.GrowAndShrink;
            table.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize));
            table.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute, 300));
            table.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize));
            table.Dock = DockStyle.Fill;

            tSearch = Box(""); bSearch = Btn("Suchen");
            AddRow("Schule suchen", tSearch, bSearch);
            lResults = new ListBox(); lResults.Height = 90; lResults.Dock = DockStyle.Fill; lResults.Visible = false;
            lResults.IntegralHeight = false;
            table.Controls.Add(lResults, 1, table.RowCount - 1 + 1); table.SetColumnSpan(lResults, 2); table.RowCount++;
            Hint("Name der Schule oder Ort eingeben, Treffer anklicken – füllt Server und Schulname.");

            tServer = Box(c.Server); AddRow("Server", tServer, null);
            Hint("z. B. nessa.webuntis.com – oder die komplette Adresse der WebUntis-Anmeldeseite einfügen.");
            tSchool = Box(c.School); AddRow("Schulname", tSchool, null);
            tUser = Box(c.User); AddRow("Benutzername", tUser, null);
            tPass = Box(c.Password); tPass.UseSystemPasswordChar = true; AddRow("Passwort", tPass, null);
            tClass = Box(c.ClassName); AddRow("Klasse (optional)", tClass, null);
            Hint("Leer lassen = eigener Stundenplan. Für Eltern-Konten Klasse eintragen (z. B. 8b).");

            nRefresh = Num(5, 240, c.RefreshMinutes); AddRow("Aktualisieren alle", Pair(nRefresh, "Minuten"), null);
            cTheme = new ComboBox(); cTheme.DropDownStyle = ComboBoxStyle.DropDownList;
            cTheme.Items.AddRange(new object[] { "Wie Windows", "Dunkel", "Hell" });
            cTheme.SelectedIndex = c.Theme == "dark" ? 1 : c.Theme == "light" ? 2 : 0;
            AddRow("Design", cTheme, null);
            nWidth = Num(220, 700, c.Width); AddRow("Breite", Pair(nWidth, "Pixel"), null);
            nOpacity = Num(40, 100, c.OpacityPercent); AddRow("Deckkraft", Pair(nOpacity, "%"), null);
            cShort = Chk("Kürzel statt Namen (Fach, Lehrkraft)", c.ShortNames); AddRow("", cShort, null);
            cTeacher = Chk("Lehrkraft anzeigen", c.ShowTeacher); AddRow("", cTeacher, null);
            cAutostart = Chk("Mit Windows starten", Config.AutostartEnabled); AddRow("", cAutostart, null);

            lStatus = new Label(); lStatus.AutoSize = true; lStatus.MaximumSize = new Size(480, 0); lStatus.Padding = new Padding(0, 8, 0, 4);
            table.Controls.Add(lStatus, 0, table.RowCount); table.SetColumnSpan(lStatus, 3); table.RowCount++;

            var buttons = new FlowLayoutPanel();
            buttons.FlowDirection = FlowDirection.RightToLeft; buttons.AutoSize = true; buttons.Dock = DockStyle.Fill;
            bCancel = Btn("Abbrechen"); bOk = Btn("Speichern"); bTest = Btn("Verbindung testen");
            buttons.Controls.Add(bCancel); buttons.Controls.Add(bOk); buttons.Controls.Add(bTest);
            table.Controls.Add(buttons, 0, table.RowCount); table.SetColumnSpan(buttons, 3); table.RowCount++;
            Controls.Add(table);

            AcceptButton = bOk; CancelButton = bCancel;
            bCancel.DialogResult = DialogResult.Cancel;
            bOk.Click += delegate { Save(); };
            bTest.Click += delegate { Test(); };
            bSearch.Click += delegate { Search(); };
            tSearch.KeyDown += delegate (object s, KeyEventArgs e)
            {
                if (e.KeyCode == Keys.Enter) { e.SuppressKeyPress = true; e.Handled = true; Search(); }
            };
            tSearch.Enter += delegate { AcceptButton = null; };
            tSearch.Leave += delegate { AcceptButton = bOk; };
            lResults.SelectedIndexChanged += delegate { PickSchool(); };
            tServer.Leave += delegate { ParseServerField(); };
        }

        // ------------------------------------------------------------ Aufbau
        TextBox Box(string v) { var t = new TextBox(); t.Text = v ?? ""; t.Dock = DockStyle.Fill; return t; }
        Button Btn(string s) { var b = new Button(); b.Text = s; b.AutoSize = true; b.Padding = new Padding(6, 1, 6, 1); return b; }
        Label Lbl(string s) { var l = new Label(); l.Text = s; l.AutoSize = true; l.Anchor = AnchorStyles.Left; return l; }
        CheckBox Chk(string s, bool v) { var c = new CheckBox(); c.Text = s; c.Checked = v; c.AutoSize = true; return c; }
        NumericUpDown Num(int min, int max, int v)
        {
            var n = new NumericUpDown(); n.Minimum = min; n.Maximum = max; n.Value = Math.Min(max, Math.Max(min, v)); n.Width = 80;
            return n;
        }

        Control Pair(Control c, string unit)
        {
            var p = new FlowLayoutPanel(); p.AutoSize = true; p.WrapContents = false; p.Margin = new Padding(0);
            var l = Lbl(unit); l.Margin = new Padding(6, 6, 3, 3);
            p.Controls.Add(c); p.Controls.Add(l);
            return p;
        }

        void AddRow(string label, Control c, Control extra)
        {
            int r = table.RowCount;
            if (label.Length > 0)
            {
                var l = Lbl(label); l.Margin = new Padding(3, 6, 10, 3);
                table.Controls.Add(l, 0, r);
            }
            table.Controls.Add(c, 1, r);
            if (extra != null) table.Controls.Add(extra, 2, r);
            table.RowCount = r + 1;
        }

        void Hint(string s)
        {
            var l = Lbl(s); l.ForeColor = SystemColors.GrayText; l.MaximumSize = new Size(300, 0);
            l.Margin = new Padding(3, 0, 3, 6);
            table.Controls.Add(l, 1, table.RowCount); table.SetColumnSpan(l, 2); table.RowCount++;
        }

        void Status(string s, bool isError)
        {
            lStatus.ForeColor = isError ? Color.Firebrick : SystemColors.ControlText;
            lStatus.Text = s;
        }

        // ------------------------------------------------------------ Aktionen
        void ParseServerField()
        {
            string raw = tServer.Text.Trim();
            if (raw.Length == 0) return;
            string school = UntisClient.SchoolFromUrl(raw);
            if (school.Length > 0) tSchool.Text = school;
            string norm = UntisClient.NormalizeServer(raw);
            if (norm.Length > 0) tServer.Text = norm.StartsWith("https://") ? norm.Substring(8) : norm;
        }

        void Search()
        {
            string q = tSearch.Text;
            bSearch.Enabled = false;
            Status("Suche …", false);
            ThreadPool.QueueUserWorkItem(delegate
            {
                List<SchoolInfo> res = null; string err = null;
                try { res = UntisClient.SearchSchools(q); }
                catch (Exception ex) { err = ex.Message; }
                try
                {
                    BeginInvoke((MethodInvoker)delegate
                    {
                        bSearch.Enabled = true;
                        if (err != null) { Status(err, true); return; }
                        lResults.Items.Clear();
                        foreach (var s in res) lResults.Items.Add(s);
                        lResults.Visible = res.Count > 0;
                        Status(res.Count == 0 ? "Keine Schule gefunden." : res.Count + " Treffer – bitte auswählen.", res.Count == 0);
                    });
                }
                catch { }
            });
        }

        void PickSchool()
        {
            var s = lResults.SelectedItem as SchoolInfo;
            if (s == null) return;
            string server = s.ServerUrl.Length > 0 ? UntisClient.NormalizeServer(s.ServerUrl) : s.Server;
            if (server.StartsWith("https://")) server = server.Substring(8);
            tServer.Text = server;
            tSchool.Text = s.LoginName;
            Status("Ausgewählt: " + s.DisplayName + ". Jetzt Benutzername und Passwort eintragen.", false);
            tUser.Focus();
        }

        Config Collect()
        {
            ParseServerField();
            var c = new Config();
            c.Server = tServer.Text.Trim(); c.School = tSchool.Text.Trim(); c.User = tUser.Text.Trim();
            c.Password = tPass.Text; c.ClassName = tClass.Text.Trim();
            c.RefreshMinutes = (int)nRefresh.Value;
            c.Theme = cTheme.SelectedIndex == 1 ? "dark" : cTheme.SelectedIndex == 2 ? "light" : "auto";
            c.Width = (int)nWidth.Value; c.OpacityPercent = (int)nOpacity.Value;
            c.ShortNames = cShort.Checked; c.ShowTeacher = cTeacher.Checked;
            c.Mode = orig.Mode; c.X = orig.X; c.Y = orig.Y;
            return c;
        }

        void Test()
        {
            Config c = Collect();
            bTest.Enabled = false;
            Status("Verbinde …", false);
            ThreadPool.QueueUserWorkItem(delegate
            {
                string msg; bool bad = false;
                try
                {
                    var list = WidgetForm.Fetch(c, DateTime.Today);
                    var view = Timetable.PickDay(list, DateTime.Now);
                    msg = "Verbindung OK. " + (view.HasDay
                        ? "Angezeigt wird: " + view.Title + " (" + view.DateText + ") mit " + view.Lessons.Count + " Einträgen."
                        : "Keine Stunden in den nächsten zwei Wochen gefunden.");
                }
                catch (Exception ex) { msg = ex.Message; bad = true; }
                try { BeginInvoke((MethodInvoker)delegate { bTest.Enabled = true; Status(msg, bad); }); } catch { }
            });
        }

        void Save()
        {
            Config c = Collect();
            if (c.Server.Length == 0 || c.School.Length == 0 || c.User.Length == 0)
            {
                Status("Bitte Server, Schulname und Benutzername ausfüllen.", true);
                return;
            }
            try { if (cAutostart.Checked != Config.AutostartEnabled) Config.AutostartEnabled = cAutostart.Checked; }
            catch (Exception ex) { Status("Autostart konnte nicht gesetzt werden: " + ex.Message, true); return; }
            Result = c;
            DialogResult = DialogResult.OK;
            Close();
        }
    }
}
