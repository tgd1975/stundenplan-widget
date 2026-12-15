using System;
using System.Collections.Generic;
using System.Drawing;
using System.Threading;
using System.Windows.Forms;

namespace StundenplanWidget
{
    /// Farben der Dialoge aus docs/gestaltung/tokens.json (ein Test vergleicht sie mit der Datei).
    public static class Brand
    {
        /// „accent“ im hellen Thema (die Fenster sind hell): Links in der Info. Die Überschriften bleiben in der Systemfarbe.
        public const string AccentLight = "#2b45d4";
        /// „cancel“ (Rotstift) im hellen Thema: Fehlermeldungen in der Info (tokens.json).
        public const string CancelLight = "#c42a22";
    }

    /// Gemeinsame Bausteine der Dialoge (Tabelle aus Beschriftung | Feld | Knopf).
    public class DialogBase : Form
    {
        protected TableLayoutPanel table;
        /// Faktor der Maße des Dialogs gegen 96 dpi und 9 pt: 1 bei 100 %, 1,5 bei 150 % Skalierung des Systems. Aus der Schrift abgeleitet, nicht aus
        /// einer festen Zahl: ein Test kann so eine Skalierung nachstellen (größere Schrift), und die festen Pixelmaße des Dialogs wachsen mit.
        protected readonly float Faktor;
        /// Breite der Hinweise in Pixeln bei 100 %.
        protected int HinweisBreite = 320;

        protected DialogBase(string title) : this(title, 9f) { }

        /// schriftPt: Größe der Schrift (9 pt); nur ein Test setzt eine andere, um eine höhere Skalierung des Systems nachzustellen.
        protected DialogBase(string title, float schriftPt)
        {
            Text = title;
            FormBorderStyle = FormBorderStyle.FixedDialog;
            MaximizeBox = false; MinimizeBox = false;
            StartPosition = FormStartPosition.CenterScreen;
            ShowInTaskbar = true;
            AutoScaleMode = AutoScaleMode.Font;
            Font = new Font("Segoe UI", schriftPt);
            float dpiFaktor = Font.GetHeight() / Font.GetHeight(96f);   // die Skalierung des Systems (GetHeight() nimmt die Auflösung des Bildschirms)
            Faktor = dpiFaktor * schriftPt / 9f;
            AutoSize = true; AutoSizeMode = AutoSizeMode.GrowAndShrink;
            Padding = new Padding(U(12));
            try { Icon = WidgetApp.AppIcon(); } catch { }
            table = NewTable();
        }

        /// Ein Maß in Pixeln bei 100 % → Pixel dieses Dialogs.
        protected int U(int px) { return (int)Math.Round(px * Faktor); }

        /// Eine Tabelle aus Beschriftung | Feld | Knopf.
        protected TableLayoutPanel NewTable()
        {
            var t = new TableLayoutPanel();
            t.ColumnCount = 3; t.AutoSize = true; t.AutoSizeMode = AutoSizeMode.GrowAndShrink;
            t.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize));
            t.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute, U(320)));
            t.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize));
            t.Dock = DockStyle.Fill;
            return t;
        }

        /// Ob ein Dialog, der höher ist als der Bildschirm, rollbar wird (kleine Laptops) – der Einstellungsdialog hat Reiter und rollt nie.
        protected virtual bool ScrollIfTooHigh { get { return true; } }

        /// Höher als der Bildschirm (kleine Laptops): rollbar statt abgeschnitten.
        protected override void OnLoad(EventArgs e)
        {
            base.OnLoad(e);
            if (!ScrollIfTooHigh) return;
            Rectangle wa = Screen.FromPoint(Cursor.Position).WorkingArea;
            if (Height <= wa.Height - 20) return;
            Size pref = Size;
            AutoSize = false;
            table.Dock = DockStyle.None;
            table.Location = new Point(Padding.Left, Padding.Top);
            AutoScroll = true;
            Size = new Size(pref.Width + SystemInformation.VerticalScrollBarWidth + 4, wa.Height - 20);
            Location = new Point(wa.Left + Math.Max(0, (wa.Width - Width) / 2), wa.Top + 10);
        }

        protected static TextBox Box(string v) { var t = new TextBox(); t.Text = v ?? ""; t.Dock = DockStyle.Fill; return t; }
        protected static Button Btn(string s) { var b = new Button(); b.Text = s; b.AutoSize = true; b.Padding = new Padding(6, 1, 6, 1); return b; }
        protected static Label Lbl(string s) { var l = new Label(); l.Text = s; l.UseMnemonic = false; l.AutoSize = true; l.Anchor = AnchorStyles.Left; return l; }
        protected static CheckBox Chk(string s, bool v) { var c = new CheckBox(); c.Text = s; c.Checked = v; c.AutoSize = true; return c; }
        protected NumericUpDown Num(int min, int max, int v)
        {
            var n = new NumericUpDown(); n.Minimum = min; n.Maximum = max; n.Value = Math.Min(max, Math.Max(min, v)); n.Width = U(80);
            return n;
        }

        protected static Control Pair(Control c, string unit)
        {
            var p = new FlowLayoutPanel(); p.AutoSize = true; p.WrapContents = false; p.Margin = new Padding(0);
            var l = Lbl(unit); l.Margin = new Padding(6, 6, 3, 3);
            p.Controls.Add(c); p.Controls.Add(l);
            return p;
        }

        protected void AddRow(string label, Control c, Control extra)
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

        protected void AddWide(Control c)
        {
            table.Controls.Add(c, 0, table.RowCount); table.SetColumnSpan(c, 3); table.RowCount++;
        }

        protected void Heading(string s)
        {
            var l = Lbl(s);
            l.Font = new Font(Font, FontStyle.Bold);
            l.Margin = new Padding(3, table.RowCount == 0 ? 0 : 12, 3, 4);
            AddWide(l);
        }

        protected void Hint(string s)
        {
            var l = Lbl(s); l.ForeColor = SystemColors.GrayText; l.MaximumSize = new Size(U(HinweisBreite), 0);
            l.Margin = new Padding(3, 0, 3, 6);
            table.Controls.Add(l, 1, table.RowCount); table.SetColumnSpan(l, 2); table.RowCount++;
        }

        protected FlowLayoutPanel ButtonRow(params Button[] buttons)
        {
            var p = new FlowLayoutPanel();
            p.FlowDirection = FlowDirection.RightToLeft; p.AutoSize = true; p.Dock = DockStyle.Fill;
            p.Margin = new Padding(0, 8, 0, 0);
            foreach (var b in buttons) p.Controls.Add(b);
            return p;
        }
    }

    /// „Zugänge & Einstellungen“ mit Reitern (wie am Mac und unter Linux): Zugänge, Widgets, Anordnung, Darstellung, Allgemein. Fest hoch, ohne
    /// Rollen: auch bei 150 % Skalierung auf 1366 × 768 passt jeder Reiter auf den Bildschirm. Unter den Reitern stehen Abbrechen und Speichern.
    public class SettingsForm : DialogBase
    {
        public Config Result;
        /// Ergebnis des Verbindungstests je Zugang (wird als erster Stand übernommen).
        public readonly Dictionary<string, AccountData> TestedData = new Dictionary<string, AccountData>();
        readonly Config work;
        readonly Dictionary<string, AccountData> states;
        readonly List<Bildschirm> screens;
        readonly TabControl tabs = new TabControl();
        readonly List<TableLayoutPanel> pageTables = new List<TableLayoutPanel>();
        ListBox lAccounts, lKids, lWidgets;
        Button bAdd, bEdit, bRemove, bKid, bOk, bCancel, bAbout, bUp, bDown;
        NumericUpDown nRefresh, nWidth, nOpacity, nOffset, nHeight, nColumns, nScale;
        ComboBox cTheme, cDesign, cFest, cHeight, cLayout, cSide, cScreen;
        Label lScreenMissing;
        List<BildschirmWahl> screenChoices;
        string missingScreen = "";   // der gemerkte Bildschirm, der nicht angeschlossen ist („Bildschirm 2 (nicht angeschlossen)“), sonst leer
        bool updating;
        CheckBox cShort, cTeacher, cAutostart;
        Label lStatus;

        /// Die Reiter in dieser Reihenfolge (auf Linux, Mac und Windows gleich), mit den Titeln aus gemeinsam/texte.json.
        public static string[] TabTitles()
        {
            return new string[] { Texte.EinstReiterZugaenge, Texte.EinstReiterWidgets, Texte.EinstReiterAnordnung, Texte.EinstReiterDarstellung, Texte.EinstReiterAllgemein };
        }

        /// Nach den Reitern ohne Rollen: Der Dialog rollt nie, er hat Reiter.
        protected override bool ScrollIfTooHigh { get { return false; } }

        class AccountEntry
        {
            public Account A; public string Text = "";
            public override string ToString() { return Text; }
        }

        class WidgetEntry
        {
            public WidgetDef W; public string Text = "";
            public override string ToString() { return Text; }
        }

        class KidEntry
        {
            public string Key = "", Original = "", Text = "";
            public override string ToString() { return Text; }
        }

        public SettingsForm(Config c, Dictionary<string, AccountData> currentStates) : this(c, currentStates, null, 9f) { }

        /// bildschirme: die Bildschirme für die Auswahl „Bildschirm“ (null: die des Systems). schriftPt: nur für Tests (150 % Skalierung nachstellen).
        public SettingsForm(Config c, Dictionary<string, AccountData> currentStates, List<Bildschirm> bildschirme, float schriftPt = 9f)
            : base(Texte.EinstFenstertitel, schriftPt)
        {
            work = c.Clone();
            states = currentStates;
            screens = bildschirme ?? Monitore.Lese();
            HinweisBreite = 440;   // die Hinweise stehen unter Feld und Knopf (zwei Spalten breit)

            // ---- Zugänge
            NewPage(Texte.EinstReiterZugaenge);
            Heading(Texte.EinstUeberschriftZugaenge);
            lAccounts = new ListBox(); lAccounts.Height = U(64); lAccounts.Dock = DockStyle.Fill; lAccounts.IntegralHeight = false;
            var accButtons = new FlowLayoutPanel(); accButtons.FlowDirection = FlowDirection.TopDown; accButtons.WrapContents = false; accButtons.AutoSize = true; accButtons.Margin = new Padding(0);
            bAdd = Btn(Texte.EinstHinzufuegen); bEdit = Btn(Texte.EinstAendernTooltip); bRemove = Btn(Texte.EinstEntfernen);
            foreach (var b in new[] { bAdd, bEdit, bRemove }) { b.Dock = DockStyle.Top; b.MinimumSize = new Size(U(110), 0); accButtons.Controls.Add(b); }
            AddRow(Texte.EinstReiterZugaenge, lAccounts, accButtons);
            Hint(Texte.EinstZugaengeBeschreibung);

            lKids = new ListBox(); lKids.Height = U(64); lKids.Dock = DockStyle.Fill; lKids.IntegralHeight = false;
            bKid = Btn(Texte.EinstAendernTooltip); bKid.MinimumSize = new Size(U(110), 0);
            AddRow(Texte.EinstReiterKinder, lKids, bKid);
            Hint(Texte.EinstKinderBeschreibung);

            // ---- Widgets
            NewPage(Texte.EinstReiterWidgets);
            lWidgets = new ListBox(); lWidgets.Height = U(76); lWidgets.Dock = DockStyle.Fill; lWidgets.IntegralHeight = false;
            var order = new FlowLayoutPanel(); order.FlowDirection = FlowDirection.TopDown; order.WrapContents = false; order.AutoSize = true; order.Margin = new Padding(0);
            bUp = Btn(Texte.EinstKnopfNachVorn); bDown = Btn(Texte.EinstKnopfNachHinten);
            foreach (var b in new[] { bUp, bDown }) { b.Dock = DockStyle.Top; b.MinimumSize = new Size(U(110), 0); order.Controls.Add(b); }
            var tips = new ToolTip();
            tips.SetToolTip(bUp, Texte.EinstNachVorn); tips.SetToolTip(bDown, Texte.EinstNachHinten);
            AddRow(Texte.EinstReiterWidgets, lWidgets, order);
            Hint(Texte.EinstWidgetsBeschreibung);
            cHeight = new ComboBox(); cHeight.DropDownStyle = ComboBoxStyle.DropDownList;
            cHeight.Items.AddRange(new object[] { Texte.EinstHoeheInhalt, Texte.EinstHoeheFest });
            cHeight.Width = U(200);
            AddRow(Texte.EinstHoehe, cHeight, null);
            nHeight = Num(Config.MinHeight, Config.MaxHeight, Config.DefaultFixedHeight); nHeight.Increment = 10;
            AddRow(Texte.EinstHoeheFestPx, nHeight, null);
            Hint(Texte.EinstHoeheFestHinweis);
            nScale = Num(Groesse.Min, Groesse.Max, Groesse.Standard); nScale.Increment = Groesse.Step;
            AddRow(Texte.EinstGroesse, Pair(nScale, "%"), null);
            Hint(Texte.EinstGroesseHinweis);

            // ---- Anordnung
            NewPage(Texte.EinstReiterAnordnung);
            Heading(Texte.EinstAnordnungTitel);
            cLayout = new ComboBox(); cLayout.DropDownStyle = ComboBoxStyle.DropDownList;
            foreach (string l in Arranger.Layouts) cLayout.Items.Add(Arranger.LayoutTitle(l));
            cLayout.SelectedIndex = Math.Max(0, Array.IndexOf(Arranger.Layouts, work.Layout));
            cLayout.Width = U(280);
            AddRow(Texte.EinstAnordnung, cLayout, null);
            cSide = new ComboBox(); cSide.DropDownStyle = ComboBoxStyle.DropDownList;
            foreach (string sd in Arranger.Sides) cSide.Items.Add(Arranger.SideTitle(sd));
            cSide.SelectedIndex = Math.Max(0, Array.IndexOf(Arranger.Sides, work.LayoutSide));
            cSide.Width = U(200);
            AddRow(Texte.EinstAusrichtung, cSide, null);
            nColumns = Num(1, 6, work.LayoutColumns); AddRow(Texte.EinstSpalten, Pair(nColumns, Texte.EinstSpaltenEinheit), null);
            Hint(Texte.EinstAnordnungBeschreibung + " " + Texte.EinstAnordnungZiehenHinweis);
            cScreen = new ComboBox(); cScreen.DropDownStyle = ComboBoxStyle.DropDownList;
            bool missing;
            screenChoices = Bildschirme.Choices(screens, work.Screen, work.ScreenNr, out missing);
            if (missing) missingScreen = work.Screen;
            foreach (var wahl in screenChoices) cScreen.Items.Add(wahl);
            cScreen.SelectedIndex = Math.Max(0, screenChoices.FindIndex(delegate (BildschirmWahl w) { return w.Key == work.Screen; }));
            cScreen.Width = U(320);
            AddRow(Texte.EinstBildschirm, cScreen, null);
            Hint(Texte.EinstBildschirmHinweis);
            lScreenMissing = Lbl(Texte.EinstBildschirmFehltHinweis); lScreenMissing.ForeColor = SystemColors.GrayText;
            lScreenMissing.MaximumSize = new Size(U(HinweisBreite), 0); lScreenMissing.Margin = new Padding(3, 0, 3, 6); lScreenMissing.Visible = missing;
            table.Controls.Add(lScreenMissing, 1, table.RowCount); table.SetColumnSpan(lScreenMissing, 2); table.RowCount++;

            // ---- Darstellung
            NewPage(Texte.EinstReiterDarstellung);
            cTheme = new ComboBox(); cTheme.DropDownStyle = ComboBoxStyle.DropDownList;
            cTheme.Items.AddRange(new object[] { Texte.EinstGrunddesignSystem, Texte.EinstGrunddesignDunkel, Texte.EinstGrunddesignHell });
            cTheme.SelectedIndex = work.Theme == "dark" ? 1 : work.Theme == "light" ? 2 : 0;
            cTheme.Width = U(200);
            AddRow(Texte.EinstGrunddesign, cTheme, null);
            nOpacity = Num(40, 100, work.OpacityPercent); AddRow(Texte.EinstDeckkraft, Pair(nOpacity, "%"), null);
            Heading(Texte.EinstDesign);
            cDesign = new ComboBox(); cDesign.DropDownStyle = ComboBoxStyle.DropDownList;
            cDesign.Items.AddRange(new object[] { Texte.DesignStandard, Texte.DesignSaisonal });
            cDesign.Items.AddRange(Feste.ColorThemeNames);
            cDesign.SelectedIndex = Math.Max(0, Array.IndexOf(Feste.Designs, work.Design));
            cDesign.Width = U(200);
            AddRow(Texte.EinstDesign, cDesign, null);

            Heading(Texte.EinstFesteTitel);
            Hint(Texte.EinstFesteBeschreibung);
            cFest = new ComboBox(); cFest.DropDownStyle = ComboBoxStyle.DropDownList;
            cFest.Items.Add(Texte.EinstFestKeines);
            foreach (string f in Feste.Festivals) cFest.Items.Add(Feste.FestivalName(f));
            cFest.SelectedIndex = Array.IndexOf(Feste.Festivals, work.Festival) + 1;
            cFest.Width = U(280);
            AddRow(Texte.EinstFest, cFest, null);
            nOffset = Num(-2, 2, work.IslamicOffset); nOffset.Width = U(60);
            AddRow(Texte.EinstRamadanVerschieben, nOffset, null);
            Hint(Texte.EinstRamadanHinweis);

            // ---- Allgemein
            NewPage(Texte.EinstReiterAllgemein);
            Heading(Texte.EinstReiterAnzeige);
            nRefresh = Num(5, 240, work.RefreshMinutes); AddRow(Texte.EinstNeuLadenMinuten, nRefresh, null);
            nWidth = Num(Config.MinWidth, Config.MaxWidth, work.DefaultWidth); AddRow(Texte.EinstBreiteNeuerWidgets, Pair(nWidth, Texte.EinstEinheitPixel), null);
            cShort = Chk(Texte.EinstKuerzelStattNamen, work.ShortNames); AddRow("", cShort, null);
            cTeacher = Chk(Texte.EinstLehrkraftAnzeigen, work.ShowTeacher); AddRow("", cTeacher, null);
            cAutostart = Chk(Texte.EinstAutostart, Config.AutostartEnabled); AddRow("", cAutostart, null);
            bAbout = Btn(Texte.EinstInfo); bAbout.MinimumSize = new Size(U(110), 0);
            AddRow("", bAbout, null);

            // ---- Reiter, Meldung und Knöpfe
            foreach (var t in pageTables) t.Dock = DockStyle.Top;
            var main = new TableLayoutPanel();
            main.ColumnCount = 1; main.AutoSize = true; main.AutoSizeMode = AutoSizeMode.GrowAndShrink; main.Dock = DockStyle.Fill;
            tabs.Dock = DockStyle.Top;
            main.Controls.Add(tabs, 0, 0);
            lStatus = new Label(); lStatus.UseMnemonic = false; lStatus.AutoSize = true; lStatus.MaximumSize = new Size(U(500), 0); lStatus.Padding = new Padding(0, U(8), 0, 0);
            lStatus.ForeColor = ColorTranslator.FromHtml(Brand.CancelLight);
            main.Controls.Add(lStatus, 0, 1);
            bCancel = Btn(Texte.EinstAbbrechen); bOk = Btn(Texte.Speichern);
            main.Controls.Add(ButtonRow(bCancel, bOk), 0, 2);
            main.RowCount = 3;
            table = main;
            Controls.Add(main);

            AcceptButton = bOk; CancelButton = bCancel;
            bCancel.DialogResult = DialogResult.Cancel;
            bOk.Click += delegate { Save(); };
            bAbout.Click += delegate { using (var f = new AboutForm(work)) f.ShowDialog(this); };
            bAdd.Click += delegate { EditAccount(null); };
            bEdit.Click += delegate { var e = lAccounts.SelectedItem as AccountEntry; if (e != null) EditAccount(e.A); };
            lAccounts.DoubleClick += delegate { var e = lAccounts.SelectedItem as AccountEntry; if (e != null) EditAccount(e.A); };
            bRemove.Click += delegate { RemoveAccount(); };
            lAccounts.SelectedIndexChanged += delegate { UpdateButtons(); };
            bKid.Click += delegate { EditKid(); };
            lKids.DoubleClick += delegate { EditKid(); };
            lKids.SelectedIndexChanged += delegate { UpdateButtons(); };
            cDesign.SelectedIndexChanged += delegate { UpdateButtons(); };
            cFest.SelectedIndexChanged += delegate { UpdateButtons(); };
            lWidgets.SelectedIndexChanged += delegate { ShowWidget(); UpdateButtons(); };
            bUp.Click += delegate { MoveWidget(-1); };
            bDown.Click += delegate { MoveWidget(1); };
            cHeight.SelectedIndexChanged += delegate { SetHeight(); };
            nHeight.ValueChanged += delegate { SetHeight(); };
            nScale.ValueChanged += delegate { SetHeight(); };
            cLayout.SelectedIndexChanged += delegate { UpdateButtons(); };
            cScreen.SelectedIndexChanged += delegate { var w = cScreen.SelectedItem as BildschirmWahl; lScreenMissing.Visible = w != null && w.Key.Length > 0 && w.Key == missingScreen; };
            FillLists();
        }

        /// Ein neuer Reiter mit eigener Tabelle; die Zeilen der folgenden AddRow, Heading und Hint kommen hinein.
        void NewPage(string title)
        {
            var page = new TabPage(title);
            page.UseVisualStyleBackColor = true;
            page.Padding = new Padding(U(10));
            table = NewTable();
            table.Dock = DockStyle.Top;
            page.Controls.Add(table);
            pageTables.Add(table);
            tabs.TabPages.Add(page);
        }

        /// Die Reiter, nur für Tests und Bilder.
        public TabControl Reiter { get { return tabs; } }

        /// Der Reiter ist so hoch wie der höchste Inhalt (der Dialog wechselt beim Reiterwechsel nicht seine Größe) und so breit wie der breiteste;
        /// Fenster und Mitte werden danach angepasst. Nach dem Anlegen des Fensters, weil erst dann der Rand des Reiters feststeht.
        void SizeTabs()
        {
            int w = 0, h = 0;
            foreach (var t in pageTables)
            {
                Size pref = t.GetPreferredSize(Size.Empty);
                w = Math.Max(w, pref.Width); h = Math.Max(h, pref.Height);
            }
            // Rand und Leiste des Reiters: gemessen, mindestens so viel wie üblich (die Leiste ist etwa 26 px hoch, der Rand 4 px)
            Size extra = tabs.Size - tabs.DisplayRectangle.Size;
            extra = new Size(Math.Max(extra.Width, U(10)), Math.Max(extra.Height, U(34)));
            Size want = new Size(w + 2 * U(10) + extra.Width, h + 2 * U(10) + extra.Height);
            tabs.MinimumSize = tabs.MaximumSize = tabs.Size = want;
        }

        protected override void OnLoad(EventArgs e)
        {
            SizeTabs();
            base.OnLoad(e);
            CenterToScreen();
        }

        protected override void OnShown(EventArgs e)
        {
            base.OnShown(e);
            if (work.Accounts.Count == 0) BeginInvoke((MethodInvoker)delegate { EditAccount(null); });
        }

        AccountData DataFor(Account a)
        {
            AccountData d;
            if (TestedData.TryGetValue(a.Id, out d)) return d;
            if (states != null && states.TryGetValue(a.Id, out d)) return d;
            return null;
        }

        /// Anzeigename des Kindes eines Widgets: wie die Kinder in der Liste oben, sonst „Alle …“.
        string KidText(WidgetDef w)
        {
            if (w.ChildKey.Length == 0) return w.Kind == "overview" || w.Kind == "messages" ? Texte.EinstKindAlleZusammenKlein : Texte.EinstKindAlleKinderKlein;
            foreach (var a in work.Accounts)
            {
                var d = DataFor(a);
                if (d == null) continue;
                foreach (var cd in d.Children)
                {
                    string key = a.Id + ":" + cd.Child.Id, alias;
                    if (key == w.ChildKey) return work.Aliases.TryGetValue(key, out alias) ? alias : cd.Child.Name;
                }
            }
            return w.ChildKey;
        }

        /// Eine Zeile der Liste: Art – Kind · Höhe · Größe.
        string WidgetText(WidgetDef w)
        {
            return Texte.EinstWidgetTitel(Config.KindTitle(w.Kind), KidText(w)) + "  ·  " + (w.Height > 0 ? Texte.EinstWidgetHoehePx(w.Height) : Texte.EinstWidgetHoeheInhalt)
                 + (w.Scale == Groesse.Standard ? "" : "  ·  " + Texte.EinstGroesseProzent(w.Scale));   // „· N %“ nur bei einer anderen Größe als 100 (wie Linux)
        }

        void FillWidgets()
        {
            int sel = lWidgets.SelectedIndex;
            updating = true;
            lWidgets.Items.Clear();
            foreach (var w in work.Widgets)
            {
                var e = new WidgetEntry();
                e.W = w;
                e.Text = WidgetText(w);
                lWidgets.Items.Add(e);
            }
            if (lWidgets.Items.Count > 0) lWidgets.SelectedIndex = Math.Max(0, Math.Min(lWidgets.Items.Count - 1, sel));
            updating = false;
            ShowWidget();
        }

        /// Höhe des gewählten Widgets in die Felder.
        void ShowWidget()
        {
            if (updating) return;
            var e = lWidgets.SelectedItem as WidgetEntry;
            updating = true;
            cHeight.SelectedIndex = e != null && e.W.Height > 0 ? 1 : 0;
            nHeight.Value = e != null && e.W.Height > 0 ? Math.Min(Config.MaxHeight, Math.Max(Config.MinHeight, e.W.Height)) : Config.DefaultFixedHeight;
            nScale.Value = e != null ? e.W.Scale : Groesse.Standard;
            updating = false;
            UpdateButtons();
        }

        void SetHeight()
        {
            if (updating) return;
            var e = lWidgets.SelectedItem as WidgetEntry;
            if (e == null) return;
            e.W.Height = cHeight.SelectedIndex == 1 ? (int)nHeight.Value : 0;
            e.W.Scale = Groesse.Norm((double)nScale.Value);   // 82 wird 80: auf den nächsten Fünfer, wie beim Lesen der Einstellung
            int i = lWidgets.SelectedIndex;
            updating = true;
            if (nScale.Value != e.W.Scale) nScale.Value = e.W.Scale;
            e.Text = WidgetText(e.W);
            lWidgets.Items[i] = e;   // Text neu lesen
            updating = false;
            UpdateButtons();
        }

        void MoveWidget(int delta)
        {
            int i = lWidgets.SelectedIndex, j = i + delta;
            if (i < 0 || j < 0 || j >= work.Widgets.Count) return;
            var w = work.Widgets[i];
            work.Widgets.RemoveAt(i);
            work.Widgets.Insert(j, w);
            FillWidgets();
            lWidgets.SelectedIndex = j;
        }

        void FillLists()
        {
            FillWidgets();
            int selAi = lAccounts.SelectedIndex, selKi = lKids.SelectedIndex;
            lAccounts.Items.Clear();
            lKids.Items.Clear();
            foreach (var a in work.Accounts)
            {
                var d = DataFor(a);
                var names = new List<string>();
                if (d != null)
                    foreach (var cd in d.Children)
                    {
                        string alias, key = a.Id + ":" + cd.Child.Id;
                        names.Add(work.Aliases.TryGetValue(key, out alias) ? alias : cd.Child.Name);
                        var ke = new KidEntry();
                        ke.Key = key; ke.Original = cd.Child.Name;
                        string bday;
                        work.Birthdays.TryGetValue(key, out bday);
                        ke.Text = (alias ?? cd.Child.Name) + (alias != null && alias != cd.Child.Name ? "  (" + cd.Child.Name + ")" : "")
                                + (cd.Child.ClassName.Length > 0 ? ", " + cd.Child.ClassName : "")
                                + (!string.IsNullOrEmpty(bday) ? ", " + Texte.EinstKindGeburtstagZeile(bday) : "");
                        lKids.Items.Add(ke);
                    }
                var ae = new AccountEntry();
                ae.A = a;
                ae.Text = a.Label + "  –  " + (names.Count > 0 ? string.Join(", ", names.ToArray()) : d != null && d.Error.Length > 0 ? d.Error : Texte.ZugangKeineDaten);
                lAccounts.Items.Add(ae);
            }
            if (lAccounts.Items.Count > 0) lAccounts.SelectedIndex = Math.Max(0, Math.Min(lAccounts.Items.Count - 1, selAi));
            if (lKids.Items.Count > 0) lKids.SelectedIndex = Math.Max(0, Math.Min(lKids.Items.Count - 1, selKi));
            UpdateButtons();
        }

        void UpdateButtons()
        {
            bEdit.Enabled = bRemove.Enabled = lAccounts.SelectedItem != null;
            bKid.Enabled = lKids.SelectedItem != null;
            int wi = lWidgets.SelectedIndex;
            bUp.Enabled = wi > 0;
            bDown.Enabled = wi >= 0 && wi < lWidgets.Items.Count - 1;
            cHeight.Enabled = lWidgets.SelectedItem != null;
            nHeight.Enabled = lWidgets.SelectedItem != null && cHeight.SelectedIndex == 1;
            nScale.Enabled = lWidgets.SelectedItem != null;
            cSide.Enabled = cLayout.SelectedIndex > 0;
            nColumns.Enabled = cLayout.SelectedIndex > 0 && Arranger.Layouts[cLayout.SelectedIndex] == "block";
            nOffset.Enabled = cFest.SelectedIndex > 0 && Feste.Festivals[cFest.SelectedIndex - 1] == "ramadan";
        }

        void EditAccount(Account a)
        {
            bool isNew = a == null;
            var edit = isNew ? new Account() : a.Clone();
            if (isNew) edit.Id = work.NewAccountId();
            using (var f = new AccountForm(edit))
            {
                if (f.ShowDialog(this) != DialogResult.OK) return;
                if (isNew) work.Accounts.Add(f.Result);
                else work.Accounts[work.Accounts.IndexOf(a)] = f.Result;
                if (f.TestedData != null) TestedData[f.Result.Id] = f.TestedData;
                else TestedData.Remove(f.Result.Id);
            }
            FillLists();
            lAccounts.SelectedIndex = isNew ? lAccounts.Items.Count - 1 : lAccounts.SelectedIndex;
        }

        void RemoveAccount()
        {
            var e = lAccounts.SelectedItem as AccountEntry;
            if (e == null) return;
            if (MessageBox.Show(this, Texte.EinstZugangEntfernenFrage(e.A.Label), Texte.AppNameKurz, MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes)
                return;
            work.Accounts.Remove(e.A);
            TestedData.Remove(e.A.Id);
            string prefix = e.A.Id + ":";
            foreach (var k in new List<string>(work.Aliases.Keys)) if (k.StartsWith(prefix)) work.Aliases.Remove(k);
            foreach (var k in new List<string>(work.Birthdays.Keys)) if (k.StartsWith(prefix)) work.Birthdays.Remove(k);
            FillLists();
        }

        void EditKid()
        {
            var e = lKids.SelectedItem as KidEntry;
            if (e == null) return;
            string alias, bday;
            if (!work.Aliases.TryGetValue(e.Key, out alias)) alias = e.Original;
            work.Birthdays.TryGetValue(e.Key, out bday);
            using (var f = new KidForm(e.Original, alias, bday ?? ""))
            {
                if (f.ShowDialog(this) != DialogResult.OK) return;
                if (f.DisplayName.Length > 0 && f.DisplayName != e.Original) work.Aliases[e.Key] = f.DisplayName;
                else work.Aliases.Remove(e.Key);
                if (f.Birthday.Length > 0) work.Birthdays[e.Key] = f.Birthday;
                else work.Birthdays.Remove(e.Key);
            }
            FillLists();
        }

        void Save()
        {
            try { if (cAutostart.Checked != Config.AutostartEnabled) Config.AutostartEnabled = cAutostart.Checked; }
            catch (Exception ex) { lStatus.Text = Texte.EinstAutostartFehler(ex.Message); return; }
            work.RefreshMinutes = (int)nRefresh.Value;
            work.Theme = cTheme.SelectedIndex == 1 ? "dark" : cTheme.SelectedIndex == 2 ? "light" : "auto";
            work.DefaultWidth = (int)nWidth.Value;
            work.OpacityPercent = (int)nOpacity.Value;
            work.ShortNames = cShort.Checked; work.ShowTeacher = cTeacher.Checked;
            work.Design = Feste.Designs[Math.Max(0, cDesign.SelectedIndex)];
            work.Festival = cFest.SelectedIndex > 0 ? Feste.Festivals[cFest.SelectedIndex - 1] : "";
            work.IslamicOffset = (int)nOffset.Value;
            work.Layout = Arranger.Layouts[Math.Max(0, cLayout.SelectedIndex)];
            work.LayoutSide = Arranger.Sides[Math.Max(0, cSide.SelectedIndex)];
            work.LayoutColumns = (int)nColumns.Value;
            var wahl = cScreen.SelectedItem as BildschirmWahl;
            work.Screen = wahl != null ? wahl.Key : "";
            work.ScreenNr = wahl != null && wahl.Key.Length > 0 ? wahl.Number : 0;   // die Nummer nur als Hinweis für „Bildschirm 2 (nicht angeschlossen)“
            Result = work;
            DialogResult = DialogResult.OK;
            Close();
        }
    }

    /// Anzeigename und Geburtstag eines Kindes.
    public class KidForm : DialogBase
    {
        public string DisplayName = "", Birthday = "";
        readonly TextBox tName, tBirthday;
        readonly Label lStatus;

        public KidForm(string original, string alias, string birthday) : base(Texte.EinstKindDialogTitel(original))
        {
            tName = Box(alias); AddRow(Texte.EinstAnzeigename, tName, null);
            Hint(Texte.EinstAnzeigenameHinweis(original));
            tBirthday = Box(birthday); AddRow(Texte.EinstGeburtstag, tBirthday, null);
            Hint(Texte.EinstGeburtstagHinweis);
            lStatus = new Label(); lStatus.UseMnemonic = false; lStatus.AutoSize = true; lStatus.ForeColor = ColorTranslator.FromHtml(Brand.CancelLight); lStatus.Padding = new Padding(0, 6, 0, 0);
            AddWide(lStatus);
            var bCancel = Btn(Texte.EinstAbbrechen); var bOk = Btn("OK");
            AddWide(ButtonRow(bCancel, bOk));
            Controls.Add(table);
            AcceptButton = bOk; CancelButton = bCancel;
            bCancel.DialogResult = DialogResult.Cancel;
            bOk.Click += delegate
            {
                string b = tBirthday.Text.Trim();
                if (b.Length > 0 && !Feste.IsBirthdayValid(b)) { lStatus.Text = Texte.EinstGeburtstagUngueltig; return; }
                DisplayName = tName.Text.Trim();
                Birthday = b;
                DialogResult = DialogResult.OK;
                Close();
            };
        }
    }

    /// Ein Zugang: Schulsuche, Server, Schulname, Benutzer, Passwort, Klasse, Verbindungstest.
    public class AccountForm : DialogBase
    {
        public Account Result;
        public AccountData TestedData;   // nur, wenn der Test mit genau diesen Werten erfolgreich war
        readonly Account orig;
        Account tested;
        TextBox tSearch, tServer, tSchool, tUser, tPass, tClass;
        ListBox lResults;
        Button bSearch, bTest, bOk, bCancel;
        Label lStatus;

        public AccountForm(Account a) : base(Texte.EinstZugangDialogTitel)
        {
            orig = a;
            tSearch = Box(""); bSearch = Btn(Texte.EinstSuchen);
            AddRow(Texte.EinstSchuleSuchen, tSearch, bSearch);
            lResults = new ListBox(); lResults.Height = 90; lResults.Dock = DockStyle.Fill; lResults.Visible = false;
            lResults.IntegralHeight = false;
            table.Controls.Add(lResults, 1, table.RowCount); table.SetColumnSpan(lResults, 2); table.RowCount++;
            Hint(Texte.EinstSchuleBeschreibung);

            tServer = Box(a.Server); AddRow(Texte.EinstServer, tServer, null);
            Hint(Texte.EinstServerHinweis);
            tSchool = Box(a.School); AddRow(Texte.EinstLoginName, tSchool, null);
            tUser = Box(a.User); AddRow(Texte.EinstBenutzername, tUser, null);
            tPass = Box(a.Password); tPass.UseSystemPasswordChar = true; AddRow(Texte.Passwort, tPass, null);
            Hint(Texte.EinstAnmeldungBeschreibung);
            tClass = Box(a.ClassName); AddRow(Texte.EinstKlasse, tClass, null);
            Hint(Texte.EinstKlasseHinweis);

            lStatus = new Label(); lStatus.UseMnemonic = false; lStatus.AutoSize = true; lStatus.MaximumSize = new Size(500, 0); lStatus.Padding = new Padding(0, 8, 0, 4);
            AddWide(lStatus);
            bCancel = Btn(Texte.EinstAbbrechen); bOk = Btn("OK"); bTest = Btn(Texte.EinstVerbindungTesten);
            AddWide(ButtonRow(bCancel, bOk, bTest));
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

        protected override void OnShown(EventArgs e)
        {
            base.OnShown(e);
            if (orig.Server.Length == 0) tSearch.Focus();
        }

        void Status(string s, bool isError)
        {
            lStatus.ForeColor = isError ? ColorTranslator.FromHtml(Brand.CancelLight) : SystemColors.ControlText;
            lStatus.Text = s;
        }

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
            Status(Texte.EinstSucheLaeuft, false);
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
                        Status(res.Count == 0 ? Texte.SchuleKeineGefunden : Texte.SchuleTreffer(res.Count) + " – " + Texte.HinweisTrefferWaehlen, res.Count == 0);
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
            Status(Texte.EinstSchuleAusgewaehlt(s.DisplayName) + " " + Texte.HinweisZugangsdatenEintragen, false);
            tUser.Focus();
        }

        Account Collect()
        {
            ParseServerField();
            var a = orig.Clone();
            a.Server = tServer.Text.Trim(); a.School = tSchool.Text.Trim(); a.User = tUser.Text.Trim();
            a.Password = tPass.Text; a.ClassName = tClass.Text.Trim();
            return a;
        }

        static bool Same(Account a, Account b)
        {
            return a != null && b != null && a.CacheKey == b.CacheKey && a.Password == b.Password;
        }


        /// "" oder warum dieser Zugang nicht benutzt werden darf (SI-2, SI-5).
        static string Refusal(Account a)
        {
            return Config.Refusal(a);
        }

        void Test()
        {
            Account a = Collect();
            if (Refusal(a).Length > 0) { Status(Refusal(a), true); return; }
            bTest.Enabled = false;
            Status(Texte.EinstVerbinde, false);
            ThreadPool.QueueUserWorkItem(delegate
            {
                string msg; bool bad = false; AccountData data = null;
                try
                {
                    // wartet auf einen laufenden Abruf dieses Zugangs: nur eine Sitzung je Konto (RFB-7)
                    data = SessionLock.Run(a, () => UntisClient.FetchAccount(a.Server, a.School, a.User, a.Password, a.ClassName, DateTime.Today));
                    msg = Views.Describe(data);
                    bad = Views.IsError(data);
                }
                catch (Exception ex) { msg = ex.Message; bad = true; }
                try
                {
                    BeginInvoke((MethodInvoker)delegate
                    {
                        bTest.Enabled = true;
                        Status(msg, bad);
                        if (data != null) { TestedData = data; tested = a; }
                    });
                }
                catch { }
            });
        }

        void Save()
        {
            Account a = Collect();
            if (a.Server.Length == 0 || a.School.Length == 0 || a.User.Length == 0)
            {
                Status(Texte.EinstAngabenFehlen, true);
                return;
            }
            if (Refusal(a).Length > 0) { Status(Refusal(a), true); return; }
            if (!Same(a, tested)) TestedData = null;
            Result = a;
            DialogResult = DialogResult.OK;
            Close();
        }
    }
}
