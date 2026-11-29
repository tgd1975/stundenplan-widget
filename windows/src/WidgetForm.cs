using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Net.NetworkInformation;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows.Forms;
using Microsoft.Win32;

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
    }

    public class WidgetForm : Form
    {
        Config cfg;
        List<Lesson> lessons = new List<Lesson>();
        DateTime fetchedAt = DateTime.MinValue, lastAttempt = DateTime.MinValue;
        int fetchedForDay;
        string error;
        bool loading, credentialsRejected;
        readonly System.Windows.Forms.Timer timer = new System.Windows.Forms.Timer();
        NotifyIcon tray;
        ContextMenuStrip menu;
        ToolStripMenuItem miTop, miAutostart;
        Theme th = Theme.Dark();
        float scale = 1f;
        Font fTitle, fDate, fSubject, fSubjectStrike, fSmall, fPeriod, fPill;
        bool dragging, moved;
        Point dragStart, formStart;
        static readonly bool IsWindows = Environment.OSVersion.Platform == PlatformID.Win32NT;

        public WidgetForm()
        {
            cfg = Config.Load();
            Text = "Stundenplan";
            FormBorderStyle = FormBorderStyle.None;
            ShowInTaskbar = false;
            StartPosition = FormStartPosition.Manual;
            SetStyle(ControlStyles.OptimizedDoubleBuffer | ControlStyles.AllPaintingInWmPaint | ControlStyles.UserPaint | ControlStyles.ResizeRedraw, true);
            using (var g = CreateGraphics()) scale = g.DpiX / 96f;

            fTitle = new Font("Segoe UI Semibold", 12.5f, FontStyle.Bold);
            fDate = new Font("Segoe UI", 9.5f);
            fSubject = new Font("Segoe UI Semibold", 10f, FontStyle.Bold);
            fSubjectStrike = new Font("Segoe UI Semibold", 10f, FontStyle.Bold | FontStyle.Strikeout);
            fSmall = new Font("Segoe UI", 8.5f);
            fPeriod = new Font("Segoe UI Semibold", 10f, FontStyle.Bold);
            fPill = new Font("Segoe UI Semibold", 7.5f, FontStyle.Bold);

            BuildMenu();
            ContextMenuStrip = menu;
            try
            {
                tray = new NotifyIcon();
                tray.Text = "Stundenplan";
                tray.Icon = AppIcon();
                tray.ContextMenuStrip = menu;
                tray.DoubleClick += delegate { BringToView(); };
                tray.Visible = true;
            }
            catch { tray = null; }

            List<Lesson> cached; DateTime cachedAt;
            if (Cache.Load(CacheKey(), out cached, out cachedAt)) { lessons = cached; fetchedAt = cachedAt; fetchedForDay = UntisClient.ToUntisDate(cachedAt.Date); }

            ApplyConfig();
            timer.Interval = 15000;
            timer.Tick += delegate { Tick(); };
            timer.Start();
            SystemEvents.PowerModeChanged += OnPowerModeChanged;
            SystemEvents.UserPreferenceChanged += OnUserPreferenceChanged;
            NetworkChange.NetworkAvailabilityChanged += OnNetworkChanged;
        }

        string CacheKey() { return cfg.Server + "|" + cfg.School + "|" + cfg.User + "|" + cfg.ClassName; }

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

        protected override void OnShown(EventArgs e)
        {
            base.OnShown(e);
            if (!cfg.IsComplete) BeginInvoke((MethodInvoker)delegate { OpenSettings(); });
            else RefreshNow(false);
        }

        [StructLayout(LayoutKind.Sequential)]
        struct WINDOWPOS { public IntPtr hwnd, hwndInsertAfter; public int x, y, cx, cy; public uint flags; }

        protected override void WndProc(ref Message m)
        {
            // Modus "Auf dem Desktop": Fenster bleibt hinter allen anderen Fenstern.
            if (IsWindows && m.Msg == 0x0046 && cfg.Mode != "top")   // WM_WINDOWPOSCHANGING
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

        void ApplyConfig()
        {
            th = cfg.Theme == "light" ? Theme.Light() : cfg.Theme == "dark" ? Theme.Dark()
                : (Config.WindowsUsesLightTheme() ? Theme.Light() : Theme.Dark());
            BackColor = th.Bg;
            Opacity = cfg.OpacityPercent / 100.0;
            TopMost = cfg.Mode == "top";
            UpdateSize();
            Point p;
            if (cfg.X == int.MinValue || !OnSomeScreen(new Point(cfg.X, cfg.Y)))
            {
                Rectangle wa = Screen.PrimaryScreen.WorkingArea;
                p = new Point(wa.Right - Width - S(16), wa.Top + S(16));
            }
            else p = new Point(cfg.X, cfg.Y);
            Location = p;
            Invalidate();
        }

        static bool OnSomeScreen(Point p)
        {
            foreach (var s in Screen.AllScreens)
                if (s.WorkingArea.Contains(new Point(p.X + 40, p.Y + 10))) return true;
            return false;
        }

        void UpdateSize()
        {
            int w = S(cfg.Width);
            if (ClientSize.Width != w) ClientSize = new Size(w, Math.Max(ClientSize.Height, S(80)));
            int h;
            using (var g = CreateGraphics()) h = Render(g, false);
            if (ClientSize.Height != h) ClientSize = new Size(w, h);
        }

        void BringToView()
        {
            if (!OnSomeScreen(Location)) { cfg.X = int.MinValue; ApplyConfig(); }
            Show();
            if (cfg.Mode == "top") Activate();
            else
            {
                // kurz in den Vordergrund holen, damit man es findet
                TopMost = true; TopMost = false;
            }
        }

        // ------------------------------------------------------------ Menü
        void BuildMenu()
        {
            menu = new ContextMenuStrip();
            menu.Items.Add("Jetzt aktualisieren", null, delegate { credentialsRejected = false; RefreshNow(true); });
            menu.Items.Add("WebUntis im Browser öffnen", null, delegate { OpenWeb(); });
            menu.Items.Add(new ToolStripSeparator());
            menu.Items.Add("Einstellungen …", null, delegate { OpenSettings(); });
            miTop = new ToolStripMenuItem("Immer im Vordergrund");
            miTop.Click += delegate { cfg.Mode = cfg.Mode == "top" ? "desktop" : "top"; cfg.Save(); ApplyConfig(); };
            menu.Items.Add(miTop);
            miAutostart = new ToolStripMenuItem("Mit Windows starten");
            miAutostart.Click += delegate
            {
                try { Config.AutostartEnabled = !Config.AutostartEnabled; }
                catch (Exception ex) { MessageBox.Show("Autostart konnte nicht geändert werden: " + ex.Message, "Stundenplan"); }
            };
            menu.Items.Add(miAutostart);
            menu.Items.Add(new ToolStripSeparator());
            menu.Items.Add("Beenden", null, delegate { Close(); });
            menu.Opening += delegate
            {
                miTop.Checked = cfg.Mode == "top";
                miAutostart.Checked = Config.AutostartEnabled;
            };
        }

        void OpenWeb()
        {
            if (!cfg.IsComplete) return;
            try { Process.Start(new UntisClient(cfg.Server, cfg.School).WebUrl()); } catch { }
        }

        bool settingsOpen;
        void OpenSettings()
        {
            if (settingsOpen) return;
            settingsOpen = true;
            try
            {
                using (var f = new SettingsForm(cfg))
                {
                    if (f.ShowDialog() == DialogResult.OK)
                    {
                        bool accountChanged = f.Result.Server != cfg.Server || f.Result.School != cfg.School
                            || f.Result.User != cfg.User || f.Result.Password != cfg.Password || f.Result.ClassName != cfg.ClassName;
                        cfg = f.Result;
                        cfg.Save();
                        if (accountChanged) { lessons = new List<Lesson>(); fetchedAt = DateTime.MinValue; error = null; credentialsRejected = false; }
                        ApplyConfig();
                        RefreshNow(true);
                    }
                }
            }
            finally { settingsOpen = false; }
        }

        protected override void OnFormClosed(FormClosedEventArgs e)
        {
            SystemEvents.PowerModeChanged -= OnPowerModeChanged;
            SystemEvents.UserPreferenceChanged -= OnUserPreferenceChanged;
            NetworkChange.NetworkAvailabilityChanged -= OnNetworkChanged;
            if (tray != null) { tray.Visible = false; tray.Dispose(); }
            base.OnFormClosed(e);
        }

        // ------------------------------------------------------------ Ereignisse
        void OnPowerModeChanged(object s, PowerModeChangedEventArgs e)
        {
            if (e.Mode == PowerModes.Resume)
                BeginInvoke((MethodInvoker)delegate { lastAttempt = DateTime.Now.AddMinutes(-10); fetchedAt = fetchedAt.AddDays(-1); });
        }

        void OnUserPreferenceChanged(object s, UserPreferenceChangedEventArgs e)
        {
            if (cfg.Theme == "auto") BeginInvoke((MethodInvoker)delegate { ApplyConfig(); });
        }

        void OnNetworkChanged(object s, NetworkAvailabilityEventArgs e)
        {
            if (e.IsAvailable && error != null)
                BeginInvoke((MethodInvoker)delegate { RefreshNow(false); });
        }

        void Tick()
        {
            DateTime now = DateTime.Now;
            if (cfg.IsComplete && !loading && !credentialsRejected)
            {
                double sinceAttempt = (now - lastAttempt).TotalMinutes;
                bool due = (now - fetchedAt).TotalMinutes >= cfg.RefreshMinutes
                           || fetchedForDay != UntisClient.ToUntisDate(now.Date);
                double minGap = error != null ? Math.Min(5, cfg.RefreshMinutes) : 1;
                if (due && sinceAttempt >= minGap) RefreshNow(false);
            }
            UpdateSize();
            Invalidate();
        }

        // ------------------------------------------------------------ Laden
        void RefreshNow(bool userInitiated)
        {
            if (loading || !cfg.IsComplete) return;
            if (credentialsRejected && !userInitiated) return;
            loading = true;
            lastAttempt = DateTime.Now;
            Invalidate();
            Config c = cfg;
            DateTime today = DateTime.Today;
            ThreadPool.QueueUserWorkItem(delegate
            {
                List<Lesson> res = null; string err = null; int code = 0;
                try { res = Fetch(c, today); }
                catch (UntisException ex) { err = ex.Message; code = ex.Code; }
                catch (Exception ex) { err = ex.Message; }
                try { BeginInvoke((MethodInvoker)delegate { OnFetched(c, res, err, code, today); }); }
                catch { }
            });
        }

        public static List<Lesson> Fetch(Config c, DateTime today)
        {
            var client = new UntisClient(c.Server, c.School);
            client.Login(c.User, c.Password);
            try
            {
                int id = client.PersonId, type = client.PersonType;
                if (c.ClassName.Trim().Length > 0) { id = client.FindClassId(c.ClassName); type = 1; }
                List<Lesson> list;
                try { list = client.GetUpcoming(id, type, today); }
                catch (UntisException ex)
                {
                    if (type != 1 && (ex.Code == -8509 || type != 5))
                        throw new UntisException(ex.Code, ex.Message + " (Kontotyp " + type + ": Bei Eltern-Konten bitte eine Klasse eintragen.)");
                    throw;
                }
                try { Timetable.ApplyTimegrid(list, client.GetTimegrid()); } catch { }
                return list;
            }
            finally { client.Logout(); }
        }

        void OnFetched(Config c, List<Lesson> res, string err, int code, DateTime today)
        {
            loading = false;
            if (c != cfg) { Invalidate(); return; }   // Einstellungen wurden inzwischen geändert
            if (res != null)
            {
                lessons = res; fetchedAt = DateTime.Now; fetchedForDay = UntisClient.ToUntisDate(today); error = null;
                Cache.Save(lessons, fetchedAt, CacheKey());
            }
            else
            {
                error = err;
                if (code == -8504 || code == -8500) credentialsRejected = true;   // nicht endlos mit falschen Daten anmelden
            }
            UpdateSize();
            Invalidate();
        }

        // ------------------------------------------------------------ Maus
        protected override void OnMouseDown(MouseEventArgs e)
        {
            base.OnMouseDown(e);
            if (e.Button != MouseButtons.Left) return;
            dragging = true; moved = false;
            dragStart = Cursor.Position; formStart = Location;
            Capture = true;
        }

        protected override void OnMouseMove(MouseEventArgs e)
        {
            base.OnMouseMove(e);
            if (!dragging) return;
            Point c = Cursor.Position;
            int dx = c.X - dragStart.X, dy = c.Y - dragStart.Y;
            if (!moved && Math.Abs(dx) + Math.Abs(dy) < 3) return;
            moved = true;
            Location = new Point(formStart.X + dx, formStart.Y + dy);
        }

        protected override void OnMouseUp(MouseEventArgs e)
        {
            base.OnMouseUp(e);
            if (!dragging) return;
            dragging = false; Capture = false;
            if (moved) { cfg.X = Location.X; cfg.Y = Location.Y; cfg.Save(); }
        }

        protected override void OnMouseDoubleClick(MouseEventArgs e)
        {
            base.OnMouseDoubleClick(e);
            if (e.Button == MouseButtons.Left) OpenWeb();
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

        static void FillRound(Graphics g, Color c, Rectangle r, int radius)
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

        int Wrapped(Graphics g, bool draw, string s, Font f, Color c, int x, int y, int w, int maxLines)
        {
            var flags = TextFormatFlags.NoPrefix | TextFormatFlags.WordBreak | TextFormatFlags.NoPadding | TextFormatFlags.EndEllipsis;
            int h = TextRenderer.MeasureText(g, s, f, new Size(w, int.MaxValue), flags).Height;
            h = Math.Min(h, f.Height * maxLines);
            if (draw) TextRenderer.DrawText(g, s, f, new Rectangle(x, y, w, h), c, flags);
            return h;
        }

        string StatusText()
        {
            if (loading) return "Aktualisiere …";
            if (fetchedAt == DateTime.MinValue) return "";
            return "Stand " + fetchedAt.ToString(fetchedAt.Date == DateTime.Today ? "HH:mm" : "dd.MM. HH:mm");
        }

        int Render(Graphics g, bool draw)
        {
            int W = ClientSize.Width, pad = S(12), y = S(10);
            int inner = W - 2 * pad;
            DateTime now = DateTime.Now;
            DayView view = Timetable.PickDay(lessons, now);

            string title, dateText;
            if (!cfg.IsComplete) { title = "Stundenplan"; dateText = ""; }
            else if (view.HasDay) { title = view.Title; dateText = view.DateText; }
            else { title = "Stundenplan"; dateText = ""; }

            int titleH = fTitle.Height;
            if (draw)
            {
                int dw = TextW(g, dateText, fDate);
                DrawT(g, title, fTitle, th.Fg, new Rectangle(pad, y, inner - dw - S(8), titleH), TextFormatFlags.Left);
                DrawT(g, dateText, fDate, th.Muted, new Rectangle(W - pad - dw, y + S(1), dw, titleH), TextFormatFlags.Right);
            }
            y += titleH + S(5);
            if (draw) using (var p = new Pen(th.Border)) g.DrawLine(p, pad, y, W - pad, y);
            y += S(6);

            if (!cfg.IsComplete)
                y += Wrapped(g, draw, "Rechtsklick → „Einstellungen …“, um Schule und Zugangsdaten einzutragen.", fDate, th.Muted, pad, y, inner, 4) + S(4);
            else if (view.HasDay)
            {
                bool grid = false;
                foreach (var l in view.Lessons) if (l.PeriodFrom.Length > 0) grid = true;
                foreach (var l in view.Lessons) y = Row(g, draw, l, view, now, y, W, pad, grid);
            }
            else if (fetchedAt != DateTime.MinValue)
                y += Wrapped(g, draw, "Keine Stunden in den nächsten zwei Wochen.", fDate, th.Muted, pad, y, inner, 2) + S(4);
            else if (loading)
                y += Wrapped(g, draw, "Lade Stundenplan …", fDate, th.Muted, pad, y, inner, 2) + S(4);

            y += S(2);
            if (error != null)
                y += Wrapped(g, draw, "⚠ " + error, fSmall, th.Red, pad, y, inner, 3) + S(2);
            string st = StatusText();
            if (st.Length > 0)
            {
                if (draw) DrawT(g, st, fSmall, Fade(th.Muted, th.Bg, 0.25f), new Rectangle(pad, y, inner, fSmall.Height), TextFormatFlags.Right);
                y += fSmall.Height;
            }
            return y + S(8);
        }

        int Row(Graphics g, bool draw, Lesson l, DayView view, DateTime now, int y, int W, int pad, bool grid)
        {
            int l1 = fSubject.Height, l2 = fSmall.Height;
            int h = l1 + l2 + S(8);
            if (!draw) return y + h;

            int nowMin = now.Hour * 60 + now.Minute;
            bool isNow = view.IsToday && nowMin >= Timetable.Minutes(l.Start) && nowMin < Timetable.Minutes(l.End);
            bool past = view.IsToday && nowMin >= Timetable.Minutes(l.End);
            bool changed = l.Irregular || l.TeacherChanged || l.RoomChanged;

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
            DrawT(g, Timetable.Hhmm(l.Start), fSmall, muted, new Rectangle(x + colP, ty, colT, l1), TextFormatFlags.Left);
            DrawT(g, Timetable.Hhmm(l.End), fSmall, muted, new Rectangle(x + colP, ty + l1, colT, l2), TextFormatFlags.Left);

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
            if (l.RoomChanged && l.RoomOrg.Length > 0) parts.Add("Raum statt " + l.RoomOrg);
            if (l.Info.Length > 0) parts.Add(l.Info);
            DrawT(g, string.Join(" · ", parts.ToArray()), fSmall, changed && !l.Cancelled && l.Info.Length > 0 ? Fade(th.Orange, th.Bg, fade) : muted,
                 new Rectangle(xs, ty + l1, right - pillW - S(6) - xs, l2), TextFormatFlags.Left);
            return y + h;
        }

        // ------------------------------------------------------------ Symbol
        static Icon AppIcon()
        {
            try
            {
                var ico = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
                if (ico != null) return ico;
            }
            catch { }
            using (var bmp = new Bitmap(32, 32))
            {
                using (var g = Graphics.FromImage(bmp))
                {
                    g.SmoothingMode = SmoothingMode.AntiAlias;
                    FillRound(g, Color.FromArgb(26, 115, 232), new Rectangle(1, 3, 30, 28), 5);
                    using (var b = new SolidBrush(Color.White)) g.FillRectangle(b, 5, 11, 22, 16);
                }
                return Icon.FromHandle(bmp.GetHicon());
            }
        }
    }
}
