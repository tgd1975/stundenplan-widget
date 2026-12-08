// Stundenplan-Widget für Windows – zeichnet den Inhalt eines Widgets auf ein beliebiges Graphics (Fenster oder Bitmap).
// Kein Fenster, kein Menü, keine Maus: das Fenster (WidgetForm.cs) ruft Measure und Paint auf.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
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
            t.Border = Painter.Mix(t.Bg, t.Muted, 0.21f);
            t.CurBg = Painter.Mix(t.Bg, t.Accent, dark ? 0.16f : 0.10f);
            return t;
        }
    }

    /// Eine Stelle im Widget, auf die man klickt (Kinder wechseln, Reiter).
    public class Hit
    {
        public Rectangle R;
        public string Command;   // "kid" (Delta -1 oder +1) oder "section" (Arg = Bereich)
        public int Delta;
        public string Arg;
        public Hit(Rectangle r, string command, int delta, string arg) { R = r; Command = command; Delta = delta; Arg = arg ?? ""; }
    }

    /// Zeichnet ein Widget: Measure gibt die Höhe, Paint zeichnet. Läuft auf jedem Graphics, auch dem einer Bitmap.
    public class Painter : IDisposable
    {
        readonly Board board;
        public readonly WidgetDef Def;
        /// Welches Kind das Widget zeigt (beim Wechseln); beim Zeichnen auf die Zahl der Kinder umgerechnet.
        public int KidIndex;
        /// Für Tests und Bilder: der Zeitpunkt, mit dem gerechnet wird; sonst die Uhr.
        public DateTime? Now;
        Theme th = Theme.Dark();
        ThemeState seasonal = new ThemeState("standard");
        public readonly float Scale;
        int width = 300;
        Font fTitle, fDate, fName, fSubject, fSubjectStrike, fSmall, fPeriod, fPill, fSymbol, fArrow, fTab, fTabSel;
        // Feste Höhe: Höhen der Einträge der letzten Zeichnung, wie viele ganze Einträge bleiben (-1 = alle), wie viele wegfielen
        readonly List<int> entryHeights = new List<int>();
        int entryLimit = -1, entriesDropped;
        int pendingExtra;      // Höhe der Überschrift vor dem ersten Eintrag eines Bereichs: sie fällt mit ihm weg
        bool listMode, listEnd;   // Sammelwidget als Liste: „+ N weitere“ gibt es nur einmal, am Ende
        readonly List<Hit> hits = new List<Hit>();
        Rectangle headerRect;
        bool switchable;
        static readonly Dictionary<string, Image> decor = new Dictionary<string, Image>();

        class Item
        {
            public Color Bar = Color.Empty;
            public string Left = "", Symbol = "", Title = "", Right = "", Detail = "";
            public Color LeftCol, SymCol, TitleCol, RightCol, DetailCol;
            public bool Faded;
        }


        public Painter(Board board, WidgetDef def, float scale)
        {
            this.board = board;
            Def = def;
            Scale = scale;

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
        }

        public int S(float v) { return (int)Math.Round(v * Scale); }

        DateTime NowValue { get { return Now ?? DateTime.Now; } }

        public Color BackColor { get { return th.Bg; } }
        public Rectangle HeaderRect { get { return headerRect; } }
        public bool Switchable { get { return switchable; } }

        /// Design und Farben für diesen Zeitpunkt: Hell oder Dunkel (Einstellung, sonst wie Windows), dazu Jahreszeit oder Fest.
        public void UpdateTheme(DateTime now, bool systemLight)
        {
            string t = board.Cfg.Theme;
            bool dark = t == "dark" || (t != "light" && !systemLight);
            seasonal = board.ThemeFor(ShownKids(), now);
            dark = dark || Feste.IsAlwaysDark(seasonal.Key);   // Goth: auch am hellen Gerät schwarz
            Theme b = dark ? Theme.Dark() : Theme.Light();
            if (seasonal.Key != "standard") b = b.Seasonal(seasonal, dark);
            th = b;
        }

        /// Höhe des Widgets bei dieser Breite. Bei fester Höhe (Def.Height): nur ganze Einträge, die mit „+ N weitere“ hineinpassen.
        public int Measure(Graphics g, int w)
        {
            width = w;
            entryLimit = -1;
            int h = Render(g, false);
            if (Def.Height > 0)
            {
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
            return h;
        }

        /// Zeichnet das Widget in ein Rechteck der Größe w × h (nach Measure).
        public void Paint(Graphics g, int w, int h)
        {
            width = w;
            g.Clear(th.Bg);
            Render(g, true);
            using (var p = new Pen(th.Border)) g.DrawRectangle(p, 0, 0, w - 1, h - 1);
        }

        public Hit HitAt(Point p)
        {
            for (int i = hits.Count - 1; i >= 0; i--) if (hits[i].R.Contains(p)) return hits[i];
            return null;
        }

        public List<Kid> ShownKids()
        {
            var kids = board.KidsFor(Def);
            if (Together || kids.Count <= 1) return kids;
            var one = new List<Kid>();
            one.Add(kids[Mod(KidIndex, kids.Count)]);
            return one;
        }

        static int Mod(int a, int n) { return ((a % n) + n) % n; }

        /// Übersicht und Mitteilungen: alle gewählten Kinder bzw. Zugänge in einer Liste, ohne Wechsel.
        public bool Together { get { return Def.Kind == "overview" || Def.Kind == "messages"; } }

        List<Account> RelevantAccounts()
        {
            var list = new List<Account>();
            if (Def.ChildKey.Length > 0)
            {
                var a = board.Cfg.FindAccount(Def.ChildKey.Split(':')[0]);
                if (a != null) { list.Add(a); return list; }
            }
            foreach (var a in board.Cfg.Accounts) if (a.IsComplete) list.Add(a);
            return list;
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
                    using (var s = typeof(Painter).Assembly.GetManifestResourceStream("decor." + name + ".png"))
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
            int W = width, pad = S(12), y = S(10);
            int inner = W - 2 * pad;
            DateTime now = NowValue, today = now.Date;
            var cfg = board.Cfg;
            bool overview = Def.Kind == "overview", messages = Def.Kind == "messages";
            bool combined = Def.Kind == "all";
            listMode = combined && !Views.IsTabs(Def.Presentation);
            string section = combined && !listMode ? Views.ActiveTab(Def.Section, Def.Tabs) : Def.Kind;
            var kids = cfg.IsComplete ? board.KidsFor(Def) : new List<Kid>();
            int total = board.AllKids().Count;
            Kid kid = null;
            if (!Together && kids.Count > 0) { KidIndex = Mod(KidIndex, kids.Count); kid = kids[KidIndex]; }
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
                    string pos = (KidIndex + 1) + "/" + kids.Count;
                    int pw = TextW(g, pos, fSmall), aw = S(20);
                    var rNext = new Rectangle(edge - aw, y, aw, rowH);
                    var rPos = new Rectangle(rNext.X - pw - S(2), y, pw, rowH);
                    var rPrev = new Rectangle(rPos.X - S(2) - aw, y, aw, rowH);
                    hits.Add(new Hit(rPrev, "kid", -1, null));
                    hits.Add(new Hit(rNext, "kid", 1, null));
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
                    hits.Add(new Hit(new Rectangle(pad, y, nw, rowH), "kid", 1, null));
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
                foreach (var a in cfg.Accounts) if (board.State(a).HasData) anyData = true;
                string msg = Def.ChildKey.Length > 0 && anyData ? "Das gewählte Kind wurde nicht gefunden. Rechtsklick → „Kind“."
                           : board.Loading ? "Lade Daten …" : "Noch keine Daten.";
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
                    case "messages": y = RenderItems(g, draw, Items(Views.MessageRows(board.State(kid.Acc).Messages, today, 12)), "Keine Mitteilungen in den letzten 30 Tagen.", y, W, pad); break;
                }
                // Mitteilungen gehören zum Zugang des Kindes, die anderen Bereiche zum Kind
                string err = section == "messages" ? board.State(kid.Acc).MessagesError : kid.Data.Error(section);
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
                var st = board.State(a);
                if (st.HasData && st.FetchedAt < oldest) oldest = st.FetchedAt;
                if (st.Error.Length == 0 || shownErrors >= 2) continue;
                string e = "⚠ " + (cfg.Accounts.Count > 1 ? a.User + ": " : "") + st.Error;
                y += Wrapped(g, draw, e, fSmall, th.Red, pad, y, inner, 3) + S(2);
                shownErrors++;
            }
            string status = board.Loading ? "Aktualisiere …" : oldest == DateTime.MaxValue ? ""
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
                hits.Add(new Hit(r, "section", 0, sec));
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
            var cfg = board.Cfg;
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
            if (Def.ChildKey.Length == 0) { foreach (var a in board.Cfg.Accounts) accounts.Add(a); }
            else foreach (var k in kids) if (!accounts.Contains(k.Acc)) accounts.Add(k.Acc);
            var msgs = new List<MessageItem>();
            var seen = new HashSet<string>();
            foreach (var a in accounts)
                foreach (var m in board.State(a).Messages)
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
            foreach (var a in accounts) if (board.State(a).HasData) anyData = true;
            string empty = kids.Count == 0 && board.Loading ? "Lade Daten …" : !anyData ? "Noch keine Daten."
                         : "Nichts Besonderes – keine Änderungen, Tests oder offenen Hausübungen.";
            return RenderItems(g, draw, list, empty, y, W, pad);
        }

        /// Widget „Mitteilungen“: gehört zum Zugang, nicht zum Kind – bei „alle“ die Mitteilungen aller
        /// Zugänge zusammen, sonst die des Zugangs des gewählten Kindes. Ein Ladefehler steht statt
        /// der Liste oder über ihr.
        int RenderMessages(Graphics g, bool draw, List<Kid> kids, DateTime today, int y, int W, int pad)
        {
            int inner = W - 2 * pad;
            var cfg = board.Cfg;
            if (Def.ChildKey.Length > 0 && kids.Count == 0)
            {
                bool known = false;
                foreach (var a in cfg.Accounts) if (board.State(a).HasData) known = true;
                string msg = known ? "Das gewählte Kind wurde nicht gefunden. Rechtsklick → „Kind“."
                           : board.Loading ? "Lade Daten …" : "Noch keine Daten.";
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
                var st = board.State(a);
                if (st.HasData) anyData = true;
                msgs.AddRange(st.Messages);
                users.Add(a.User); data.Add(st);
            }
            string err = Views.MessagesError(users, data, cfg.Accounts.Count > 1);
            var items = Items(Views.MessageRows(msgs, today, 12));
            if (items.Count == 0)
            {
                if (err.Length > 0) return Note(g, draw, err, th.Red, y, pad, inner);
                string empty = !anyData ? (board.Loading ? "Lade Daten …" : "Noch keine Daten.") : "Keine Mitteilungen in den letzten 30 Tagen.";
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
                    default: items = Items(Views.MessageRows(board.State(kid.Acc).Messages, today, int.MaxValue)); empty = "Keine Mitteilungen in den letzten 30 Tagen."; n = items.Count; break;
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
                string err = sec == "messages" ? board.State(kid.Acc).MessagesError : kid.Data.Error(sec);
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
        public void Dispose()
        {
            foreach (var f in new Font[] { fTitle, fDate, fName, fSubject, fSubjectStrike, fSmall, fPeriod, fPill, fSymbol, fArrow, fTab, fTabSel })
                if (f != null) f.Dispose();
        }
    }
}
