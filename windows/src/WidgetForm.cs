using System;
using System.Collections.Generic;
using System.Drawing;
using System.Runtime.InteropServices;
using System.Windows.Forms;

namespace StundenplanWidget
{
    /// Ein Widget-Fenster: rahmenlos, verschiebbar, Breite am rechten Rand änderbar. Gezeichnet wird in Painter.cs.
    public class WidgetForm : Form
    {
        readonly WidgetApp app;
        public readonly WidgetDef Def;
        public bool AllowClose;
        Painter painter;   // zeichnet in Maßstab des Bildschirms und Größe des Widgets; wird neu gebaut, wenn sich eines davon ändert (UseScale)
        bool dragging, moved, resizing;
        Point dragStart, formStart;
        int widthStart;
        readonly ContextMenuStrip menu;
        static readonly bool IsWindows = Environment.OSVersion.Platform == PlatformID.Win32NT;

        public WidgetForm(WidgetApp app, WidgetDef def)
        {
            this.app = app;
            Def = def;
            Text = Texte.FenstertitelWidget(Config.KindTitle(def.Kind));
            FormBorderStyle = FormBorderStyle.None;
            ShowInTaskbar = false;
            StartPosition = FormStartPosition.Manual;
            SetStyle(ControlStyles.OptimizedDoubleBuffer | ControlStyles.AllPaintingInWmPaint | ControlStyles.UserPaint | ControlStyles.ResizeRedraw, true);
            painter = NewPainter(Groesse.Standard);   // vorläufig; ApplyConfig wählt den Maßstab des Bildschirms, auf dem das Fenster steht

            menu = new ContextMenuStrip();
            menu.Items.Add("…");
            menu.Opening += delegate (object s, System.ComponentModel.CancelEventArgs e) { BuildMenu(); e.Cancel = false; };
            ContextMenuStrip = menu;
            ApplyConfig();
        }

        int S(float v) { return painter.S(v); }

        // ------------------------------------------------------------ Maßstab und Größe (GU-8)
        Painter NewPainter(int percent)
        {
            var p = new Painter(app.Board, Def, percent / 100f, Def.Scale);
            p.UpdateTheme(DateTime.Now, Config.WindowsUsesLightTheme());
            return p;
        }

        /// Der Maßstab des Bildschirms, auf dem das Fenster steht, in Prozent (aus seiner DPI, Per-Monitor-DPI).
        public int ScalePercent { get { return painter.ScalePercent; } }

        /// Größe des Widgets in Prozent, mit der gerade gezeichnet wird.
        public int DrawnSize { get { return painter.Size; } }

        /// Ab jetzt mit diesem Maßstab und der Größe des Widgets (Def.Scale) zeichnen und messen; baut den Painter nur neu, wenn sich etwas ändert.
        void UseScale(int percent)
        {
            if (painter != null && painter.ScalePercent == percent && painter.Size == Def.Scale) return;
            var old = painter;
            painter = NewPainter(percent);
            if (old != null) { painter.KidIndex = old.KidIndex; old.Dispose(); }
            if (BackColor != painter.BackColor) BackColor = painter.BackColor;
        }

        /// Fenstergröße, die dieses Widget auf einem Bildschirm mit diesem Maßstab hätte (für die Anordnung auf einem anderen Bildschirm).
        public Size SizeAt(int percent)
        {
            if (painter.ScalePercent == percent && painter.Size == Def.Scale) return ClientSize;
            using (var p = new Painter(app.Board, Def, percent / 100f, Def.Scale))
            using (var bmp = new Bitmap(1, 1))
            using (var g = Graphics.FromImage(bmp))
            {
                p.KidIndex = painter.KidIndex;
                p.UpdateTheme(DateTime.Now, Config.WindowsUsesLightTheme());
                int w = p.Window(Def.Width);
                return new Size(w, p.Measure(g, w));
            }
        }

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
            // Auf welchem Bildschirm das Fenster steht, bestimmt den Maßstab: der gespeicherte Platz, sonst der gewählte Bildschirm (neue Widgets)
            // oder der Hauptbildschirm (der Bildschirm ist weg).
            bool saved = Def.X != int.MinValue;
            Point p = saved ? new Point(Def.X, Def.Y) : Point.Empty;
            UseScale(saved ? app.ScaleAt(new Box(p.X + 40, p.Y + 10, 0, 0)) : app.TargetMonitor().Scale);   // vorläufig, bis die Größe bekannt ist
            UpdateSize();
            if (saved && !app.OnAnyScreen(new Box(p.X, p.Y, Width, Height))) saved = false;   // der Bildschirm ist weg: Hauptbildschirm
            if (!saved)
            {
                Bildschirm home = Def.X == int.MinValue ? app.TargetMonitor() : app.MainMonitor();
                UseScale(home.Scale);
                UpdateSize();
                int edge = Groesse.Scaled(Arranger.Edge, home.Scale);
                p = new Point(home.WorkArea.Right - Width - edge, home.WorkArea.Y + edge);
            }
            Location = p;
            Invalidate();
        }

        /// Nach neuen Daten, Kindwechsel, Zeitablauf: Design und Höhe neu bestimmen, neu zeichnen.
        public void Reflow()
        {
            UseScale(app.ScaleAt(new Box(Left, Top, Width, Height)));   // auf einen anderen Bildschirm gezogen: dessen Maßstab
            UpdateTheme(DateTime.Now);
            UpdateSize();
            Invalidate();
        }

        /// Das Fenster kam auf einen Bildschirm mit anderer DPI (Per-Monitor-DPI v2): mit dessen Maßstab neu zeichnen und messen. Nach der
        /// Anpassung durch Windows, damit die genaue Größe (einmal gerundet) bleibt und die Anordnung nachrückt.
        protected override void OnDpiChanged(DpiChangedEventArgs e)
        {
            base.OnDpiChanged(e);
            try { BeginInvoke((MethodInvoker)delegate { Reflow(); app.ArrangeAll(); }); } catch (InvalidOperationException) { }
        }

        /// Nach einer Änderung des eigenen Inhalts (Kind, Bereiche): neu zeichnen, und weil das Widget dabei
        /// höher oder niedriger werden kann, gleich neu anordnen.
        void ReflowAndArrange()
        {
            Reflow();
            app.ArrangeAll();
        }

        void UpdateTheme(DateTime now)
        {
            painter.UpdateTheme(now, Config.WindowsUsesLightTheme());
            if (BackColor != painter.BackColor) BackColor = painter.BackColor;
        }

        void UpdateSize()
        {
            int w = painter.Window(Def.Width);
            if (ClientSize.Width != w) ClientSize = new Size(w, Math.Max(ClientSize.Height, S(80)));
            int h;
            using (var g = CreateGraphics()) h = painter.Measure(g, w);
            if (ClientSize.Height != h) ClientSize = new Size(w, h);
        }

        /// Für die Anordnung: an diese Stelle setzen und merken. percent: der Maßstab des Bildschirms, auf dem sie liegt; das Fenster bekommt
        /// seine Größe dort mit, damit es beim Wechsel des Bildschirms nicht erst mit dem alten Maßstab erscheint.
        public void MoveTo(Point p, int percent)
        {
            Def.X = p.X; Def.Y = p.Y;
            UseScale(percent);
            using (var g = CreateGraphics())
            {
                int w = painter.Window(Def.Width);
                int h = painter.Measure(g, w);
                if (Location != p || ClientSize != new Size(w, h)) { Location = p; ClientSize = new Size(w, h); }
            }
        }

        /// Gerade mit der Maus gezogen oder in der Breite geändert – dann nicht anordnen.
        public bool Busy { get { return dragging || resizing; } }

        public void BringToView()
        {
            if (!app.OnAnyScreen(new Box(Left, Top, Width, Height))) { Def.X = int.MinValue; ApplyConfig(); }
            Show();
            if (Def.TopMost) Activate();
            else { TopMost = true; TopMost = false; }   // kurz nach vorn holen, damit man es findet
        }

        // ------------------------------------------------------------ Kinder
        public Account CurrentAccount()
        {
            var shown = painter.ShownKids();
            if (shown.Count > 0) return shown[0].Acc;
            if (Def.ChildKey.Length > 0)
            {
                var a = app.Cfg.FindAccount(Def.ChildKey.Split(':')[0]);
                if (a != null) return a;
            }
            foreach (var a in app.Cfg.Accounts) if (a.IsComplete) return a;
            return null;
        }

        void SwitchKid(int delta)
        {
            painter.KidIndex += delta;
            ReflowAndArrange();
        }

        // ------------------------------------------------------------ Menü
        void BuildMenu()
        {
            WidgetApp.ClearMenu(menu.Items);
            var kidKeys = new List<string>();
            foreach (var k0 in app.AllKids()) kidKeys.Add(k0.Key);
            var kidsMenu = new ToolStripMenuItem(Texte.EinstKind);
            var allItem = new ToolStripMenuItem(painter.Together ? Texte.EinstKindAlleZusammen : Texte.EinstKindAlleKinder, null, delegate { SetChild(""); });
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
                var none = new ToolStripMenuItem(Texte.EinstKinderKeine);
                none.Enabled = false;
                kidsMenu.DropDownItems.Add(none);
            }
            if (Views.KidChoiceShown(kidKeys)) menu.Items.Add(kidsMenu);   // bei genau einem Kind gibt es nichts zu wählen
            if (Def.Kind == "timetable" || Def.Kind == "all")
            {
                var compact = new ToolStripMenuItem(Texte.EinstKompakt);
                compact.Checked = Def.Compact;
                compact.Click += delegate { Def.Compact = !Def.Compact; app.SaveConfig(); ReflowAndArrange(); };
                menu.Items.Add(compact);
            }
            if (Def.Kind == "homework" || Def.Kind == "all")
            {
                var overdue = new ToolStripMenuItem(Texte.EinstUeberfaellige);
                overdue.Checked = Def.Overdue;
                overdue.Click += delegate { Def.Overdue = !Def.Overdue; app.SaveConfig(); ReflowAndArrange(); };
                menu.Items.Add(overdue);
            }
            if (Def.Kind == "absences" || Def.Kind == "all")
                menu.Items.Add(HideMenu(Texte.EinstEntschuldigteAusblenden, Def.HideExcused, delegate (int days) { Def.HideExcused = days; }));
            if (Def.Kind == "messages" || Def.Kind == "all")
                menu.Items.Add(HideMenu(Texte.EinstGeleseneAusblenden, Def.HideRead, delegate (int days) { Def.HideRead = days; }));
            if (Def.Kind == "all")
            {
                // Bereiche des Sammelwidgets: Mehrfachwahl, mindestens einer; das Menü bleibt dafür offen
                var sectionMenu = new ToolStripMenuItem(Texte.EinstBereiche);
                foreach (string s in Views.Sections)
                {
                    string sec = s;
                    var it = new ToolStripMenuItem(Views.SectionTitle(sec));
                    it.Tag = sec;
                    it.Click += delegate { ToggleSection(sec); MarkSections(sectionMenu); };
                    sectionMenu.DropDownItems.Add(it);
                }
                MarkSections(sectionMenu);
                sectionMenu.DropDown.Closing += delegate (object sender, ToolStripDropDownClosingEventArgs ev)
                {
                    if (ev.CloseReason == ToolStripDropDownCloseReason.ItemClicked) ev.Cancel = true;
                };
                menu.Items.Add(sectionMenu);
            }
            var top = new ToolStripMenuItem(Texte.MenueImmerImVordergrund);
            top.Checked = Def.TopMost;
            top.Click += delegate { Def.TopMost = !Def.TopMost; app.SaveConfig(); ApplyConfig(); };
            menu.Items.Add(top);
            menu.Items.Add(Texte.MenueGroesser, null, delegate { SetScale(Groesse.Bigger(Def.Scale)); });
            menu.Items.Add(Texte.MenueKleiner, null, delegate { SetScale(Groesse.Smaller(Def.Scale)); });
            var standard = new ToolStripMenuItem(Texte.MenueGroesse100);
            standard.Checked = Def.Scale == Groesse.Standard;
            standard.Click += delegate { SetScale(Groesse.Standard); };
            menu.Items.Add(standard);
            menu.Items.Add(Texte.EinstWidgetEntfernen, null, delegate { app.RemoveWidget(this); });
            menu.Items.Add(new ToolStripSeparator());
            app.AddGlobalItems(menu.Items, this);
        }

        /// Untermenü „… ausblenden“: nach 3, 7 oder 14 Tagen oder nie, die geltende Wahl abgehakt.
        ToolStripMenuItem HideMenu(string title, int current, Action<int> pick)
        {
            var sub = new ToolStripMenuItem(title);
            foreach (int d in Views.HideChoices)
            {
                int days = d;
                var it = new ToolStripMenuItem(days > 0 ? Texte.EinstAusblendenNach(days) : Texte.EinstAusblendenNie);
                it.Checked = days == current;
                it.Click += delegate { pick(days); app.SaveConfig(); ReflowAndArrange(); };
                sub.DropDownItems.Add(it);
            }
            return sub;
        }

        /// Größe in Prozent (70 bis 130): neu zeichnen, die anderen rücken nach.
        public void SetScale(int percent)
        {
            Def.Scale = Groesse.Norm((double)percent);
            app.SaveConfig();
            ReflowAndArrange();
        }

        void SetChild(string key)
        {
            Def.ChildKey = key;
            painter.KidIndex = 0;
            app.SaveConfig();
            ReflowAndArrange();
        }

        void MarkSections(ToolStripMenuItem sectionMenu)
        {
            var shown = Views.ShownSections(Def.Sections);
            foreach (ToolStripItem x in sectionMenu.DropDownItems)
            {
                var it = x as ToolStripMenuItem;
                if (it != null) it.Checked = shown.Contains(it.Tag as string ?? "");
            }
        }

        void ToggleSection(string s)
        {
            Def.Sections = Views.ToggleSection(Def.Sections, s);
            app.SaveConfig();
            ReflowAndArrange();
        }

        // ------------------------------------------------------------ Maus
        new void Click(Hit h)
        {
            if (h.Command == "kid") SwitchKid(h.Delta);
        }

        bool AtRightEdge(Point p) { return p.X >= ClientSize.Width - S(6); }

        protected override void OnMouseDown(MouseEventArgs e)
        {
            base.OnMouseDown(e);
            if (e.Button != MouseButtons.Left) return;
            var h = painter.HitAt(e.Location);
            if (h != null) { Click(h); return; }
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
                int unscaled = (int)Math.Round(w / painter.Factor);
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
            Cursor want = painter.HitAt(e.Location) != null ? Cursors.Hand : AtRightEdge(e.Location) ? Cursors.SizeWE : Cursors.Default;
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
            if (e.Button == MouseButtons.Left && painter.HitAt(e.Location) == null && !AtRightEdge(e.Location))
                app.OpenWeb(CurrentAccount());
        }

        protected override void OnMouseWheel(MouseEventArgs e)
        {
            base.OnMouseWheel(e);
            if (painter.Switchable && painter.HeaderRect.Contains(e.Location) && e.Delta != 0) SwitchKid(e.Delta > 0 ? -1 : 1);
        }

        // ------------------------------------------------------------ Zeichnen
        protected override void OnPaint(PaintEventArgs e)
        {
            painter.Paint(e.Graphics, ClientSize.Width, ClientSize.Height);
        }

        protected override void Dispose(bool disposing)
        {
            if (disposing) painter.Dispose();
            base.Dispose(disposing);
        }
    }
}
