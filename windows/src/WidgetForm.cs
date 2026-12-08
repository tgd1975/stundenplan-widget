using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Runtime.InteropServices;
using System.Windows.Forms;

namespace StundenplanWidget
{
    class Theme
    {
        public Color Bg, Fg, Muted, Border, Accent, Red, Orange, Purple, CurBg;
        public static Theme Dark()
        {
            var t = new Theme();
            t.Bg = Color.FromArgb(32, 36, 46); t.Fg = Color.FromArgb(234, 237, 243); t.Muted = Color.FromArgb(150, 159, 178);
            t.Border = Color.FromArgb(58, 64, 80); t.Accent = Color.FromArgb(92, 160, 255); t.Red = Color.FromArgb(255, 110, 110);
            t.Orange = Color.FromArgb(255, 178, 80); t.Purple = Color.FromArgb(190, 140, 255); t.CurBg = Color.FromArgb(44, 54, 74);
            return t;
        }
        public static Theme Light()
        {
            var t = new Theme();
            t.Bg = Color.FromArgb(252, 252, 254); t.Fg = Color.FromArgb(28, 33, 45); t.Muted = Color.FromArgb(105, 113, 130);
            t.Border = Color.FromArgb(222, 226, 234); t.Accent = Color.FromArgb(26, 115, 232); t.Red = Color.FromArgb(205, 45, 35);
            t.Orange = Color.FromArgb(214, 110, 0); t.Purple = Color.FromArgb(130, 70, 210); t.CurBg = Color.FromArgb(232, 241, 254);
            return t;
        }

        /// Design „Jahreszeiten & Feste“: Hintergrund und Akzent aus der Palette, Textfarben bleiben.
        public Theme Seasonal(ThemeState s, bool dark)
        {
            var t = (Theme)MemberwiseClone();
            t.Bg = s.Bg(dark);
            t.Accent = s.Accent(dark);
            t.Border = WidgetForm.Mix(t.Bg, t.Muted, 0.21f);
            t.CurBg = WidgetForm.Mix(t.Bg, t.Accent, dark ? 0.16f : 0.10f);
            return t;
        }
    }

    /// Ein Widget-Fenster: rahmenlos, selbst gezeichnet, verschiebbar, Breite am rechten Rand änderbar.
    public class WidgetForm : Form
    {
        readonly WidgetApp app;
        public readonly WidgetDef Def;
        public bool AllowClose;
        int kidIndex;
        Theme th = Theme.Dark();
        ThemeState seasonal = new ThemeState("standard");
        float scale = 1f;
        Font fTitle, fDate, fName, fSubject, fSubjectStrike, fSmall, fPeriod, fPill, fSymbol, fArrow, fTab, fTabSel;
        bool dragging, moved, resizing;
        // Feste Höhe: Höhen der Einträge der letzten Zeichnung, wie viele ganze Einträge bleiben (-1 = alle), wie viele wegfielen
        readonly List<int> entryHeights = new List<int>();
        int entryLimit = -1, entriesDropped;
        int pendingExtra;      // Höhe der Überschrift vor dem ersten Eintrag eines Bereichs: sie fällt mit ihm weg
        bool listMode, listEnd;   // Sammelwidget als Liste: „+ N weitere“ gibt es nur einmal, am Ende
        Point dragStart, formStart;
        int widthStart;
        readonly ContextMenuStrip menu;
        readonly List<Hit> hits = new List<Hit>();
        Rectangle headerRect;
        bool switchable;
        static readonly bool IsWindows = Environment.OSVersion.Platform == PlatformID.Win32NT;
        static readonly Dictionary<string, Image> decor = new Dictionary<string, Image>();

        class Hit
        {
            public Rectangle R;
            public MethodInvoker Action;
            public Hit(Rectangle r, MethodInvoker a) { R = r; Action = a; }
        }

        class Item
        {
            public Color Bar = Color.Empty;
            public string Left = "", Symbol = "", Title = "", Right = "", Detail = "";
            public Color LeftCol, SymCol, TitleCol, RightCol, DetailCol;
            public bool Faded;
        }

        public WidgetForm(WidgetApp app, WidgetDef def)
        {
            this.app = app;
            Def = def;
            Text = "Stundenplan – " + Config.KindTitle(def.Kind);
            FormBorderStyle = FormBorderStyle.None;
            ShowInTaskbar = false;
            StartPosition = FormStartPosition.Manual;
            SetStyle(ControlStyles.OptimizedDoubleBuffer | ControlStyles.AllPaintingInWmPaint | ControlStyles.UserPaint | ControlStyles.ResizeRedraw, true);
            using (var g = CreateGraphics()) scale = g.DpiX / 96f;

            fTitle = new Font("Segoe UI Semibold", 12.5f, FontStyle.Bold);
            fDate = new Font("Segoe UI", 9.5f);
            fName = new Font("Segoe UI Semibold", 9.5f, FontStyle.Bold);
            fSubject = new Font("Segoe UI Semibold", 10f, FontStyle.Bold);
            fSubjectStrike = new Font("Segoe UI Semibold", 10f, FontStyle.Bold | FontStyle.Strikeout);
            fSmall = new Font("Segoe UI", 8.5f);
            fPeriod = new Font("Segoe UI Semibold", 10f, FontStyle.Bold);
            fPill = new Font("Segoe UI Semibold", 7.5f, FontStyle.Bold);
            fSymbol = new Font("Segoe UI Symbol", 10f);
            fArrow = new Font("Segoe UI Symbol", 9f);
            fTab = new Font("Segoe UI", 8.5f);
            fTabSel = new Font("Segoe UI Semibold", 8.5f, FontStyle.Bold);

            menu = new ContextMenuStrip();
            menu.Items.Add("…");
            menu.Opening += delegate (object s, System.ComponentModel.CancelEventArgs e) { BuildMenu(); e.Cancel = false; };
            ContextMenuStrip = menu;
            ApplyConfig();
        }

        int S(float v) { return (int)Math.Round(v * scale); }

        // ------------------------------------------------------------ Fenster
        protected override CreateParams CreateParams
        {
            get
            {
                var cp = base.CreateParams;
                cp.ExStyle |= 0x00000080;   // WS_EX_TOOLWINDOW: nicht in Alt+Tab
                return cp;
            }
        }

        [DllImport("dwmapi.dll")]
        static extern int DwmSetWindowAttribute(IntPtr hwnd, int attr, ref int value, int size);

        protected override void OnHandleCreated(EventArgs e)
        {
            base.OnHandleCreated(e);
            if (!IsWindows) return;
            try { int round = 2; DwmSetWindowAttribute(Handle, 33, ref round, 4); } catch { }   // Win11: runde Ecken
        }

        [StructLayout(LayoutKind.Sequential)]
        struct WINDOWPOS { public IntPtr hwnd, hwndInsertAfter; public int x, y, cx, cy; public uint flags; }

        protected override void WndProc(ref Message m)
        {
            // Modus "Auf dem Desktop": Fenster bleibt hinter allen anderen Fenstern.
            if (IsWindows && m.Msg == 0x0046 && !Def.TopMost)   // WM_WINDOWPOSCHANGING
            {
                try
                {
                    var wp = (WINDOWPOS)Marshal.PtrToStructure(m.LParam, typeof(WINDOWPOS));
                    wp.hwndInsertAfter = new IntPtr(1);   // HWND_BOTTOM
                    wp.flags &= ~0x0004u;                 // SWP_NOZORDER entfernen
                    Marshal.StructureToPtr(wp, m.LParam, false);
                }
                catch { }
            }
            base.WndProc(ref m);
        }

        protected override void OnFormClosing(FormClosingEventArgs e)
        {
            // Alt+F4 auf einem Widget: nicht schließen (entfernen geht über das Menü)
            if (!AllowClose && e.CloseReason == CloseReason.UserClosing) { e.Cancel = true; return; }
            base.OnFormClosing(e);
        }

        public void ApplyConfig()
        {
            Opacity = app.Cfg.OpacityPercent / 100.0;
            TopMost = Def.TopMost;
            UpdateTheme(DateTime.Now);
            UpdateSize();
            Point p;
            if (Def.X == int.MinValue || !OnSomeScreen(new Point(Def.X, Def.Y)))
            {
                Rectangle wa = Screen.PrimaryScreen.WorkingArea;
                p = new Point(wa.Right - Width - S(Arranger.Edge), wa.Top + S(Arranger.Edge));
            }
            else p = new Point(Def.X, Def.Y);
            Location = p;
            Invalidate();
        }

        static bool OnSomeScreen(Point p)
        {
            foreach (var s in Screen.AllScreens)
                if (s.WorkingArea.Contains(new Point(p.X + 40, p.Y + 10))) return true;
            return false;
        }

        /// Nach neuen Daten, Kindwechsel, Zeitablauf: Design und Höhe neu bestimmen, neu zeichnen.
        public void Reflow()
        {
            UpdateTheme(DateTime.Now);
            UpdateSize();
            Invalidate();
        }

        /// Nach einer Änderung des eigenen Inhalts (Kind, Reiter, Bereich): neu zeichnen, und weil das Widget dabei
        /// höher oder niedriger werden kann, gleich neu anordnen.
        void ReflowAndArrange()
        {
            Reflow();
            app.ArrangeAll();
        }

        void UpdateTheme(DateTime now)
        {
            string t = app.Cfg.Theme;
            bool dark = t == "dark" || (t != "light" && !Config.WindowsUsesLightTheme());
            seasonal = app.ThemeFor(ShownKids(), now);
            dark = dark || Feste.IsAlwaysDark(seasonal.Key);   // Goth: auch am hellen Gerät schwarz
            Theme b = dark ? Theme.Dark() : Theme.Light();
            if (seasonal.Key != "standard") b = b.Seasonal(seasonal, dark);
            th = b;
            if (BackColor != th.Bg) BackColor = th.Bg;
        }

        void UpdateSize()
        {
            int w = S(Def.Width);
            if (ClientSize.Width != w) ClientSize = new Size(w, Math.Max(ClientSize.Height, S(80)));
            int h;
            entryLimit = -1;
            using (var g = CreateGraphics())
            {
                h = Render(g, false);
                if (Def.Height > 0)
                {
                    // feste Höhe: nur ganze Einträge, die mit „+ N weitere“ hineinpassen
                    int target = S(Def.Height);
                    if (h > target)
                    {
                        int sum = 0;
                        foreach (int e in entryHeights) sum += e;
                        entryLimit = Fit.KeepCount(entryHeights.ToArray(), h - sum, MoreHeight(), target);
                        Render(g, false);
                    }
                    h = target;
                }
            }
            if (ClientSize.Height != h) ClientSize = new Size(w, h);
        }

        int MoreHeight() { return fSmall.Height + S(6); }

        /// Zählt einen Eintrag der Liste; false, wenn er bei fester Höhe nicht mehr hineinpasst.
        bool TakeEntry(int height)
        {
            entryHeights.Add(height + pendingExtra);
            pendingExtra = 0;
            if (entryLimit >= 0 && entryHeights.Count > entryLimit) { entriesDropped++; return false; }
            return true;
        }

        /// „+ N weitere“ nach den gezeigten Einträgen, wenn welche wegfielen.
        int MoreLine(Graphics g, bool draw, int y, int pad, int inner)
        {
            if (entriesDropped == 0 || (listMode && !listEnd)) return y;
            if (draw) DrawT(g, Fit.MoreText(entriesDropped), fSmall, th.Muted, new Rectangle(pad + S(2), y + S(2), inner - S(2), fSmall.Height), TextFormatFlags.Left);
            return y + MoreHeight();
        }

        /// Für die Anordnung: an diese Stelle setzen und merken.
        public void MoveTo(Point p)
        {
            Def.X = p.X; Def.Y = p.Y;
            if (Location != p) Location = p;
        }

        /// Gerade mit der Maus gezogen oder in der Breite geändert – dann nicht anordnen.
        public bool Busy { get { return dragging || resizing; } }

        public void BringToView()
        {
            if (!OnSomeScreen(Location)) { Def.X = int.MinValue; ApplyConfig(); }
            Show();
            if (Def.TopMost) Activate();
            else { TopMost = true; TopMost = false; }   // kurz nach vorn holen, damit man es findet
        }

        // ------------------------------------------------------------ Kinder
        /// Die Kinder, deren Daten das Widget gerade zeigt (für Übersicht und Mitteilungen alle ausgewählten).
        List<Kid> ShownKids()
        {
            var kids = app.KidsFor(Def);
            if (Together || kids.Count <= 1) return kids;
            var one = new List<Kid>();
            one.Add(kids[Mod(kidIndex, kids.Count)]);
            return one;
        }

        static int Mod(int a, int n) { return ((a % n) + n) % n; }

        /// Übersicht und Mitteilungen: alle gewählten Kinder bzw. Zugänge in einer Liste, ohne Wechsel.
        bool Together { get { return Def.Kind == "overview" || Def.Kind == "messages"; } }

        void SwitchKid(int delta)
        {
            kidIndex += delta;
            ReflowAndArrange();
        }

        public Account CurrentAccount()
        {
            var shown = ShownKids();
            if (shown.Count > 0) return shown[0].Acc;
            if (Def.ChildKey.Length > 0)
            {
                var a = app.Cfg.FindAccount(Def.ChildKey.Split(':')[0]);
                if (a != null) return a;
            }
            foreach (var a in app.Cfg.Accounts) if (a.IsComplete) return a;
            return null;
        }

        /// Zugänge, deren Fehler und Stand dieses Widget betreffen.
        List<Account> RelevantAccounts()
        {
            var list = new List<Account>();
            if (Def.ChildKey.Length > 0)
            {
                var a = app.Cfg.FindAccount(Def.ChildKey.Split(':')[0]);
                if (a != null) { list.Add(a); return list; }
            }
            foreach (var a in app.Cfg.Accounts) if (a.IsComplete) list.Add(a);
            return list;
        }

        // ------------------------------------------------------------ Menü
        void BuildMenu()
        {
            menu.Items.Clear();
            var kidsMenu = new ToolStripMenuItem("Kind");
            var allItem = new ToolStripMenuItem(Together ? "Alle zusammen" : "Alle (wechseln)", null, delegate { SetChild(""); });
            allItem.Checked = Def.ChildKey.Length == 0;
            kidsMenu.DropDownItems.Add(allItem);
            kidsMenu.DropDownItems.Add(new ToolStripSeparator());
            var kids = app.AllKids();
            foreach (var k in kids)
            {
                string key = k.Key;
                string label = k.Name + (k.Data.Child.ClassName.Length > 0 ? " (" + k.Data.Child.ClassName + ")" : "");
                var it = new ToolStripMenuItem(label, null, delegate { SetChild(key); });
                it.Checked = Def.ChildKey == key;
                kidsMenu.DropDownItems.Add(it);
            }
            if (kids.Count == 0)
            {
                var none = new ToolStripMenuItem("noch keine Kinder geladen");
                none.Enabled = false;
                kidsMenu.DropDownItems.Add(none);
            }
            menu.Items.Add(kidsMenu);
            if (Def.Kind == "all")
            {
                // Bereiche des Sammelwidgets: Mehrfachwahl, mindestens einer; das Menü bleibt dafür offen
                var layoutMenu = new ToolStripMenuItem("Darstellung");
                foreach (string mode in new string[] { Views.PresentationList, Views.PresentationTabs })
                {
                    string m = mode;
                    var li = new ToolStripMenuItem(m == Views.PresentationTabs ? "Reiter" : "Liste");
                    li.Checked = Views.IsTabs(Def.Presentation) == (m == Views.PresentationTabs);
                    li.Click += delegate { SetPresentation(m); };
                    layoutMenu.DropDownItems.Add(li);
                }
                menu.Items.Add(layoutMenu);
                var tabMenu = new ToolStripMenuItem("Bereiche");
                foreach (string s in Views.Sections)
                {
                    string sec = s;
                    var it = new ToolStripMenuItem(Views.SectionTitle(sec));
                    it.Tag = sec;
                    it.Click += delegate { ToggleTab(sec); MarkTabs(tabMenu); };
                    tabMenu.DropDownItems.Add(it);
                }
                MarkTabs(tabMenu);
                tabMenu.DropDown.Closing += delegate (object sender, ToolStripDropDownClosingEventArgs ev)
                {
                    if (ev.CloseReason == ToolStripDropDownCloseReason.ItemClicked) ev.Cancel = true;
                };
                menu.Items.Add(tabMenu);
            }
            var top = new ToolStripMenuItem("Immer im Vordergrund");
            top.Checked = Def.TopMost;
            top.Click += delegate { Def.TopMost = !Def.TopMost; app.SaveConfig(); ApplyConfig(); };
            menu.Items.Add(top);
            menu.Items.Add("Widget entfernen", null, delegate { app.RemoveWidget(this); });
            menu.Items.Add(new ToolStripSeparator());
            app.AddGlobalItems(menu.Items, this);
        }

        void SetChild(string key)
        {
            Def.ChildKey = key;
            kidIndex = 0;
            app.SaveConfig();
            ReflowAndArrange();
        }

        void MarkTabs(ToolStripMenuItem tabMenu)
        {
            var shown = Views.ShownTabs(Def.Tabs);
            foreach (ToolStripItem x in tabMenu.DropDownItems)
            {
                var it = x as ToolStripMenuItem;
                if (it != null) it.Checked = shown.Contains(it.Tag as string ?? "");
            }
        }

        void ToggleTab(string s)
        {
            Def.Tabs = Views.ToggleTab(Def.Tabs, s);
            app.SaveConfig();
            ReflowAndArrange();
        }

        void SetPresentation(string mode)
        {
            Def.Presentation = mode == Views.PresentationTabs ? Views.PresentationTabs : Views.PresentationList;
            app.SaveConfig();
            ReflowAndArrange();
        }

        void SetSection(string s)
        {
            if (Def.Section == s) return;
            Def.Section = s;
            app.SaveConfig();
            ReflowAndArrange();
        }

        // ------------------------------------------------------------ Maus
        Hit HitAt(Point p)
        {
            for (int i = hits.Count - 1; i >= 0; i--) if (hits[i].R.Contains(p)) return hits[i];
            return null;
        }

        bool AtRightEdge(Point p) { return p.X >= ClientSize.Width - S(6); }

        protected override void OnMouseDown(MouseEventArgs e)
        {
            base.OnMouseDown(e);
            if (e.Button != MouseButtons.Left) return;
            var h = HitAt(e.Location);
            if (h != null) { h.Action(); return; }
            dragStart = Cursor.Position;
            moved = false;
            Capture = true;
            if (AtRightEdge(e.Location)) { resizing = true; widthStart = ClientSize.Width; }
            else { dragging = true; formStart = Location; }
        }

        protected override void OnMouseMove(MouseEventArgs e)
        {
            base.OnMouseMove(e);
            Point c = Cursor.Position;
            int dx = c.X - dragStart.X, dy = c.Y - dragStart.Y;
            if (resizing)
            {
                int w = Math.Max(S(Config.MinWidth), Math.Min(S(Config.MaxWidth), widthStart + dx));
                int unscaled = (int)Math.Round(w / scale);
                if (unscaled != Def.Width) { Def.Width = unscaled; moved = true; UpdateSize(); Invalidate(); }
                return;
            }
            if (dragging)
            {
                if (!moved && Math.Abs(dx) + Math.Abs(dy) < 3) return;
                if (!moved) app.LeaveLayout();   // von Hand gezogen: Anordnung „frei“, die anderen bleiben stehen
                moved = true;
                Location = new Point(formStart.X + dx, formStart.Y + dy);
                return;
            }
            Cursor want = HitAt(e.Location) != null ? Cursors.Hand : AtRightEdge(e.Location) ? Cursors.SizeWE : Cursors.Default;
            if (Cursor != want) Cursor = want;
        }

        protected override void OnMouseUp(MouseEventArgs e)
        {
            base.OnMouseUp(e);
            if (!dragging && !resizing) return;
            bool wasResize = resizing;
            dragging = resizing = false;
            Capture = false;
            if (!moved) return;
            if (!wasResize) { Def.X = Location.X; Def.Y = Location.Y; }
            app.SaveConfig();
            if (wasResize) app.ArrangeAll();   // breiter oder schmaler: der Rest der Anordnung rückt nach
        }

        protected override void OnMouseDoubleClick(MouseEventArgs e)
        {
            base.OnMouseDoubleClick(e);
            if (e.Button == MouseButtons.Left && HitAt(e.Location) == null && !AtRightEdge(e.Location))
                app.OpenWeb(CurrentAccount());
        }

        protected override void OnMouseWheel(MouseEventArgs e)
        {
            base.OnMouseWheel(e);
            if (switchable && headerRect.Contains(e.Location) && e.Delta != 0) SwitchKid(e.Delta > 0 ? -1 : 1);
        }

        // ------------------------------------------------------------ Zeichnen
        protected override void OnPaint(PaintEventArgs e)
        {
            e.Graphics.Clear(th.Bg);
            Render(e.Graphics, true);
            using (var p = new Pen(th.Border)) e.Graphics.DrawRectangle(p, 0, 0, ClientSize.Width - 1, ClientSize.Height - 1);
        }

        static Color Fade(Color c, Color bg, float amount)
        {
            return Color.FromArgb((int)(c.R + (bg.R - c.R) * amount), (int)(c.G + (bg.G - c.G) * amount), (int)(c.B + (bg.B - c.B) * amount));
        }

        public static Color Mix(Color a, Color b, float t) { return Fade(a, b, t); }

        static GraphicsPath RoundRect(Rectangle r, int radius)
        {
            var p = new GraphicsPath();
            int d = Math.Max(1, radius * 2);
            p.AddArc(r.X, r.Y, d, d, 180, 90);
            p.AddArc(r.Right - d, r.Y, d, d, 270, 90);
            p.AddArc(r.Right - d, r.Bottom - d, d, d, 0, 90);
            p.AddArc(r.X, r.Bottom - d, d, d, 90, 90);
            p.CloseFigure();
            return p;
        }

        public static void FillRound(Graphics g, Color c, Rectangle r, int radius)
        {
            g.SmoothingMode = SmoothingMode.AntiAlias;
            using (var b = new SolidBrush(c))
            using (var p = RoundRect(r, radius)) g.FillPath(b, p);
        }

        const TextFormatFlags Line = TextFormatFlags.NoPrefix | TextFormatFlags.SingleLine | TextFormatFlags.VerticalCenter | TextFormatFlags.EndEllipsis | TextFormatFlags.NoPadding;

        static void DrawT(Graphics g, string s, Font f, Color c, Rectangle r, TextFormatFlags extra)
        {
            if (string.IsNullOrEmpty(s) || r.Width <= 0) return;
            TextRenderer.DrawText(g, s, f, r, c, Line | extra);
        }

        static int TextW(Graphics g, string s, Font f)
        {
            if (string.IsNullOrEmpty(s)) return 0;
            return TextRenderer.MeasureText(g, s, f, new Size(int.MaxValue, int.MaxValue), TextFormatFlags.NoPrefix | TextFormatFlags.SingleLine | TextFormatFlags.NoPadding).Width;
        }

        static int Wrapped(Graphics g, bool draw, string s, Font f, Color c, int x, int y, int w, int maxLines)
        {
            if (string.IsNullOrEmpty(s) || w <= 0) return 0;
            var flags = TextFormatFlags.NoPrefix | TextFormatFlags.WordBreak | TextFormatFlags.NoPadding | TextFormatFlags.EndEllipsis;
            int h = TextRenderer.MeasureText(g, s, f, new Size(w, int.MaxValue), flags).Height;
            h = Math.Min(h, f.Height * maxLines);
            if (draw) TextRenderer.DrawText(g, s, f, new Rectangle(x, y, w, h), c, flags);
            return h;
        }

        static Image Decor(string name)
        {
            if (string.IsNullOrEmpty(name)) return null;
            lock (decor)
            {
                Image img;
                if (decor.TryGetValue(name, out img)) return img;
                img = null;
                try
                {
                    using (var s = typeof(WidgetForm).Assembly.GetManifestResourceStream("decor." + name + ".png"))
                        if (s != null) using (var b = new Bitmap(s)) img = new Bitmap(b);
                }
                catch { img = null; }
                decor[name] = img;
                return img;
            }
        }

        int Note(Graphics g, bool draw, string text, Color c, int y, int pad, int inner)
        {
            return y + Wrapped(g, draw, text, fDate, c, pad, y, inner, 4) + S(4);
        }

        int Render(Graphics g, bool draw)
        {
            hits.Clear();
            entryHeights.Clear();
            entriesDropped = 0;
            pendingExtra = 0;
            listEnd = false;
            int W = ClientSize.Width, pad = S(12), y = S(10);
            int inner = W - 2 * pad;
            DateTime now = DateTime.Now, today = now.Date;
            var cfg = app.Cfg;
            bool overview = Def.Kind == "overview", messages = Def.Kind == "messages";
            bool combined = Def.Kind == "all";
            listMode = combined && !Views.IsTabs(Def.Presentation);
            string section = combined && !listMode ? Views.ActiveTab(Def.Section, Def.Tabs) : Def.Kind;
            var kids = cfg.IsComplete ? app.KidsFor(Def) : new List<Kid>();
            int total = app.AllKids().Count;
            Kid kid = null;
            if (!Together && kids.Count > 0) { kidIndex = Mod(kidIndex, kids.Count); kid = kids[kidIndex]; }
            switchable = !Together && kids.Count > 1;

            // ---- Kopf
            DayView view = null;
            string title, right;
            if (overview) { title = "Übersicht"; right = Views.DateShort(today); }
            else if (listMode)
            {
                // Mit Kinderzeile (◀ 1/2 ▶) steht im Kopf „Heute“, der Name nur dort; sonst der Vorname
                title = kid == null ? "Sammel" : Views.ListTitle(total > 1 || switchable, kid.FirstName);
                right = Views.DateShort(today);
            }
            else if (section == "timetable")
            {
                view = kid != null ? Timetable.PickDay(kid.Data.Lessons, now) : null;
                title = view != null && view.HasDay ? view.Title : "Stundenplan";
                right = view != null && view.HasDay ? view.DateText : "";
            }
            else { title = Views.SectionTitle(section); right = Views.DateShort(today); }
            if (!cfg.IsComplete) right = "";

            Image orn = Decor(seasonal.Ornament);
            int ornSize = orn != null ? S(40) : 0;
            int ornTop = S(5), ornBottom = orn != null ? ornTop + ornSize + S(2) : 0;
            int ornEdge = orn != null ? W - pad - ornSize - S(4) : W - pad;
            if (draw && orn != null)
            {
                g.InterpolationMode = InterpolationMode.HighQualityBicubic;
                g.DrawImage(orn, new Rectangle(W - pad - ornSize + S(4), ornTop, ornSize, ornSize));
            }

            int titleH = fTitle.Height;
            if (draw)
            {
                int dw = TextW(g, right, fDate);
                DrawT(g, title, fTitle, Feste.IsVivid(seasonal.Key) ? th.Accent : th.Fg, new Rectangle(pad, y, ornEdge - pad - dw - S(8), titleH), TextFormatFlags.Left);
                DrawT(g, right, fDate, th.Muted, new Rectangle(ornEdge - dw, y + S(1), dw, titleH), TextFormatFlags.Right);
            }
            y += titleH + S(1);

            // Kind (bei „alle“ mit mehreren Kindern: ◀ 1/2 ▶ zum Wechseln, auch per Mausrad)
            int rowH = fName.Height + S(3);
            if (kid != null && (total > 1 || switchable))
            {
                int edge = y < ornBottom ? ornEdge : W - pad;
                int nameRight = edge;
                if (switchable)
                {
                    string pos = (kidIndex + 1) + "/" + kids.Count;
                    int pw = TextW(g, pos, fSmall), aw = S(20);
                    var rNext = new Rectangle(edge - aw, y, aw, rowH);
                    var rPos = new Rectangle(rNext.X - pw - S(2), y, pw, rowH);
                    var rPrev = new Rectangle(rPos.X - S(2) - aw, y, aw, rowH);
                    hits.Add(new Hit(rPrev, delegate { SwitchKid(-1); }));
                    hits.Add(new Hit(rNext, delegate { SwitchKid(1); }));
                    if (draw)
                    {
                        DrawT(g, "◀", fArrow, th.Accent, rPrev, TextFormatFlags.HorizontalCenter);
                        DrawT(g, pos, fSmall, th.Muted, rPos, TextFormatFlags.HorizontalCenter);
                        DrawT(g, "▶", fArrow, th.Accent, rNext, TextFormatFlags.HorizontalCenter);
                    }
                    nameRight = rPrev.X - S(6);
                }
                var rName = new Rectangle(pad, y, nameRight - pad, rowH);
                if (switchable)
                {
                    int nw = Math.Min(rName.Width, TextW(g, kid.Name, fName) + S(4));
                    hits.Add(new Hit(new Rectangle(pad, y, nw, rowH), delegate { SwitchKid(1); }));
                }
                if (draw) DrawT(g, kid.Name, fName, th.Accent, rName, TextFormatFlags.Left);
                y += rowH;
            }
            else if ((overview || (messages && Def.ChildKey.Length > 0)) && total > 1 && kids.Count > 0 && kids.Count <= 3)
            {
                // Übersicht: Vornamen der gezeigten Kinder; Mitteilungen: das gewählte Kind (bei „alle“ keine Zeile)
                var names = new List<string>();
                foreach (var k in kids) names.Add(k.FirstName);
                int edge = y < ornBottom ? ornEdge : W - pad;
                if (draw) DrawT(g, string.Join(", ", names.ToArray()), fDate, th.Muted, new Rectangle(pad, y, edge - pad, rowH), TextFormatFlags.Left);
                y += rowH;
            }
            y = Math.Max(y, ornBottom);
            headerRect = new Rectangle(0, 0, W, y + S(4));
            y += S(4);
            if (draw) using (var p = new Pen(seasonal.Key != "standard" ? Fade(th.Accent, th.Bg, 0.35f) : th.Border)) g.DrawLine(p, pad, y, W - pad, y);
            y += S(6);

            // ---- Reiter (Sammelwidget)
            if (combined && !listMode) y = Tabs(g, draw, y, W, pad);

            // ---- Inhalt
            if (!cfg.IsComplete)
                y = Note(g, draw, "Rechtsklick → „Zugänge & Einstellungen …“, um einen WebUntis-Zugang einzutragen.", th.Muted, y, pad, inner);
            else if (overview)
                y = RenderOverview(g, draw, kids, now, y, W, pad);
            else if (messages)
                y = RenderMessages(g, draw, kids, today, y, W, pad);
            else if (kid == null)
            {
                bool anyData = false;
                foreach (var a in cfg.Accounts) if (app.State(a).HasData) anyData = true;
                string msg = Def.ChildKey.Length > 0 && anyData ? "Das gewählte Kind wurde nicht gefunden. Rechtsklick → „Kind“."
                           : app.Loading ? "Lade Daten …" : "Noch keine Daten.";
                y = Note(g, draw, msg, th.Muted, y, pad, inner);
            }
            else if (listMode)
            {
                y = RenderList(g, draw, kid, now, today, y, W, pad);
            }
            else
            {
                switch (section)
                {
                    case "timetable": y = RenderTimetable(g, draw, kid, view, now, y, W, pad); break;
                    case "homework": y = RenderItems(g, draw, HomeworkItems(kid, today, 12), "Keine offenen Hausübungen.", y, W, pad); break;
                    case "exams": y = RenderItems(g, draw, ExamItems(kid, today, 12), "Keine Tests in den nächsten Wochen.", y, W, pad); break;
                    case "classreg":
                        if (kid.Data.Error(section) == Views.ClassregNotOffered)   // kein Fehler, „keine Einträge“ wüssten wir nicht
                            y = Note(g, draw, Views.ClassregNotOffered, th.Muted, y, pad, inner);
                        else
                            y = RenderItems(g, draw, Items(Views.ClassregRows(kid.Data.Classreg, today, 12)), "Keine Klassenbucheinträge in den letzten 30 Tagen.", y, W, pad);
                        break;
                    case "absences": y = RenderItems(g, draw, Items(Views.AbsenceRows(kid.Data.Classreg, today, 12)), "Keine Abwesenheiten in den letzten 30 Tagen.", y, W, pad); break;
                    case "messages": y = RenderItems(g, draw, Items(Views.MessageRows(app.State(kid.Acc).Messages, today, 12)), "Keine Mitteilungen in den letzten 30 Tagen.", y, W, pad); break;
                }
                // Mitteilungen gehören zum Zugang des Kindes, die anderen Bereiche zum Kind
                string err = section == "messages" ? app.State(kid.Acc).MessagesError : kid.Data.Error(section);
                if (err.Length > 0 && err != Views.ClassregNotOffered)
                    y += Wrapped(g, draw, "⚠ " + Views.SectionTitle(section) + ": " + err, fSmall, th.Red, pad, y, inner, 3) + S(2);
            }

            // ---- Fuß: Kontofehler und Stand
            y += S(2);
            var rel = RelevantAccounts();
            int shownErrors = 0;
            DateTime oldest = DateTime.MaxValue;
            foreach (var a in rel)
            {
                var st = app.State(a);
                if (st.HasData && st.FetchedAt < oldest) oldest = st.FetchedAt;
                if (st.Error.Length == 0 || shownErrors >= 2) continue;
                string e = "⚠ " + (cfg.Accounts.Count > 1 ? a.User + ": " : "") + st.Error;
                y += Wrapped(g, draw, e, fSmall, th.Red, pad, y, inner, 3) + S(2);
                shownErrors++;
            }
            string status = app.Loading ? "Aktualisiere …" : oldest == DateTime.MaxValue ? ""
                          : "Stand " + oldest.ToString(oldest.Date == today ? "HH:mm" : "dd.MM. HH:mm");
            if (status.Length > 0)
            {
                if (draw) DrawT(g, status, fSmall, Fade(th.Muted, th.Bg, 0.25f), new Rectangle(pad, y, inner, fSmall.Height), TextFormatFlags.Right);
                y += fSmall.Height;
            }
            return y + S(8);
        }

        /// Nur die gewählten Reiter; Abstand je Reiter bis 12 px, bei vielen Reitern in schmalen Widgets weniger.
        int Tabs(Graphics g, bool draw, int y, int W, int pad)
        {
            var shown = Views.ShownTabs(Def.Tabs);
            string active = Views.ActiveTab(Def.Section, Def.Tabs);
            int h = fTabSel.Height + S(8), n = shown.Count;
            int inner = W - 2 * pad;
            var widths = new int[n];
            int textSum = 0;
            for (int i = 0; i < n; i++) { widths[i] = TextW(g, Views.TabLabel(shown[i]), fTabSel); textSum += widths[i]; }
            int gap = Math.Max(S(2), Math.Min(S(12), (inner - textSum) / n));
            int extra = Math.Max(0, (inner - textSum - gap * n) / n);
            int x = pad;
            for (int i = 0; i < n; i++)
            {
                int w = i == n - 1 ? Math.Max(S(20), pad + inner - x) : widths[i] + gap + extra;
                var r = new Rectangle(x, y, w, h);
                string sec = shown[i];
                bool sel = active == sec;
                hits.Add(new Hit(r, delegate { SetSection(sec); }));
                if (draw)
                {
                    if (sel) FillRound(g, th.CurBg, r, S(6));
                    DrawT(g, Views.TabLabel(sec), sel ? fTabSel : fTab, sel ? th.Accent : th.Muted, r, TextFormatFlags.HorizontalCenter);
                }
                x += w;
            }
            return y + h + S(6);
        }

        // ------------------------------------------------------------ Stundenplan
        int RenderTimetable(Graphics g, bool draw, Kid kid, DayView view, DateTime now, int y, int W, int pad)
        {
            int inner = W - 2 * pad;
            if (view != null && view.HasDay)
            {
                bool grid = false;
                foreach (var l in view.Lessons) if (l.PeriodFrom.Length > 0) grid = true;
                foreach (var l in view.Lessons)
                    if (TakeEntry(RowHeight())) y = Row(g, draw, l, view, now, y, W, pad, grid);
                return MoreLine(g, draw, y, pad, inner);
            }
            if (kid.Data.Lessons.Count > 0 || kid.Data.Error("timetable").Length == 0)
                return Note(g, draw, "Keine Stunden in den nächsten zwei Wochen.", th.Muted, y, pad, inner);
            return y;
        }

        int RowHeight() { return fSubject.Height + fSmall.Height + S(8); }

        int Row(Graphics g, bool draw, Lesson l, DayView view, DateTime now, int y, int W, int pad, bool grid)
        {
            var cfg = app.Cfg;
            int l1 = fSubject.Height, l2 = fSmall.Height;
            int h = RowHeight();
            if (!draw) return y + h;

            int nowMin = now.Hour * 60 + now.Minute;
            bool isNow = view.IsToday && nowMin >= Timetable.Minutes(l.Start) && nowMin < Timetable.Minutes(l.End);
            bool past = view.IsToday && nowMin >= Timetable.Minutes(l.End);
            bool changed = l.Changed;

            if (isNow) FillRound(g, th.CurBg, new Rectangle(pad - S(6), y, W - 2 * pad + S(12), h), S(6));
            Color bar = l.Cancelled ? th.Red : l.Exam ? th.Purple : changed ? th.Orange : isNow ? th.Accent : Color.Empty;
            if (bar != Color.Empty) FillRound(g, bar, new Rectangle(pad - S(5), y + S(5), S(3), h - S(10)), S(1));

            float fade = past ? 0.45f : l.Cancelled ? 0.35f : 0f;
            Color fg = Fade(th.Fg, th.Bg, fade), muted = Fade(th.Muted, th.Bg, fade);

            int x = pad + S(2), ty = y + S(4);
            int colP = grid ? S(30) : 0, colT = S(44);
            if (grid)
            {
                string p = l.PeriodFrom == l.PeriodTo || l.PeriodTo.Length == 0 ? l.PeriodFrom : l.PeriodFrom + "–" + l.PeriodTo;
                DrawT(g, p, fPeriod, muted, new Rectangle(x, ty, colP, l1), TextFormatFlags.Left);
            }
            DrawT(g, Timetable.Hhmm(l.Start), fSmall, isNow ? th.Accent : muted, new Rectangle(x + colP, ty, colT, l1), TextFormatFlags.Left);
            DrawT(g, Timetable.Hhmm(l.End), fSmall, isNow ? th.Accent : muted, new Rectangle(x + colP, ty + l1, colT, l2), TextFormatFlags.Left);

            int xs = x + colP + colT, right = W - pad;
            string room = l.Room.Length > 0 ? l.Room : l.RoomLong;
            int roomW = Math.Min(TextW(g, room, fDate), S(90));
            DrawT(g, room, fDate, l.RoomChanged && !l.Cancelled ? th.Orange : muted, new Rectangle(right - roomW, ty, roomW, l1), TextFormatFlags.Right);

            string subject = cfg.ShortNames ? (l.Subject.Length > 0 ? l.Subject : l.SubjectLong)
                                            : (l.SubjectLong.Length > 0 ? l.SubjectLong : l.Subject);
            DrawT(g, subject, l.Cancelled ? fSubjectStrike : fSubject, fg, new Rectangle(xs, ty, right - roomW - S(8) - xs, l1), TextFormatFlags.Left);

            string pill = l.Cancelled ? "Entfall" : l.Exam ? "Prüfung" : l.TeacherChanged ? "Vertretung"
                        : l.RoomChanged ? "Raum" : l.Irregular ? "Änderung" : null;
            int pillW = 0;
            if (pill != null)
            {
                Color pc = l.Cancelled ? th.Red : l.Exam ? th.Purple : th.Orange;
                pillW = TextW(g, pill, fPill) + S(10);
                var pr = new Rectangle(right - pillW, ty + l1 + (l2 - fPill.Height) / 2 - S(1), pillW, fPill.Height + S(2));
                FillRound(g, Fade(pc, th.Bg, 0.8f), pr, S(4));
                DrawT(g, pill, fPill, pc, pr, TextFormatFlags.HorizontalCenter);
            }

            var parts = new List<string>();
            if (cfg.ShowTeacher)
            {
                string t = cfg.ShortNames ? (l.Teacher.Length > 0 ? l.Teacher : l.TeacherLong) : (l.TeacherLong.Length > 0 ? l.TeacherLong : l.Teacher);
                if (l.TeacherChanged && l.TeacherOrg.Length > 0) t = (t.Length > 0 ? t + " " : "") + "statt " + l.TeacherOrg;
                if (t.Length > 0) parts.Add(t);
            }
            if (l.RoomChanged && l.RoomOrg.Length > 0 && l.RoomOrg != l.Room) parts.Add("Raum statt " + l.RoomOrg);
            if (l.Info.Length > 0) parts.Add(l.Info);
            DrawT(g, string.Join(" · ", parts.ToArray()), fSmall, changed && !l.Cancelled && !past ? Fade(th.Orange, th.Bg, fade) : muted,
                 new Rectangle(xs, ty + l1, right - pillW - S(6) - xs, l2), TextFormatFlags.Left);
            return y + h;
        }

        // ------------------------------------------------------------ Listen
        Item NewItem()
        {
            var it = new Item();
            it.LeftCol = th.Muted; it.SymCol = th.Muted; it.TitleCol = th.Fg; it.RightCol = th.Muted; it.DetailCol = th.Muted;
            return it;
        }

        Color AccentColor(string accent)
        {
            switch (accent)
            {
                case "red": return th.Red;
                case "orange": return th.Orange;
                case "purple": return th.Purple;
                case "accent": return th.Accent;
            }
            return Color.Empty;
        }

        /// Zeilen aus Views (ohne Farben) in Zeilen mit den Farben des aktuellen Designs.
        List<Item> Items(List<ListRow> rows)
        {
            var list = new List<Item>();
            foreach (var r in rows)
            {
                var it = NewItem();
                Color c = AccentColor(r.Accent);
                if (c != Color.Empty)
                {
                    it.Bar = c;
                    if (r.LeftMarked) it.LeftCol = c;
                    if (r.SymbolMarked) it.SymCol = c;
                    if (r.RightMarked) it.RightCol = c;
                }
                it.Left = r.Left; it.Symbol = r.Symbol; it.Title = r.Title; it.Right = r.Right; it.Detail = r.Detail;
                list.Add(it);
            }
            return list;
        }

        List<Item> HomeworkItems(Kid kid, DateTime today, int limit)
        {
            var list = new List<Item>();
            int soonLimit = UntisClient.ToUntisDate(today.AddDays(1));
            foreach (var h in Views.HomeworkView(kid.Data.Homework, today))
            {
                if (list.Count >= limit) break;
                bool soon = !h.Completed && h.DueDate <= soonLimit;
                var it = NewItem();
                if (soon) { it.Bar = th.Orange; it.LeftCol = th.Orange; }
                it.Left = Views.DayLabel(h.DueDate, today);
                it.Title = (h.Completed ? "✓ " : "") + (h.Subject.Length > 0 ? h.Subject : "Hausübung");
                it.Detail = h.Text + (h.Remark.Length > 0 ? " (" + h.Remark + ")" : "");
                it.Faded = h.Completed;
                list.Add(it);
            }
            return list;
        }

        List<Item> ExamItems(Kid kid, DateTime today, int limit)
        {
            var list = new List<Item>();
            int soonLimit = UntisClient.ToUntisDate(today.AddDays(3));
            foreach (var e in Views.ExamsView(kid.Data.Exams, today))
            {
                if (list.Count >= limit) break;
                bool soon = e.Date <= soonLimit;
                var it = NewItem();
                if (soon) { it.Bar = th.Purple; it.LeftCol = th.Purple; }
                it.Left = Views.DayLabel(e.Date, today);
                it.Title = e.Subject.Length > 0 ? e.Subject : e.Name.Length > 0 ? e.Name : "Test";
                it.Right = e.Start != 0 ? Timetable.Hhmm(e.Start) : "";
                it.Detail = Views.JoinParts(e.Kind, e.Text.Length > 0 ? e.Text : e.Name, e.Rooms);
                list.Add(it);
            }
            return list;
        }

        static readonly Dictionary<string, string> Icons = new Dictionary<string, string>
        {
            { "news", "★" }, { "message", "✉" }, { "cancel", "✗" }, { "change", "⇄" },
            { "exam", "✎" }, { "homework", "☐" }, { "absence", "⚑" }, { "entry", "☰" },
        };

        int RenderOverview(Graphics g, bool draw, List<Kid> kids, DateTime now, int y, int W, int pad)
        {
            var data = new List<ChildData>();
            var names = new List<string>();
            foreach (var k in kids) { data.Add(k.Data); names.Add(k.Name); }
            // Mitteilungen: bei „alle“ aus allen Zugängen, sonst aus dem Zugang des Kindes (ohne Doppelte)
            var accounts = new List<Account>();
            if (Def.ChildKey.Length == 0) { foreach (var a in app.Cfg.Accounts) accounts.Add(a); }
            else foreach (var k in kids) if (!accounts.Contains(k.Acc)) accounts.Add(k.Acc);
            var msgs = new List<MessageItem>();
            var seen = new HashSet<string>();
            foreach (var a in accounts)
                foreach (var m in app.State(a).Messages)
                    if (seen.Add(m.Kind + ":" + m.Id)) msgs.Add(m);
            var items = Views.Overview(data, names, msgs, now, 12);
            var list = new List<Item>();
            foreach (var o in items)
            {
                Color col;
                switch (o.Kind)
                {
                    case "news": case "message": col = th.Accent; break;
                    case "cancel": case "absence": col = th.Red; break;
                    case "change": case "homework": col = th.Orange; break;
                    case "exam": col = th.Purple; break;
                    default: col = th.Muted; break;
                }
                var it = NewItem();
                it.Bar = col; it.SymCol = col;
                string sym;
                it.Symbol = Icons.TryGetValue(o.Kind, out sym) ? sym : "•";
                it.Title = o.Title;
                it.Right = o.Child;
                it.Detail = o.Detail;
                list.Add(it);
            }
            bool anyData = false;
            foreach (var a in accounts) if (app.State(a).HasData) anyData = true;
            string empty = kids.Count == 0 && app.Loading ? "Lade Daten …" : !anyData ? "Noch keine Daten."
                         : "Nichts Besonderes – keine Änderungen, Tests oder offenen Hausübungen.";
            return RenderItems(g, draw, list, empty, y, W, pad);
        }

        /// Widget „Mitteilungen“: gehört zum Zugang, nicht zum Kind – bei „alle“ die Mitteilungen aller
        /// Zugänge zusammen, sonst die des Zugangs des gewählten Kindes. Ein Ladefehler steht statt
        /// der Liste oder über ihr.
        int RenderMessages(Graphics g, bool draw, List<Kid> kids, DateTime today, int y, int W, int pad)
        {
            int inner = W - 2 * pad;
            var cfg = app.Cfg;
            if (Def.ChildKey.Length > 0 && kids.Count == 0)
            {
                bool known = false;
                foreach (var a in cfg.Accounts) if (app.State(a).HasData) known = true;
                string msg = known ? "Das gewählte Kind wurde nicht gefunden. Rechtsklick → „Kind“."
                           : app.Loading ? "Lade Daten …" : "Noch keine Daten.";
                return Note(g, draw, msg, th.Muted, y, pad, inner);
            }
            var accounts = new List<Account>();
            if (Def.ChildKey.Length == 0) { foreach (var a in cfg.Accounts) accounts.Add(a); }
            else foreach (var k in kids) if (!accounts.Contains(k.Acc)) accounts.Add(k.Acc);
            var msgs = new List<MessageItem>();
            var users = new List<string>();
            var data = new List<AccountData>();
            bool anyData = false;
            foreach (var a in accounts)
            {
                var st = app.State(a);
                if (st.HasData) anyData = true;
                msgs.AddRange(st.Messages);
                users.Add(a.User); data.Add(st);
            }
            string err = Views.MessagesError(users, data, cfg.Accounts.Count > 1);
            var items = Items(Views.MessageRows(msgs, today, 12));
            if (items.Count == 0)
            {
                if (err.Length > 0) return Note(g, draw, err, th.Red, y, pad, inner);
                string empty = !anyData ? (app.Loading ? "Lade Daten …" : "Noch keine Daten.") : "Keine Mitteilungen in den letzten 30 Tagen.";
                return Note(g, draw, empty, th.Muted, y, pad, inner);
            }
            if (err.Length > 0) y += Wrapped(g, draw, err, fSmall, th.Red, pad, y, inner, 3) + S(4);
            return RenderItems(g, draw, items, "", y, W, pad);
        }

        /// Sammelwidget als Liste: die gewählten Bereiche untereinander, je mit Überschrift. Der Stundenplan ganz, jeder andere
        /// Bereich höchstens Views.ListLimit Einträge, darunter „+ N weitere“ (Views.ListCut). Bei fester Höhe fällt die
        /// Überschrift mit ihrem ersten Eintrag weg; was fehlt, steht gezählt in „+ N weitere“ am Ende.
        int RenderList(Graphics g, bool draw, Kid kid, DateTime now, DateTime today, int y, int W, int pad)
        {
            int inner = W - 2 * pad;
            int headH = fName.Height + S(6);
            foreach (string sec in Views.ShownTabs(Def.Tabs))
            {
                DayView view = null;
                List<Item> items = new List<Item>();
                string empty = "";
                int n;
                bool notOffered = false;
                switch (sec)
                {
                    case "timetable":
                        view = Timetable.PickDay(kid.Data.Lessons, now);
                        n = view != null && view.HasDay ? view.Lessons.Count : 0;
                        break;
                    case "homework": items = HomeworkItems(kid, today, int.MaxValue); empty = "Keine offenen Hausübungen."; n = items.Count; break;
                    case "exams": items = ExamItems(kid, today, int.MaxValue); empty = "Keine Tests in den nächsten Wochen."; n = items.Count; break;
                    case "classreg":
                        notOffered = kid.Data.Error(sec) == Views.ClassregNotOffered;   // kein Fehler, „keine Einträge“ wüssten wir nicht
                        items = notOffered ? new List<Item>() : Items(Views.ClassregRows(kid.Data.Classreg, today, int.MaxValue));
                        empty = notOffered ? Views.ClassregNotOffered : "Keine Klassenbucheinträge in den letzten 30 Tagen."; n = items.Count; break;
                    case "absences": items = Items(Views.AbsenceRows(kid.Data.Classreg, today, int.MaxValue)); empty = "Keine Abwesenheiten in den letzten 30 Tagen."; n = items.Count; break;
                    default: items = Items(Views.MessageRows(app.State(kid.Acc).Messages, today, int.MaxValue)); empty = "Keine Mitteilungen in den letzten 30 Tagen."; n = items.Count; break;
                }
                int more;
                int shown = Views.ListCut(sec, n, out more);
                if (items.Count > shown) items.RemoveRange(shown, items.Count - shown);
                string heading = Views.ListHeading(sec, view != null && view.HasDay ? view.Title : "", view != null && view.HasDay ? view.DateText : "");
                bool fits = n == 0 || entryLimit < 0 || entryHeights.Count < entryLimit;   // die Überschrift bleibt nur mit ihrem ersten Eintrag
                int before = entriesDropped;
                if (fits)
                {
                    if (draw) DrawT(g, heading, fName, th.Accent, new Rectangle(pad, y + S(4), inner, fName.Height), TextFormatFlags.Left);
                    y += headH;
                    if (n > 0) pendingExtra = headH;
                }
                if (sec == "timetable")
                {
                    if (n > 0)
                    {
                        bool grid = false;
                        foreach (var l in view.Lessons) if (l.PeriodFrom.Length > 0) grid = true;
                        foreach (var l in view.Lessons)
                            if (TakeEntry(RowHeight())) y = Row(g, draw, l, view, now, y, W, pad, grid);
                    }
                    else if (kid.Data.Lessons.Count > 0 || kid.Data.Error("timetable").Length == 0)
                        y = Note(g, draw, "Keine Stunden in den nächsten zwei Wochen.", th.Muted, y, pad, inner);
                }
                else y = RenderItems(g, draw, items, empty, y, W, pad);
                pendingExtra = 0;
                if (more > 0)
                {
                    if (!fits || entriesDropped > before) entriesDropped += more;   // „+ N weitere“ steht dann in der Zeile am Ende
                    else
                    {
                        if (draw) DrawT(g, Views.ListMoreText(more), fSmall, th.Muted, new Rectangle(pad + S(2), y + S(2), inner - S(2), fSmall.Height), TextFormatFlags.Left);
                        y += MoreHeight();
                    }
                }
                // Mitteilungen gehören zum Zugang des Kindes, die anderen Bereiche zum Kind
                string err = sec == "messages" ? app.State(kid.Acc).MessagesError : kid.Data.Error(sec);
                if (fits && err.Length > 0 && err != Views.ClassregNotOffered)
                    y += Wrapped(g, draw, "⚠ " + Views.SectionTitle(sec) + ": " + err, fSmall, th.Red, pad, y, inner, 3) + S(2);
            }
            listEnd = true;
            return MoreLine(g, draw, y, pad, inner);
        }

        /// Zwei Zeilen je Eintrag: [Markierung] links | Symbol Titel …… rechts / Detail (bis 2 Zeilen).
        int RenderItems(Graphics g, bool draw, List<Item> items, string empty, int y, int W, int pad)
        {
            int inner = W - 2 * pad;
            if (items.Count == 0) return Note(g, draw, empty, th.Muted, y, pad, inner);
            int x = pad + S(2), right = W - pad;
            int colL = 0, colS = 0;
            foreach (var it in items)
            {
                colL = Math.Max(colL, TextW(g, it.Left, fSmall));
                if (it.Symbol.Length > 0) colS = S(20);
            }
            if (colL > 0) colL = Math.Min(colL + S(8), S(80));
            int xs = x + colL + colS;
            int l1 = fSubject.Height;
            foreach (var it in items)
            {
                int detailH = Wrapped(g, false, it.Detail, fSmall, th.Muted, xs, 0, right - xs, 2);
                int h = S(4) + l1 + detailH + S(5);
                if (!TakeEntry(h)) continue;
                if (draw)
                {
                    float fade = it.Faded ? 0.45f : 0f;
                    if (it.Bar != Color.Empty) FillRound(g, Fade(it.Bar, th.Bg, fade), new Rectangle(pad - S(5), y + S(5), S(3), h - S(10)), S(1));
                    int ty = y + S(4);
                    DrawT(g, it.Left, fSmall, Fade(it.LeftCol, th.Bg, fade), new Rectangle(x, ty, colL, l1), TextFormatFlags.Left);
                    DrawT(g, it.Symbol, fSymbol, Fade(it.SymCol, th.Bg, fade), new Rectangle(x + colL, ty, colS, l1), TextFormatFlags.Left);
                    int rw = Math.Min(TextW(g, it.Right, fSmall), S(110));
                    DrawT(g, it.Right, fSmall, Fade(it.RightCol, th.Bg, fade), new Rectangle(right - rw, ty, rw, l1), TextFormatFlags.Right);
                    DrawT(g, it.Title, fSubject, Fade(it.TitleCol, th.Bg, fade),
                          new Rectangle(xs, ty, right - rw - (rw > 0 ? S(6) : 0) - xs, l1), TextFormatFlags.Left);
                    Wrapped(g, true, it.Detail, fSmall, Fade(it.DetailCol, th.Bg, fade), xs, ty + l1, right - xs, 2);
                }
                y += h;
            }
            return MoreLine(g, draw, y, pad, inner);
        }

        protected override void Dispose(bool disposing)
        {
            if (disposing)
                foreach (var f in new Font[] { fTitle, fDate, fName, fSubject, fSubjectStrike, fSmall, fPeriod, fPill, fSymbol, fArrow, fTab, fTabSel })
                    if (f != null) f.Dispose();
            base.Dispose(disposing);
        }
    }
}
