// Stundenplan-Widget für Windows – zeichnet den Inhalt eines Widgets auf ein beliebiges Graphics (Fenster oder Bitmap).
// Kein Fenster, kein Menü, keine Maus: das Fenster (WidgetForm.cs) ruft Measure und Paint auf.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Text;
using System.Windows.Forms;

namespace StundenplanWidget
{
    /// Eine Stelle im Widget, auf die man klickt (Kinder wechseln).
    public class Hit
    {
        public Rectangle R;
        public string Command;   // "kid" (Delta -1 oder +1)
        public int Delta;
        public Hit(Rectangle r, string command, int delta) { R = r; Command = command; Delta = delta; }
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
        /// Karte im Widget-Board (Karten.Klein, Mittel, Gross): zeigt, was in dieser Größe vorgesehen ist (Karten.Reduziere); sonst null.
        public string Karte;
        Palette pal = Palette.For("standard", true);
        ThemeState seasonal = new ThemeState("standard");
        Shown screen = new Shown();
        /// Skalierung des Bildschirms (DPI-Faktor, 1 = 96 dpi), vom Aufrufer, nicht vom Hauptbildschirm.
        public readonly float Scale;
        /// Größe des Widgets in Prozent (100 = normal), vom Aufrufer: Schrift, Maße und Abstände wachsen gemeinsam mit.
        public readonly int Size;
        /// Der Maßstab des Bildschirms in ganzen Prozent (150 = 144 dpi), so wie ihn Groesse.WindowScaled rechnet.
        public readonly int ScalePercent;
        int width = 300;
        Font fTitle, fGruss, fDate, fName, fSubject, fSubjectStrike, fEntry, fSmall, fSmallBold, fStand, fPeriod, fPill, fSymbol, fArrow;
        readonly Dictionary<string, Font> symbolFonts = new Dictionary<string, Font>();   // Zeilensymbole je Zeichen, mit eigener Größe
        // Feste Höhe: Höhen der Einträge der letzten Zeichnung, wie viele ganze Einträge bleiben (-1 = alle), wie viele wegfielen
        readonly List<int> entryHeights = new List<int>();
        int entryLimit = -1, entriesDropped, lessonsSkipped, skipLessons, lessonsAt = -1;   // lessonsAt: Nummer des ersten Eintrags der Stunden von heute
        readonly List<string> droppedErrors = new List<string>();   // Fehlerzeilen weggekürzter Abschnitte: sie wandern in den Fuß, eine Fehlerzeile fällt nie weg
        /// Für Tests: die Fehlerzeilen weggekürzter Abschnitte der letzten Zeichnung (sie stehen dann im Fuß).
        public IList<string> DroppedErrorLines { get { return droppedErrors; } }
        /// Für Tests: wie viele Einträge der letzten Zeichnung ganz gezeichnet wurden und wie viele bei fester Höhe in „+ N weitere“ landeten.
        public int EntriesShown { get { return entryHeights.Count - entriesDropped; } }
        public int EntriesDropped { get { return entriesDropped; } }
        /// Für Tests: die kleine Karte hat die Fehlerzeile weggelassen, weil sonst nicht Jetzt und Dann (ein Eintrag) hineingepasst hätten.
        public bool ErrorsHidden { get { return hideErrors; } }
        /// Für Tests: die kleine Karte „Tests“ hat die Art weggelassen; die kleine Karte „Stundenplan“ zeigt den Beginn neben dem Fach.
        public bool ArtHidden { get { return ohneArt; } }
        public bool BeginnShown { get { return kleinBeginn; } }
        /// Für Tests: ein Fach der kleinen Karte (Stundenplan, Tests) wurde gekürzt.
        public bool SubjectCut { get { return fachGekuerzt; } }
        /// Wie viele frühere Stunden oben wegfielen, damit die laufende Stunde bei fester Höhe oben steht (ohne Hinweis im Widget).
        public int LessonsSkipped { get { return lessonsSkipped; } }
        bool hideErrors;       // die kleine Karte lässt die Fehlerzeile weg, wenn sonst nicht Jetzt und Dann (ein Eintrag) hineinpassen
        bool ohneArt;          // die kleine Karte „Tests“ lässt die Art (Schularbeit, Test) weg, wenn sonst Tag und Fach nicht hineinpassen
        bool kleinBeginn;      // die kleine Karte „Stundenplan“ zeigt den Beginn, weil er in jeder Zeile neben dem Fach Platz hat
        bool fachGekuerzt;     // in der kleinen Karte ist ein Fach nicht ganz hineingegangen (das Fach darf nie fehlen, gekürzt wäre ein Fehler)
        int pendingExtra;      // Höhe der Überschrift vor dem ersten Eintrag eines Bereichs: sie fällt mit ihm weg
        bool listMode, listEnd;   // Sammelwidget als Liste: „+ N weitere“ gibt es nur einmal, am Ende
        readonly List<Hit> hits = new List<Hit>();
        Rectangle headerRect;
        static readonly Dictionary<string, Image> decor = new Dictionary<string, Image>();

        /// scale = Skalierung des Bildschirms (DPI-Faktor), size = Größe in Prozent (Vorgabe 100). Beides legt der Aufrufer fest;
        /// der Painter fragt keinen Bildschirm (die Naht für Widget-Anbieter und mehrere Bildschirme).
        public Painter(Board board, WidgetDef def, float scale, int size = 100)
        {
            this.board = board;
            Def = def;
            Scale = scale;
            Size = size;
            ScalePercent = (int)Math.Round(scale * 100f);

            // Größen aus tokens.json (type.groups „Widget“, pt = px × 0,75): titel, gruss (Datum), text, fach, eintrag, abschnitt, klein, stand, pill
            fTitle = F("Segoe UI", Gestalt.TitelPt, FontStyle.Bold);
            fGruss = F("Segoe UI", Gestalt.GrussPt);
            fDate = F("Segoe UI", Gestalt.TextPt);                  // Raum, Hinweis bei leerer Liste, Namen der Übersicht
            fName = F("Segoe UI", Gestalt.TextPt, FontStyle.Bold);   // Name des Kindes
            fSubject = F("Segoe UI", Gestalt.FachPt, FontStyle.Bold);
            fSubjectStrike = F("Segoe UI", Gestalt.FachPt, FontStyle.Bold | FontStyle.Strikeout);
            fEntry = F("Segoe UI", Gestalt.EintragPt, FontStyle.Bold);
            fSmall = F("Segoe UI", Gestalt.KleinPt);
            fSmallBold = F("Segoe UI", Gestalt.AbschnittPt, FontStyle.Bold);   // Abschnittsüberschrift im Sammelwidget als Liste (abschnitt, 13 px)
            fStand = F("Segoe UI", Gestalt.StandPt);
            fPeriod = F("Segoe UI", Gestalt.FachPt, FontStyle.Bold);
            fPill = F("Segoe UI", Gestalt.PillPt, FontStyle.Bold);
            fSymbol = F("Segoe UI Symbol", Gestalt.TextPt);
            fArrow = F("Segoe UI Symbol", Gestalt.TextPt);
        }

        /// Faktor auf die Schriftgröße des Zeilensymbols (★ ✉ ☐ ✎ vor dem Titel): die Schrift zeichnet sie unterschiedlich groß, so wirken sie
        /// gleich groß (gemessen an den Bildern der CI: größte Kantenlänge wie beim ★). Die Faktoren je Plattform stehen in docs/gestaltung/README.md.
        public static float SymbolFactor(string symbol)
        {
            if (symbol == Texte.SymbolMitteilung) return 1.2f;
            return 1f;
        }

        Font SymbolFont(string symbol)
        {
            Font f;
            if (!symbolFonts.TryGetValue(symbol, out f))
            {
                f = F("Segoe UI Symbol", Gestalt.TextPt * SymbolFactor(symbol));
                symbolFonts[symbol] = f;
            }
            return f;
        }

        /// Schrift in der Größe des Widgets: pt aus tokens.json (px × 0,75) mal Maßstab des Bildschirms mal Größe in Prozent, in Pixeln. Die Einheit
        /// Pixel macht die Schrift (und Font.Height) unabhängig von der DPI des Graphics: dasselbe Widget hat auf einer Bitmap, in einem Fenster
        /// auf einem 100-%-Bildschirm und in einem auf einem 150-%-Bildschirm dieselben Maße (Per-Monitor-DPI, GU-8); bei 100 % und Größe 100
        /// ist es dieselbe Schrift wie bisher (12 px für 9 pt).
        Font F(string family, float pt, FontStyle style = FontStyle.Regular) { return new Font(family, pt * 96f / 72f * Factor, style, GraphicsUnit.Pixel); }

        /// Pixel dieses Widgets: Maß aus tokens.json mal Skalierung des Bildschirms mal Größe in Prozent, ab .5 aufwärts gerundet (Groesse.Round).
        public int S(float v) { return Groesse.Round(v * (double)Scale * Size / 100.0); }

        /// Breite oder Höhe des Fensters aus einem Grundwert (Breite, feste Höhe): einmal gerundet (Groesse.WindowScaled), nicht Größe und Maßstab einzeln.
        public int Window(int baseValue) { return Groesse.WindowScaled(baseValue, Size, ScalePercent); }

        /// Skalierung und Größe zusammen.
        public float Factor { get { return Size == 100 ? Scale : Scale * Size / 100f; } }

        DateTime NowValue { get { return Now ?? DateTime.Now; } }

        public Color BackColor { get { return C(pal.Bg); } }
        public Rectangle HeaderRect { get { return headerRect; } }
        public bool Switchable { get { return screen.Switchable; } }

        /// Design und Farben für diesen Zeitpunkt: Hell oder Dunkel (Einstellung, sonst wie Windows), dazu Jahreszeit oder Fest.
        public void UpdateTheme(DateTime now, bool systemLight)
        {
            string t = board.Cfg.Theme;
            bool dark = t == "dark" || (t != "light" && !systemLight);
            seasonal = board.ThemeFor(ShownKids(), now);
            dark = dark || Feste.IsAlwaysDark(seasonal.Key);   // Goth: auch am hellen Gerät schwarz
            pal = Palette.For(seasonal.Key, dark);
        }

        /// Höhe des Widgets bei dieser Breite. Bei fester Höhe (Def.Height): nur ganze Einträge, die mit „+ N weitere“ hineinpassen.
        public int Measure(Graphics g, int w)
        {
            width = w;
            entryLimit = -1;
            skipLessons = 0;
            lessonsAt = -1;
            screen = Present.Build(board, Def, KidIndex, NowValue, seasonal);
            if (Karte != null) Karten.Reduziere(screen, Def, Karte);
            KidIndex = screen.KidIndex;
            hideErrors = false;
            ohneArt = false;
            int h = Render(g, false);
            if (Def.Height > 0)
            {
                int target = Window(Def.Height);
                if (h > target && Karte == Karten.Klein && HatArt())
                {
                    // Tag und Fach haben Vorrang vor der Art (iPhone: die Art steht, wo Platz ist): erst sie weglassen, bevor der Eintrag ganz wegfällt
                    ohneArt = true;
                    h = Render(g, false);
                }
                if (h > target)
                {
                    h = FitFixed(g, h, target);
                    // Die kleine Karte (auch am Sperrbildschirm) zeigt zuerst den Inhalt, dann die Fehlerzeile (wie am iPhone, Lock.swift): bei „Nächste
                    // Stunde“ haben Jetzt und Dann Vorrang, bei den anderen Arten ein Eintrag. Bleibt nach der Fehlerzeile weniger Platz, entfällt sie;
                    // dass die Daten alt sind, zeigt der Stand ab dem Vortag. Die anderen Größen lassen eine Fehlerzeile nie weg.
                    if (Karte == Karten.Klein && screen.Errors.Count > 0 && entryLimit >= 0 && entryLimit < MinimumEntries())
                    {
                        hideErrors = true;
                        entryLimit = -1;
                        skipLessons = 0;
                        h = Render(g, false);
                        if (h > target) h = FitFixed(g, h, target);
                    }
                }
                h = target;
            }
            return h;
        }

        /// Hat ein Eintrag der kleinen Karte „Tests“ eine Art, die wegfallen kann?
        bool HatArt()
        {
            foreach (var b in screen.Blocks)
                if (b.Entries != null) foreach (var e in b.Entries) if (e.Stacked && e.Detail.Length > 0) return true;
            return false;
        }

        /// Bei fester Höhe: wie viele ganze Einträge bleiben (Fit.SkipTop), danach noch einmal gezeichnet; gibt die neue Höhe zurück.
        int FitFixed(Graphics g, int h, int target)
        {
            int sum = 0;
            foreach (int e in entryHeights) sum += e;
            int[] heights = entryHeights.ToArray();
            int fixedPart = h - sum;
            // Laufende Stunde oben (Fit.SkipTop): frühere Stunden fallen oben weg, ohne Hinweis, sie zählen nicht in „+ N weitere“.
            // Der Block mit den Stunden steht nicht unbedingt vorn: lessonsAt sagt, ab welchem Eintrag seine Zeilen kommen.
            Block fb = FocusBlock();
            skipLessons = Fit.SkipTop(heights, lessonsAt, fb != null ? fb.Lessons.Count : 0, fb != null ? fb.Focus : -1, fixedPart,
                                      MoreHeight(), target, out entryLimit);
            return Render(g, false);
        }

        /// Wie viele Einträge die kleine Karte mindestens zeigt, bevor eine Fehlerzeile Platz bekommt: bei „Nächste Stunde“ Jetzt und Dann, sonst einen.
        int MinimumEntries()
        {
            int next = 0;
            foreach (var b in screen.Blocks) if (b.Next != null) next += b.Next.Count;
            return Math.Min(next > 0 ? next : 1, entryHeights.Count);
        }

        /// Zeichnet das Widget in ein Rechteck der Größe w × h (nach Measure).
        public void Paint(Graphics g, int w, int h)
        {
            width = w;
            screen = Present.Build(board, Def, KidIndex, NowValue, seasonal);
            if (Karte != null) Karten.Reduziere(screen, Def, Karte);
            KidIndex = screen.KidIndex;
            g.Clear(C(pal.Bg));
            Render(g, true);
            using (var p = new Pen(C(pal.Line))) g.DrawRectangle(p, 0, 0, w - 1, h - 1);
        }

        public Hit HitAt(Point p)
        {
            for (int i = hits.Count - 1; i >= 0; i--) if (hits[i].R.Contains(p)) return hits[i];
            return null;
        }

        public List<Kid> ShownKids() { return Present.ShownKids(board, Def, KidIndex); }

        /// Übersicht und Mitteilungen: alle gewählten Kinder bzw. Zugänge in einer Liste, ohne Wechsel.
        public bool Together { get { return Present.Together(Def); } }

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
            if (draw) DrawT(g, Views.ListMoreText(entriesDropped), fSmall, C(pal.Muted), new Rectangle(pad + S(2), y + S(2), inner - S(2), fSmall.Height), TextFormatFlags.Left);
            return y + MoreHeight();
        }

        /// 0xRRGGBB aus der Palette als Farbe.
        static Color C(int rgb) { return Color.FromArgb((rgb >> 16) & 0xFF, (rgb >> 8) & 0xFF, rgb & 0xFF); }

        /// Die Farbe eines Zwecks in der Palette des Designs; Text eines zurückgenommenen Eintrags in „faded“.
        Color Tn(Tone t, bool faded)
        {
            if (faded && t != Tone.Accent && t != Tone.Cancel && t != Tone.Change && t != Tone.Exam) return C(pal.Faded);
            switch (t)
            {
                case Tone.Ink: return C(pal.Ink);
                case Tone.Muted: return C(pal.Muted);
                case Tone.Accent: return C(pal.Accent);
                case Tone.Cancel: return C(pal.Cancel);
                case Tone.Change: return C(pal.Change);
                case Tone.Exam: return C(pal.Exam);
            }
            return Color.Empty;
        }
        Color Tn(Tone t) { return Tn(t, false); }

        static GraphicsPath RoundRect(Rectangle r, int radius)
        {
            var p = new GraphicsPath();
            int d = Math.Max(1, Math.Min(radius * 2, Math.Min(r.Width, r.Height)));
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

        // Text: Graphics.DrawString (GDI+), geglättet ohne Raster (AntiAlias; AntiAliasGridFit rundet die Zeichenabstände
        // auf ganze Pixel, der Text wirkt gesperrt und die Kürzung kommt früher), statt TextRenderer (GDI). TextRenderer zeichnet mit der
        // ClearType-Einstellung des Systems und trifft auf einer Bitmap (CI-Bilder) auf die GDI+-Fläche der Pills und Balken:
        // heller Text wirkte fett und dunkel, Text auf einer Pill verschmiert (TD-72). Die Fenster des Widgets
        // und die Bitmaps der CI zeichnen so mit demselben Weg, unabhängig von der ClearType-Einstellung.
        static StringFormat TextFormat(TextFormatFlags extra, bool single)
        {
            var sf = new StringFormat(StringFormat.GenericTypographic);   // ohne Innenabstand, Breite genau
            sf.Trimming = StringTrimming.EllipsisCharacter;
            sf.FormatFlags |= StringFormatFlags.LineLimit;
            if (single) { sf.FormatFlags |= StringFormatFlags.NoWrap; sf.LineAlignment = StringAlignment.Center; }
            sf.Alignment = (extra & TextFormatFlags.HorizontalCenter) != 0 ? StringAlignment.Center
                         : (extra & TextFormatFlags.Right) != 0 ? StringAlignment.Far : StringAlignment.Near;
            return sf;
        }

        static void DrawT(Graphics g, string s, Font f, Color c, Rectangle r, TextFormatFlags extra)
        {
            if (string.IsNullOrEmpty(s) || r.Width <= 0) return;
            g.TextRenderingHint = TextRenderingHint.AntiAlias;
            using (var sf = TextFormat(extra, true))
            using (var br = new SolidBrush(c))
            {
                // Selbst kürzen: die Kürzung von GDI+ lässt rechts Platz frei; so füllt „…“ genau die Breite, die gemessen wurde
                sf.Trimming = StringTrimming.None;
                g.DrawString(Ellipsis(g, s, f, sf, r.Width), f, br, r, sf);
            }
        }

        /// Kürzt s mit „…“ auf höchstens w Pixel (Breite gemessen wie gezeichnet).
        static string Ellipsis(Graphics g, string s, Font f, StringFormat sf, int w)
        {
            if (Math.Ceiling(g.MeasureString(s, f, 100000, sf).Width) <= w) return s;
            int lo = 0, hi = s.Length - 1;   // größte Länge, deren Anfang samt „…“ noch passt
            while (lo < hi)
            {
                int mid = (lo + hi + 1) / 2;
                if (Math.Ceiling(g.MeasureString(s.Substring(0, mid).TrimEnd() + "\u2026", f, 100000, sf).Width) <= w) lo = mid; else hi = mid - 1;
            }
            return s.Substring(0, lo).TrimEnd() + "\u2026";
        }

        static int TextW(Graphics g, string s, Font f)
        {
            if (string.IsNullOrEmpty(s)) return 0;
            g.TextRenderingHint = TextRenderingHint.AntiAlias;
            using (var sf = TextFormat(TextFormatFlags.Left, true)) return (int)Math.Ceiling(g.MeasureString(s, f, 100000, sf).Width);
        }

        static int Wrapped(Graphics g, bool draw, string s, Font f, Color c, int x, int y, int w, int maxLines)
        {
            if (string.IsNullOrEmpty(s) || w <= 0) return 0;
            g.TextRenderingHint = TextRenderingHint.AntiAlias;
            using (var sf = TextFormat(TextFormatFlags.Left, false))
            {
                int h = (int)Math.Ceiling(g.MeasureString(s, f, w, sf).Height);
                h = Math.Min(h, f.Height * maxLines);
                if (draw) using (var br = new SolidBrush(c)) g.DrawString(s, f, br, new Rectangle(x, y, w, h), sf);
                return h;
            }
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
            fachGekuerzt = false;
            lessonsSkipped = 0;
            droppedErrors.Clear();
            pendingExtra = 0;
            listEnd = false;
            var sc = screen;
            listMode = sc.ListMode;
            bool klein = Karte == Karten.Klein;   // kleine Karte im Board: knappere Abstände oben und unten, der Platz gehört dem Inhalt
            int W = width, pad = S(12), y = S(klein ? 4 : 10);
            int inner = W - 2 * pad;

            // ---- Kopf
            Image orn = Decor(sc.Ornament);
            int ornSize = orn != null ? S(40) : 0;
            int ornTop = S(5), ornBottom = orn != null ? ornTop + ornSize + S(2) : 0;
            int ornEdge = orn != null ? W - pad - ornSize - S(4) : W - pad;
            if (draw && orn != null)
            {
                g.InterpolationMode = InterpolationMode.HighQualityBicubic;
                g.DrawImage(orn, new Rectangle(W - pad - ornSize + S(4), ornTop, ornSize, ornSize));
            }

            // Ohne Titel und ohne Datum (kleine Karte im Board, Karten.Reduziere): kein Kopf, damit der Platz dem Inhalt bleibt.
            bool noTitle = sc.Title.Length == 0 && sc.Right.Length == 0;
            // Ohne Titel (die Karte zeigt den Namen der Art im Rahmen von Windows), aber mit Kind: das Datum steht rechts in der Zeile des
            // Kindes statt in einer eigenen Zeile – das spart eine Zeile für den Inhalt.
            bool dateWithKid = sc.Title.Length == 0 && sc.Right.Length > 0 && sc.ShowKid && Karte != null;
            int titleH = fTitle.Height;
            if (!noTitle && !dateWithKid)
            {
                if (draw)
                {
                    int dw = TextW(g, sc.Right, fGruss);
                    DrawT(g, sc.Title, fTitle, C(sc.TitleVivid ? pal.Accent : pal.Ink), new Rectangle(pad, y, ornEdge - pad - dw - S(8), titleH), TextFormatFlags.Left);
                    DrawT(g, sc.Right, fGruss, C(pal.Muted), new Rectangle(ornEdge - dw, y + S(1), dw, titleH), TextFormatFlags.Right);
                }
                y += titleH + S(1);
            }

            // Kind (bei „alle“ mit mehreren Kindern: ◀ 1/2 ▶ zum Wechseln, auch per Mausrad)
            int rowH = fName.Height + S(3);
            if (sc.ShowKid)
            {
                int edge = y < ornBottom ? ornEdge : W - pad;
                // ◀ Name 1/2 ▶ (Gestaltung, Android): Pfeile in accent an den Rändern, Name in ink fett mit „1/2“ in muted dazwischen, zentriert
                int aw = sc.Switchable ? S(30) : 0;
                var rMid = new Rectangle(pad + aw, y, edge - pad - 2 * aw, rowH);
                // „1/2“ steht auch auf der Karte (mittel, groß), obwohl dort die Knöpfe der Karte wechseln und keine Pfeile im Bild stehen
                bool zaehlen = sc.Switchable || (sc.KidCount > 1 && Karte != null && !klein);
                string pos = zaehlen ? Texte.KopfKindNummer(sc.KidPos, sc.KidCount) : "";
                int dw = dateWithKid ? TextW(g, sc.Right, fGruss) : 0;
                if (dateWithKid) rMid = new Rectangle(pad, y, edge - pad - dw - S(8), rowH);
                int pw = TextW(g, pos, fSmall), gap = pw > 0 ? S(6) : 0;
                int nw = Math.Min(TextW(g, sc.KidName, fName), Math.Max(0, rMid.Width - pw - gap));
                int startX = dateWithKid ? rMid.X : rMid.X + Math.Max(0, (rMid.Width - (nw + gap + pw)) / 2);   // mit Datum links, sonst mittig
                if (dateWithKid && draw) DrawT(g, sc.Right, fGruss, C(pal.Muted), new Rectangle(edge - dw, y + S(1), dw, rowH), TextFormatFlags.Right);
                if (sc.Switchable)
                {
                    var rPrev = new Rectangle(pad, y, aw, rowH);
                    var rNext = new Rectangle(edge - aw, y, aw, rowH);
                    hits.Add(new Hit(rPrev, "kid", -1));
                    hits.Add(new Hit(rNext, "kid", 1));
                    hits.Add(new Hit(rMid, "kid", 1));
                    if (draw)
                    {
                        DrawT(g, Texte.SymbolKindZurueck, fArrow, C(pal.Accent), rPrev, TextFormatFlags.HorizontalCenter);
                        DrawT(g, Texte.SymbolKindWeiter, fArrow, C(pal.Accent), rNext, TextFormatFlags.HorizontalCenter);
                    }
                }
                if (draw && pw > 0) DrawT(g, pos, fSmall, C(pal.Muted), new Rectangle(startX + nw + gap, y, pw, rowH), TextFormatFlags.Left);
                if (draw) DrawT(g, sc.KidName, fName, C(pal.Ink), new Rectangle(startX, y, nw, rowH), TextFormatFlags.Left);
                y += rowH;
            }
            else if (sc.NamesLine.Length > 0)
            {
                int edge = y < ornBottom ? ornEdge : W - pad;
                if (draw) DrawT(g, sc.NamesLine, fDate, C(pal.Muted), new Rectangle(pad, y, edge - pad, rowH), TextFormatFlags.Left);
                y += rowH;
            }
            y = Math.Max(y, ornBottom);
            if (noTitle) { headerRect = new Rectangle(0, 0, W, y); y += S(klein ? 1 : 2); }
            else
            {
                headerRect = new Rectangle(0, 0, W, y + S(klein ? 2 : 4));
                y += S(klein ? 2 : 4);
                if (draw) using (var p = new Pen(C(pal.Line))) g.DrawLine(p, pad, y, W - pad, y);
                y += S(klein ? 3 : 6);
            }

            // ---- Inhalt
            if (sc.ListMode && sc.Blocks.Count > 0 && sc.Blocks[0].Heading.Length > 0) y = RenderList(g, draw, y, W, pad);
            else foreach (var b in sc.Blocks) y = RenderBlock(g, draw, b, y, W, pad);

            // ---- Fuß: Fehler der Zugänge und Stand
            y += S(2);
            foreach (string e in droppedErrors) y += Wrapped(g, draw, e, fSmall, C(pal.Cancel), pad, y, inner, 3) + S(2);
            if (!hideErrors) foreach (string e in sc.Errors) y += Wrapped(g, draw, e, fSmall, C(pal.Cancel), pad, y, inner, 3) + S(2);
            if (sc.Status.Length > 0)
            {
                if (draw) DrawT(g, sc.Status, fStand, C(pal.Muted), new Rectangle(pad, y, inner, fStand.Height), TextFormatFlags.Right);
                y += fStand.Height;
            }
            return y + S(klein ? 3 : 8);
        }

        /// Ein einzelner Abschnitt (Widget mit einem Bereich, Hinweis).
        int RenderBlock(Graphics g, bool draw, Block b, int y, int W, int pad)
        {
            int inner = W - 2 * pad;
            if (b.Lessons != null) y = RenderLessons(g, draw, b, y, W, pad, true);
            else if (b.Next != null) y = RenderNext(g, draw, b, y, W, pad);
            else if (b.Entries != null) y = RenderItems(g, draw, b.Entries, b.Empty, y, W, pad);
            else if (b.Empty.Length > 0) y = Note(g, draw, b.Empty, Tn(b.EmptyTone), y, pad, inner);
            if (b.Footer.Length > 0) y = Note(g, draw, b.Footer, Tn(Tone.Muted), y, pad, inner);
            if (b.Error.Length > 0) y += Wrapped(g, draw, b.Error, fSmall, C(pal.Cancel), pad, y, inner, 3) + S(2);
            return y;
        }

        // ------------------------------------------------------------ Stundenplan
        /// Der Block mit den Stunden von heute, bei dem die laufende Stunde nicht die erste ist (Block.Focus > 0), wo immer er
        /// steht; sonst null.
        Block FocusBlock()
        {
            foreach (var b in screen.Blocks) if (b.Lessons != null && b.Focus > 0) return b;
            return null;
        }

        /// Die Stunden eines Tages; mit more: danach „+ N weitere“, wenn bei fester Höhe welche wegfielen.
        int RenderLessons(Graphics g, bool draw, Block b, int y, int W, int pad, bool more)
        {
            // Bei knappem Platz fallen die früheren Stunden oben weg (Measure rechnet skipLessons, für den Block mit den Stunden):
            // sie zählen nicht als Einträge und nicht in „+ N weitere“.
            bool focusBlock = ReferenceEquals(b, FocusBlock());
            if (focusBlock && lessonsAt < 0) lessonsAt = entryHeights.Count;
            int skip = focusBlock ? Math.Min(skipLessons, b.Lessons.Count) : 0;
            lessonsSkipped += skip;
            if (Karte == Karten.Klein) kleinBeginn = KleinBeginnPasst(g, b, W, pad);
            for (int i = 0; i < b.Lessons.Count; i++)
            {
                if (i < skip) continue;
                var l = b.Lessons[i];
                if (TakeEntry(RowHeight(l))) y = Row(g, draw, l, b.Grid, y, W, pad);
            }
            return more ? MoreLine(g, draw, y, pad, W - 2 * pad) : y;
        }

        int RowHeight(LessonLine l)
        {
            if (l.Compact) return fSubject.Height + S(8);   // eine Zeile: Fach, ohne zweite Zeile
            return Math.Max(S(Gestalt.RowMinHeight), fSubject.Height + fSmall.Height + S(8));
        }

        // Kleine Karte „Stundenplan“ (auch am Sperrbildschirm), nach dem Vorbild von `planText` am iPhone (Lock.swift): je Zeile Nummer, Fach, Raum –
        // das Fach fehlt nie und steht ungekürzt. Entfall trägt ein Zeichen und das durchgestrichene Fach in Rot statt der Marke, eine Änderung
        // ihr Zeichen hinter dem Raum. Der Beginn steht nur, wenn er in jeder Zeile neben dem Fach Platz hat; lieber weniger Stunden als ohne Fach.
        const int KleinLuecke = 8;

        string KleinRaum(LessonLine l)
        {
            if (l.Strike) return "";
            return (l.Room + (l.Pill.Length > 0 ? (l.Room.Length > 0 ? " " : "") + Texte.SymbolAenderung : "")).Trim();
        }

        int KleinRaumBreite(Graphics g, LessonLine l) { return Math.Min(TextW(g, KleinRaum(l), fDate), S(60)); }

        bool KleinBeginnPasst(Graphics g, Block b, int W, int pad)
        {
            int x = pad + S(2) + (b.Grid ? S(18) : 0), right = W - pad;
            foreach (var l in b.Lessons)
            {
                if (l.Strike || l.Start.Length == 0) continue;
                int raum = KleinRaumBreite(g, l);
                int bedarf = x + TextW(g, l.Subject, fSubject) + S(KleinLuecke) + TextW(g, l.Start, fSmall) + (raum > 0 ? S(KleinLuecke) + raum : 0);
                if (bedarf > right) return false;
            }
            return true;
        }

        int RowKlein(Graphics g, bool draw, LessonLine l, bool grid, int y, int W, int pad, int h)
        {
            int roomW = KleinRaumBreite(g, l), colP = grid ? S(18) : 0;
            int x = pad + S(2), right = W - pad;
            int xs = x + colP + (l.Strike ? S(14) : 0);
            int end = right - (roomW > 0 ? roomW + S(KleinLuecke) : 0);
            int bw = kleinBeginn && !l.Strike && l.Start.Length > 0 ? TextW(g, l.Start, fSmall) : 0;
            if (bw > 0) end -= bw + S(KleinLuecke);
            if (TextW(g, l.Subject, fSubject) > end - xs) fachGekuerzt = true;
            if (!draw) return y + h;
            if (l.IsNow) FillRound(g, C(pal.Now), new Rectangle(pad - S(6), y, W - 2 * pad + S(12), h), S(Gestalt.RowRadius));
            if (l.Bar != Tone.None) FillRound(g, Tn(l.Bar), new Rectangle(pad - S(5), y + S(2), S(Gestalt.BarWidth), h - S(4)), S(Gestalt.BarRadius));
            Color fg = Tn(l.SubjectTone, l.Dim), muted = Tn(Tone.Muted, l.Dim);
            int ty = y + (h - fSubject.Height) / 2, l1 = fSubject.Height;
            if (grid) DrawT(g, l.Period, fPeriod, muted, new Rectangle(x, ty, colP, l1), TextFormatFlags.Left);
            if (l.Strike) DrawT(g, Texte.SymbolEntfall, SymbolFont(Texte.SymbolEntfall), Tn(Tone.Cancel), new Rectangle(x + colP, ty, S(14), l1), TextFormatFlags.Left);
            if (roomW > 0)
                DrawT(g, KleinRaum(l), fDate, l.RoomTone == Tone.Change || l.Pill.Length > 0 ? C(pal.Change) : muted, new Rectangle(right - roomW, ty, roomW, l1), TextFormatFlags.Right);
            if (bw > 0) DrawT(g, l.Start, fSmall, l.IsNow ? C(pal.Accent) : muted, new Rectangle(end + S(KleinLuecke), ty, bw, l1), TextFormatFlags.Right);
            DrawT(g, l.Subject, l.Strike ? fSubjectStrike : fSubject, fg, new Rectangle(xs, ty, end - xs, l1), TextFormatFlags.Left);
            return y + h;
        }

        /// Kompakte Stunde (Einstellung „Kompakt – eine Zeile je Stunde“): Balken | Nummer | von–bis | Fach … Marke | Raum.
        int RowCompact(Graphics g, bool draw, LessonLine l, bool grid, int y, int W, int pad)
        {
            int h = RowHeight(l);
            if (Karte == Karten.Klein) return RowKlein(g, draw, l, grid, y, W, pad, h);
            if (!draw) return y + h;
            if (l.IsNow) FillRound(g, C(pal.Now), new Rectangle(pad - S(6), y, W - 2 * pad + S(12), h), S(Gestalt.RowRadius));
            if (l.Bar != Tone.None) FillRound(g, Tn(l.Bar), new Rectangle(pad - S(5), y + S(2), S(Gestalt.BarWidth), h - S(4)), S(Gestalt.BarRadius));

            Color fg = Tn(l.SubjectTone, l.Dim), muted = Tn(Tone.Muted, l.Dim);
            int x = pad + S(2), ty = y + (h - fSubject.Height) / 2;
            int colP = grid ? S(30) : 0, colT = TextW(g, "00:00\u201300:00", fSmall) + S(10);
            if (grid) DrawT(g, l.Period, fPeriod, muted, new Rectangle(x, ty, colP, fSubject.Height), TextFormatFlags.Left);
            DrawT(g, l.Start, fSmall, l.IsNow ? C(pal.Accent) : muted, new Rectangle(x + colP, ty, colT, fSubject.Height), TextFormatFlags.Left);

            int xs = x + colP + colT, right = W - pad;
            int roomW = l.Room.Length == 0 ? 0 : Math.Min(TextW(g, l.Room, fDate), S(90));
            if (roomW > 0)
                DrawT(g, l.Room, fDate, l.RoomTone == Tone.Change ? C(pal.Change) : muted, new Rectangle(right - roomW, ty, roomW, fSubject.Height), TextFormatFlags.Right);
            int pillW = 0;
            if (l.Pill.Length > 0)
            {
                pillW = TextW(g, l.Pill, fPill) + 2 * S(Gestalt.PillPadding);
                int px = right - roomW - (roomW > 0 ? S(8) : 0) - pillW;
                var pr = new Rectangle(px, y + (h - fPill.Height - S(2)) / 2, pillW, fPill.Height + S(2));
                FillRound(g, Tn(l.PillTone), pr, pr.Height / 2);
                DrawT(g, l.Pill, fPill, C(pal.OnStatus), pr, TextFormatFlags.HorizontalCenter);
                pillW += S(6);
            }
            int subjectW = right - roomW - (roomW > 0 ? S(8) : 0) - pillW - xs;
            DrawT(g, l.Subject, l.Strike ? fSubjectStrike : fSubject, fg, new Rectangle(xs, ty, subjectW, fSubject.Height), TextFormatFlags.Left);
            return y + h;
        }

        int Row(Graphics g, bool draw, LessonLine l, bool grid, int y, int W, int pad)
        {
            if (l.Compact) return RowCompact(g, draw, l, grid, y, W, pad);
            int l1 = fSubject.Height, l2 = fSmall.Height;
            int h = RowHeight(l);
            if (!draw) return y + h;

            if (l.IsNow) FillRound(g, C(pal.Now), new Rectangle(pad - S(6), y, W - 2 * pad + S(12), h), S(Gestalt.RowRadius));
            if (l.Bar != Tone.None) FillRound(g, Tn(l.Bar), new Rectangle(pad - S(5), y + (h - S(Gestalt.BarHeight)) / 2, S(Gestalt.BarWidth), S(Gestalt.BarHeight)), S(Gestalt.BarRadius));

            Color fg = Tn(l.SubjectTone, l.Dim), muted = Tn(Tone.Muted, l.Dim);

            int x = pad + S(2), ty = y + (h - l1 - l2) / 2;
            int colP = grid ? S(30) : 0, colT = S(44);
            if (grid) DrawT(g, l.Period, fPeriod, muted, new Rectangle(x, ty, colP, l1), TextFormatFlags.Left);
            Color time = l.IsNow ? C(pal.Accent) : muted;
            DrawT(g, l.Start, fSmall, time, new Rectangle(x + colP, ty, colT, l1), TextFormatFlags.Left);
            DrawT(g, l.End, fSmall, time, new Rectangle(x + colP, ty + l1, colT, l2), TextFormatFlags.Left);

            int xs = x + colP + colT, right = W - pad;
            int roomW = Math.Min(TextW(g, l.Room, fDate), S(90));
            DrawT(g, l.Room, fDate, l.RoomTone == Tone.Change ? C(pal.Change) : muted, new Rectangle(right - roomW, ty, roomW, l1), TextFormatFlags.Right);
            DrawT(g, l.Subject, l.Strike ? fSubjectStrike : fSubject, fg, new Rectangle(xs, ty, right - roomW - S(8) - xs, l1), TextFormatFlags.Left);

            int pillW = 0;
            if (l.Pill.Length > 0)
            {
                // Marke: gefüllt in der Statusfarbe, Text in on-status, ganz runde Enden (tokens.json: pill, radius-pill)
                pillW = TextW(g, l.Pill, fPill) + 2 * S(Gestalt.PillPadding);   // 6 px Innenabstand seitlich
                var pr = new Rectangle(right - pillW, ty + l1 + (l2 - fPill.Height) / 2 - S(1), pillW, fPill.Height + S(2));
                FillRound(g, Tn(l.PillTone), pr, pr.Height / 2);
                DrawT(g, l.Pill, fPill, C(pal.OnStatus), pr, TextFormatFlags.HorizontalCenter);
            }
            DrawT(g, l.Detail, fSmall, l.DetailTone == Tone.Change ? C(pal.Change) : muted,
                  new Rectangle(xs, ty + l1, right - pillW - S(6) - xs, l2), TextFormatFlags.Left);
            return y + h;
        }

        // ------------------------------------------------------------ Nächste Stunde
        /// Zeilen der Zeit und Änderung unter dem Fach: 0 (keine), 1 (nebeneinander „bis 09:35 · ⇄ Raum 112 statt 105“) oder 2 (untereinander,
        /// wenn beides nicht in eine Zeile passt).
        int NextDetailLines(Graphics g, NextLine l, int width)
        {
            bool a = l.When.Length > 0, b = l.Change.Length > 0;
            if (!a && !b) return 0;
            return a && b && TextW(g, l.When + " \u00B7 " + l.Change, fSmall) > width ? 2 : 1;
        }

        /// „Nächste Stunde“: je Zeile [Balken] Jetzt/Pause/Dann/Danach | Fach Lehrkraft …… Raum, darunter Zeit und Änderung. Die laufende
        /// Stunde hat den Hintergrund `now`, Entfall ist durchgestrichen und rot, jede Änderung trägt ihr Zeichen und ihr Wort.
        int RenderNext(Graphics g, bool draw, Block b, int y, int W, int pad)
        {
            int inner = W - 2 * pad;
            if (b.NextHead.Length > 0)
            {
                int headH = fName.Height + S(6);
                pendingExtra = b.Next.Count > 0 ? headH : 0;   // allein (nichts steht an) gibt es keinen Eintrag, mit dem sie wegfällt
                if (draw) DrawT(g, b.NextHead, fName, C(pal.Ink), new Rectangle(pad + S(2), y + S(1), inner - S(2), fName.Height), TextFormatFlags.Left);
                y += headH;
            }
            if (Karte == Karten.Klein) return RenderNextKlein(g, draw, b, y, W, pad, inner);
            int x = pad + S(2), right = W - pad;
            int colL = 0;
            foreach (var l in b.Next) colL = Math.Max(colL, TextW(g, l.Label, fSmall));
            colL = Math.Min(colL + S(10), S(80));
            int xs = x + colL, l1 = fSubject.Height, l2 = fSmall.Height;
            foreach (var l in b.Next)
            {
                int lines = NextDetailLines(g, l, right - xs);
                int h = Math.Max(S(Gestalt.RowMinHeight), S(4) + l1 + lines * l2 + S(5));
                if (!TakeEntry(h)) continue;
                if (draw)
                {
                    if (l.IsNow) FillRound(g, C(pal.Now), new Rectangle(pad - S(6), y, W - 2 * pad + S(12), h), S(Gestalt.RowRadius));
                    if (l.Bar != Tone.None) FillRound(g, Tn(l.Bar), new Rectangle(pad - S(5), y + (h - S(Gestalt.BarHeight)) / 2, S(Gestalt.BarWidth), S(Gestalt.BarHeight)), S(Gestalt.BarRadius));
                    int ty = y + (h - l1 - lines * l2) / 2;
                    DrawT(g, l.Label, fSmall, Tn(l.LabelTone), new Rectangle(x, ty, colL, l1), TextFormatFlags.Left);
                    int roomW = l.Room.Length == 0 ? 0 : Math.Min(TextW(g, l.Room, fDate), S(90));
                    if (roomW > 0) DrawT(g, l.Room, fDate, Tn(l.RoomTone), new Rectangle(right - roomW, ty, roomW, l1), TextFormatFlags.Right);
                    int avail = right - roomW - (roomW > 0 ? S(8) : 0) - xs;
                    Font fs = l.Strike ? fSubjectStrike : fSubject;
                    int sw = Math.Min(TextW(g, l.Subject, fs), avail);
                    DrawT(g, l.Subject, fs, Tn(l.SubjectTone), new Rectangle(xs, ty, sw, l1), TextFormatFlags.Left);
                    if (l.Teacher.Length > 0 && avail - sw > S(20))   // die Lehrkraft gedämpft hinter dem Fach, wo Platz ist
                        DrawT(g, l.Teacher, fDate, Tn(Tone.Muted), new Rectangle(xs + sw + S(6), ty, avail - sw - S(6), l1), TextFormatFlags.Left);
                    int dy = ty + l1;
                    if (lines == 1 && l.When.Length > 0 && l.Change.Length > 0)
                    {
                        // Zeit und Änderung in einer Zeile: die Zeit gedämpft, die Änderung in ihrer Farbe
                        string head = l.When + " \u00B7 ";
                        int hw = TextW(g, head, fSmall);
                        DrawT(g, head, fSmall, Tn(Tone.Muted), new Rectangle(xs, dy, hw, l2), TextFormatFlags.Left);
                        DrawT(g, l.Change, fSmall, Tn(l.ChangeTone), new Rectangle(xs + hw, dy, right - xs - hw, l2), TextFormatFlags.Left);
                    }
                    else
                    {
                        if (l.When.Length > 0) { DrawT(g, l.When, fSmall, Tn(Tone.Muted), new Rectangle(xs, dy, right - xs, l2), TextFormatFlags.Left); dy += l2; }
                        if (l.Change.Length > 0) DrawT(g, l.Change, fSmall, Tn(l.ChangeTone), new Rectangle(xs, dy, right - xs, l2), TextFormatFlags.Left);
                    }
                }
                y += h;
            }
            pendingExtra = 0;
            return MoreLine(g, draw, y, pad, inner);
        }

        /// Kleine Karte „Nächste Stunde“ nach dem Vorbild von `nextSmall` am iPhone: Zeile 1 Fach (fett) und rechts der Raum, Zeile 2 Wort, Zeit in
        /// Kürze und Änderung („Jetzt · bis 10:35“, „Dann · ✗ Entfall“), ohne Lehrkraft und ohne die Zeile „3. Stunde, …“. Die Pause steht in einer
        /// Zeile („Pause bis 09:50“). Der Inhalt hat Vorrang vor der Fehlerzeile (Measure).
        int RenderNextKlein(Graphics g, bool draw, Block b, int y, int W, int pad, int inner)
        {
            int x = pad + S(2), right = W - pad, l1 = fSubject.Height, l2 = fSmall.Height;
            foreach (var l in b.Next)
            {
                int h = l.IsPause ? l1 + S(6) : l1 + l2 + S(6);   // knapp: zwei Zeilen und Abstand, damit Jetzt und Dann in die kleine Karte passen
                if (!TakeEntry(h)) continue;
                if (draw)
                {
                    if (l.IsNow) FillRound(g, C(pal.Now), new Rectangle(pad - S(6), y, W - 2 * pad + S(12), h), S(Gestalt.RowRadius));
                    if (l.Bar != Tone.None) FillRound(g, Tn(l.Bar), new Rectangle(pad - S(5), y + (h - S(Gestalt.BarHeight)) / 2, S(Gestalt.BarWidth), S(Gestalt.BarHeight)), S(Gestalt.BarRadius));
                    if (l.IsPause)
                    {
                        DrawT(g, l.Label + " " + l.Subject, fSubject, Tn(Tone.Muted), new Rectangle(x, y + (h - l1) / 2, right - x, l1), TextFormatFlags.Left);
                    }
                    else
                    {
                        int ty = y + (h - l1 - l2) / 2;
                        int roomW = l.Strike || l.Room.Length == 0 ? 0 : Math.Min(TextW(g, l.Room, fDate), S(90));
                        if (roomW > 0) DrawT(g, l.Room, fDate, Tn(l.RoomTone), new Rectangle(right - roomW, ty, roomW, l1), TextFormatFlags.Right);
                        DrawT(g, l.Subject, l.Strike ? fSubjectStrike : fSubject, Tn(l.SubjectTone), new Rectangle(x, ty, right - x - roomW - (roomW > 0 ? S(8) : 0), l1), TextFormatFlags.Left);
                        // Zeile 2: Wort und Zeit gedämpft, dahinter bei Entfall „✗ Entfall“ in cancel, sonst die Änderung in ihrer Farbe
                        int dy = ty + l1, cx = x;
                        var teile = new List<KeyValuePair<string, Color>>();
                        string kopf = l.Label + (l.WhenShort.Length > 0 ? " \u00B7 " + l.WhenShort : "");
                        teile.Add(new KeyValuePair<string, Color>(kopf, Tn(Tone.Muted)));
                        if (l.Strike && l.Room.Length > 0) teile.Add(new KeyValuePair<string, Color>(" \u00B7 " + l.Room, Tn(Tone.Cancel)));
                        else if (l.Change.Length > 0) teile.Add(new KeyValuePair<string, Color>(" \u00B7 " + l.Change, Tn(l.ChangeTone)));
                        foreach (var t in teile)
                        {
                            int tw = Math.Min(TextW(g, t.Key, fSmall), right - cx);
                            if (tw <= 0) break;
                            DrawT(g, t.Key, fSmall, t.Value, new Rectangle(cx, dy, tw, l2), TextFormatFlags.Left);
                            cx += tw;
                        }
                    }
                }
                y += h;
            }
            pendingExtra = 0;
            return MoreLine(g, draw, y, pad, inner);
        }

        // ------------------------------------------------------------ Listen
        /// Sammelwidget als Liste: die Bereiche untereinander, je mit Überschrift. Bei fester Höhe fällt die Überschrift mit
        /// ihrem ersten Eintrag weg; was fehlt, steht gezählt in „+ N weitere“ am Ende.
        int RenderList(Graphics g, bool draw, int y, int W, int pad)
        {
            int inner = W - 2 * pad;
            int headH = fSmallBold.Height + S(6);
            foreach (var b in screen.Blocks)
            {
                int n = b.Total;
                bool fits = n == 0 || entryLimit < 0 || entryHeights.Count < entryLimit;   // die Überschrift bleibt nur mit ihrem ersten Eintrag
                int before = entriesDropped;
                if (fits)
                {
                    if (draw) DrawT(g, b.Heading, fSmallBold, C(pal.Accent), new Rectangle(pad, y + S(4), inner, fSmallBold.Height), TextFormatFlags.Left);
                    y += headH;
                    if (n > 0) pendingExtra = headH;
                }
                if (b.Lessons != null) y = RenderLessons(g, draw, b, y, W, pad, false);
                else if (b.Entries != null) y = RenderItems(g, draw, b.Entries, b.Empty, y, W, pad);
                else if (b.Empty.Length > 0) y = Note(g, draw, b.Empty, Tn(b.EmptyTone), y, pad, inner);
                pendingExtra = 0;
                if (b.More > 0)
                {
                    if (!fits || entriesDropped > before) entriesDropped += b.More;   // „+ N weitere“ steht dann in der Zeile am Ende
                    else
                    {
                        if (draw) DrawT(g, Views.ListMoreText(b.More), fSmall, C(pal.Muted), new Rectangle(pad + S(2), y + S(2), inner - S(2), fSmall.Height), TextFormatFlags.Left);
                        y += MoreHeight();
                    }
                }
                if (b.Error.Length > 0)
                {
                    if (fits) y += Wrapped(g, draw, b.Error, fSmall, C(pal.Cancel), pad, y, inner, 3) + S(2);
                    else droppedErrors.Add(b.Error);
                }
            }
            listEnd = true;
            return MoreLine(g, draw, y, pad, inner);
        }

        /// Zwei Zeilen je Eintrag: [Markierung] links | Symbol Titel …… rechts / Detail (bis 2 Zeilen).
        int RenderItems(Graphics g, bool draw, List<Entry> items, string empty, int y, int W, int pad)
        {
            int inner = W - 2 * pad;
            if (items.Count == 0) return empty.Length > 0 ? Note(g, draw, empty, C(pal.Muted), y, pad, inner) : y;
            int x = pad + S(2), right = W - pad;
            int colL = 0, colS = 0;
            foreach (var it in items)
            {
                if (it.Stacked) continue;
                colL = Math.Max(colL, TextW(g, it.Left, fSmall));
                if (it.Symbol.Length > 0) colS = S(20);
            }
            if (colL > 0) colL = Math.Min(colL + S(8), S(80));
            int xs = x + colL + colS;
            int l1 = fEntry.Height;
            foreach (var it in items)
            {
                if (it.Stacked) { y = RenderStacked(g, draw, it, y, W, pad); continue; }
                int detailH = Wrapped(g, false, it.Detail, fSmall, C(pal.Muted), xs, 0, right - xs, 2);
                // Karte im Board: ein Eintrag ohne zweite Zeile ist nur eine Zeile hoch (wie die kompakte Stunde), sonst bleibt es bei der Mindesthöhe
                bool einzeilig = Karte != null && it.Detail.Length == 0;
                int h = einzeilig ? l1 + S(8) : Math.Max(S(Gestalt.RowMinHeight), S(4) + l1 + detailH + S(5));
                if (!TakeEntry(h)) continue;
                if (draw)
                {
                    if (it.Bar != Tone.None)
                    {
                        var bar = einzeilig ? new Rectangle(pad - S(5), y + S(2), S(Gestalt.BarWidth), h - S(4))
                                            : new Rectangle(pad - S(5), y + (h - S(Gestalt.BarHeight)) / 2, S(Gestalt.BarWidth), S(Gestalt.BarHeight));
                        FillRound(g, Tn(it.Bar), bar, S(Gestalt.BarRadius));
                    }
                    int ty = y + (h - l1 - detailH) / 2;
                    DrawT(g, it.Left, fSmall, Tn(it.LeftTone, it.Faded), new Rectangle(x, ty, colL, l1), TextFormatFlags.Left);
                    DrawT(g, it.Symbol, SymbolFont(it.Symbol), Tn(it.SymbolTone, it.Faded), new Rectangle(x + colL, ty, colS, l1), TextFormatFlags.Left);
                    int rw = Math.Min(TextW(g, it.Right, fSmall), S(110));
                    DrawT(g, it.Right, fSmall, Tn(it.RightTone, it.Faded), new Rectangle(right - rw, ty, rw, l1), TextFormatFlags.Right);
                    DrawT(g, it.Title, fEntry, Tn(it.TitleTone, it.Faded),
                          new Rectangle(xs, ty, right - rw - (rw > 0 ? S(6) : 0) - xs, l1), TextFormatFlags.Left);
                    Wrapped(g, true, it.Detail, fSmall, Tn(it.DetailTone, it.Faded), xs, ty + l1, right - xs, 2);
                }
                y += h;
            }
            return MoreLine(g, draw, y, pad, inner);
        }

        /// Drei Zeilen untereinander (kleine Karte „Tests“, am iPhone Lock.exams): der Tag, das Fach ungekürzt, die Art, wenn Platz ist.
        int RenderStacked(Graphics g, bool draw, Entry it, int y, int W, int pad)
        {
            int x = pad + S(2), right = W - pad;
            int lTag = fSmallBold.Height, lFach = fEntry.Height, lArt = it.Detail.Length > 0 && !ohneArt ? fSmall.Height : 0;
            int h = lTag + lFach + lArt + S(8);
            if (TextW(g, it.Title, fEntry) > right - x) fachGekuerzt = true;
            if (!TakeEntry(h)) return y;
            if (draw)
            {
                if (it.Bar != Tone.None) FillRound(g, Tn(it.Bar), new Rectangle(pad - S(5), y + S(2), S(Gestalt.BarWidth), h - S(4)), S(Gestalt.BarRadius));
                int ty = y + S(4);
                DrawT(g, it.Left, fSmallBold, Tn(it.LeftTone, it.Faded), new Rectangle(x, ty, right - x, lTag), TextFormatFlags.Left);
                DrawT(g, it.Title, fEntry, Tn(it.TitleTone, it.Faded), new Rectangle(x, ty + lTag, right - x, lFach), TextFormatFlags.Left);
                if (lArt > 0) DrawT(g, it.Detail, fSmall, Tn(it.DetailTone, it.Faded), new Rectangle(x, ty + lTag + lFach, right - x, lArt), TextFormatFlags.Left);
            }
            return y + h;
        }

        public void Dispose()
        {
            foreach (var f in new Font[] { fTitle, fGruss, fDate, fName, fSubject, fSubjectStrike, fEntry, fSmall, fSmallBold, fStand, fPeriod, fPill, fSymbol, fArrow })
                if (f != null) f.Dispose();
            foreach (var f in symbolFonts.Values) f.Dispose();
        }
    }
}
