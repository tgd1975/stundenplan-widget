// Anordnung der Widgets (Portierung von arrange() in linux/stundenplan.py) und Kürzen bei fester Höhe.
// Reine Rechnung ohne Fenster und ohne System.Drawing – damit sie sich testen lässt. Alle Maße in Pixeln.
using System;
using System.Collections.Generic;

namespace StundenplanWidget
{
    /// Ein Rechteck (oder nur Größe bzw. nur Ort) in Pixeln.
    public struct Box
    {
        public int X, Y, W, H;
        public Box(int x, int y, int w, int h) { X = x; Y = y; W = w; H = h; }
        public Box(int w, int h) { X = 0; Y = 0; W = w; H = h; }
        public int Right { get { return X + W; } }
        public int Bottom { get { return Y + H; } }
        /// Überlappen sich die beiden Rechtecke (bloßes Berühren zählt nicht)?
        public bool Overlaps(Box o) { return X < o.Right && o.X < Right && Y < o.Bottom && o.Y < Bottom; }
        public Box Grow(int by) { return new Box(X - by, Y - by, W + 2 * by, H + 2 * by); }
    }

    public static class Arranger
    {
        /// Sichtbarer Abstand zwischen zwei Widgets und Abstand zum Rand des Arbeitsbereichs (gleich groß) bei 100 %; auf einem Bildschirm
        /// mit anderem Maßstab `Groesse.Scaled(Arranger.Edge, Maßstab)` (und nicht noch einmal mit der Größe des Widgets).
        public const int Gap = 24, Edge = 24;

        public static readonly string[] Layouts = { "frei", "zeile", "spalte", "block" };
        /// Gespeicherte Werte von layoutSide (in config.txt) – nicht die angezeigten Texte (Texte.Seite*), die sich ändern dürfen.
        // texte-ausnahme-anfang: gespeicherte Schlüssel in config.txt, keine Anzeige
        public const string SideRight = "rechts", SideLeft = "links", SideMiddle = "mitte";
        // texte-ausnahme-ende
        public static readonly string[] Sides = { SideRight, SideLeft, SideMiddle };

        public static string LayoutTitle(string layout)
        {
            switch (layout)
            {
                case "zeile": return Texte.AnordnungZeile;
                case "spalte": return Texte.AnordnungSpalte;
                case "block": return Texte.AnordnungBlock;
            }
            return Texte.AnordnungFrei;
        }

        public static string SideTitle(string side)
        {
            return side == SideLeft ? Texte.SeiteLinks : side == SideMiddle ? Texte.SeiteMitte : Texte.SeiteRechts;
        }

        /// Position (X, Y; Größe wie gegeben) jedes Widgets in der Reihenfolge der Liste; null bei „frei“.
        /// sizes: Breite und Höhe (W, H) der Widgets; wa: Arbeitsbereich des Bildschirms.
        /// Zeile: nebeneinander, passt eine nicht in die Breite des Arbeitsbereichs, bricht sie um.
        /// Spalte: untereinander, passt eine nicht in die Höhe, beginnt rechts bzw. links davon eine neue Spalte.
        /// Block: Raster mit der gewählten Spaltenzahl, höchstens so vielen, wie in die Breite passen. Rechts beginnt am rechten Rand und wächst nach links,
        /// links am linken Rand nach rechts, mittig steht die Gruppe in der Mitte (das erste Widget links).
        public static List<Box> Arrange(string layout, string side, int columns, List<Box> sizes, Box wa, int gap, int edge)
        {
            int n = sizes.Count;
            if (layout != "zeile" && layout != "spalte" && layout != "block") return null;
            var result = new List<Box>();
            if (n == 0) return result;
            var xs = new int[n];
            var ys = new int[n];
            if (layout == "spalte")
            {
                int x = 0, y = 0, colW = 0;
                for (int i = 0; i < n; i++)
                {
                    if (y > 0 && edge + y + sizes[i].H > wa.H - edge) { x += colW + gap; y = 0; colW = 0; }
                    xs[i] = x; ys[i] = y;
                    y += sizes[i].H + gap;
                    colW = Math.Max(colW, sizes[i].W);
                }
            }
            else
            {
                int cols = layout == "zeile" ? n : Math.Max(1, columns);
                int widest = 0;
                foreach (var s in sizes) widest = Math.Max(widest, s.W);
                cols = Math.Max(1, Math.Min(cols, (wa.W - 2 * edge + gap) / (widest + gap)));   // Zeile und Block brechen um
                int used = Math.Min(cols, n);
                var colWidth = new int[used];
                for (int c = 0; c < used; c++)
                    for (int i = c; i < n; i += cols) colWidth[c] = Math.Max(colWidth[c], sizes[i].W);
                int rows = (n + cols - 1) / cols;
                var rowHeight = new int[rows];
                for (int i = 0; i < n; i++) rowHeight[i / cols] = Math.Max(rowHeight[i / cols], sizes[i].H);
                for (int i = 0; i < n; i++)
                {
                    int r = i / cols, c = i % cols, x = gap * c, y = gap * r;
                    for (int k = 0; k < c; k++) x += colWidth[k];
                    for (int k = 0; k < r; k++) y += rowHeight[k];
                    xs[i] = x; ys[i] = y;
                }
            }
            int total = 0;
            for (int i = 0; i < n; i++) total = Math.Max(total, xs[i] + sizes[i].W);
            for (int i = 0; i < n; i++)
            {
                int left = side == SideLeft ? wa.X + edge + xs[i]
                         : side == SideMiddle ? wa.X + Bildschirme.FloorDiv(wa.W - total, 2) + xs[i]   // abgerundet, auch wenn die Gruppe breiter ist als der Bereich
                         : wa.Right - edge - xs[i] - sizes[i].W;
                result.Add(new Box(left, wa.Y + edge + ys[i], sizes[i].W, sizes[i].H));
            }
            return result;
        }

        /// Erster freier Platz für ein neues Widget in seiner echten Größe (size.W, size.H): oben von rechts nach
        /// links, dann unter vorhandenen Widgets; mindestens gap Abstand zu jedem. Passt nichts, versetzt gestapelt.
        public static Box FreeSpot(Box wa, int edge, int gap, int step, Box size, List<Box> taken)
        {
            var rows = new List<int>();
            rows.Add(wa.Y + edge);
            foreach (var t in taken) rows.Add(t.Bottom + gap);
            rows.Sort();
            var cols = new List<int>();
            for (int x = wa.Right - edge - size.W; x >= wa.X; x -= Math.Max(1, step)) cols.Add(x);
            foreach (var t in taken)
            {
                int flush = t.X - gap - size.W;   // bündig links neben einem vorhandenen Widget
                if (flush >= wa.X && !cols.Contains(flush)) cols.Add(flush);
            }
            cols.Sort();
            cols.Reverse();
            foreach (int y in rows)
            {
                if (y + size.H > wa.Bottom) break;
                foreach (int x in cols)
                {
                    var r = new Box(x, y, size.W, size.H);
                    bool free = true;
                    foreach (var t in taken)
                        if (t.Grow(gap).Overlaps(r)) { free = false; break; }
                    if (free) return r;
                }
            }
            int off = taken.Count * gap;
            return new Box(Math.Max(wa.X, wa.Right - edge - size.W - off), Math.Max(wa.Y, wa.Y + edge + off), size.W, size.H);
        }
    }

    public static class Fit
    {
        /// Bei fester Höhe: wie viele ganze Einträge bleiben. Passt alles hinein, alle (und kein Hinweis);
        /// sonst so viele, dass dazu noch die Zeile „+ N weitere“ (moreHeight) hineinpasst, mindestens null.
        /// fixedPart: alles außer den Einträgen (Kopf, Fehler, Stand).
        public static int KeepCount(int[] entryHeights, int fixedPart, int moreHeight, int maxHeight)
        {
            int sum = 0;
            foreach (int h in entryHeights) sum += h;
            if (fixedPart + sum <= maxHeight) return entryHeights.Length;
            int keep = 0, used = fixedPart + moreHeight;
            while (keep < entryHeights.Length && used + entryHeights[keep] <= maxHeight)
            {
                used += entryHeights[keep];
                keep++;
            }
            return keep;
        }

        /// Laufende Stunde oben (Timetable.FirstVisible): so viele frühere Stunden oben weglassen, wie nötig sind, damit der Rest
        /// hineinpasst – höchstens bis zur laufenden (focus) und nie alle. Die Stunden sind `count` aufeinanderfolgende Einträge ab
        /// Nummer `at` (davor können Einträge anderer Bereiche stehen). Gibt die Zahl der weggelassenen Stunden zurück; keep ist
        /// danach die Zahl der Einträge, die bleiben (die weggelassenen zählen nicht mehr mit, auch nicht in „+ N weitere“).
        public static int SkipTop(int[] entryHeights, int at, int count, int focus, int fixedPart, int moreHeight, int maxHeight, out int keep)
        {
            keep = KeepCount(entryHeights, fixedPart, moreHeight, maxHeight);
            int skip = 0;
            for (int s = 1; focus > 0 && at >= 0 && s <= focus && keep < entryHeights.Length - skip && s < count; s++)
            {
                var rest = new int[entryHeights.Length - s];
                Array.Copy(entryHeights, 0, rest, 0, at);
                Array.Copy(entryHeights, at + s, rest, at, entryHeights.Length - at - s);
                skip = s;
                keep = KeepCount(rest, fixedPart, moreHeight, maxHeight);
            }
            return skip;
        }

    }
}
