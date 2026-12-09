// Stundenplan-Widget für Windows – Farben der Widgets aus docs/gestaltung/tokens.json (TD-21, RFB-32, RFB-39).
// Ohne System.Drawing (Farben als 0xRRGGBB); der Painter wandelt sie. Ein Test vergleicht jeden Wert mit tokens.json.
using System.Collections.Generic;

namespace StundenplanWidget
{
    /// Schriftgrößen (pt = px × 0,75, tokens.json type.groups „Widget“), Radien und Maße des Widgets. Ein Test vergleicht sie mit tokens.json.
    public static class Gestalt
    {
        public const float TitelPt = 13.5f, FachPt = 11.25f, EintragPt = 10.5f, TextPt = 10.5f, GrussPt = 9.75f, AbschnittPt = 9.75f, KleinPt = 9f, StandPt = 8.25f, PillPt = 7.5f;
        public const int BarWidth = 4, BarRadius = 2, BarHeight = 34, RowRadius = 10, WidgetRadius = 22, PillPadding = 6;
        /// Mindesthöhe einer Zeile: 4 px oben, der Balken, 4 px unten (space-2, Android row.xml/item.xml).
        public const int RowMinHeight = 42;
    }

    /// Die Farben eines Widgets: Grunddesign hell oder dunkel, bei Jahreszeit, Fest und Farbvorlage mit eigenem
    /// Hintergrund und Akzent (und, wo tokens.json es nennt, eigener Farbe der laufenden Stunde).
    public sealed class Palette
    {
        /// Marke (tokens.json: tinte, on-tinte, marker): in beiden Designs gleich, für das App-Symbol.
        public const int Tinte = 0x2B45D4, OnTinte = 0xFFFFFF, Marker = 0xFFE14A;

        public int Bg, Ink, Muted, Faded, Line, Accent, Now, Cancel, Change, Exam, OnStatus;

        // Grunddesign (color.tokens): hell und dunkel
        static readonly int[] Light = { 0xFBFAF6, 0x191C32, 0x596079, 0x868CA5, 0xE2E4EE, 0x2B45D4, 0xFFF2A8, 0xC42A22, 0xA35000, 0x7A3BDB, 0xFFFFFF };
        static readonly int[] Dark = { 0x151931, 0xECEEF8, 0xA2A8C6, 0x666C90, 0x2D3358, 0x8EA0FF, 0x403A1A, 0xFF7B72, 0xFFAE57, 0xC3A2FF, 0x151931 };

        // Hintergrund und Akzent je Design (seasonal.palettes, templates.palettes): dunkel bg, accent, now, hell bg, accent, now;
        // -1 = tokens.json nennt keine Farbe der laufenden Stunde, es gilt die des Grunddesigns
        static readonly Dictionary<string, int[]> Designs = new Dictionary<string, int[]>
        {
            { "standard", new int[] { 0x151931, 0x8EA0FF, -1, 0xFBFAF6, 0x2B45D4, -1 } },
            { "winter", new int[] { 0x122637, 0xDDF4FF, 0x283D4D, 0xE8F6FF, 0x0B628C, 0xD2E7F4 } },
            { "fruehling", new int[] { 0x132818, 0x8BE8A2, 0x203D27, 0xEDFAEF, 0x14743F, 0xD7EDDD } },
            { "sommer", new int[] { 0x2A2406, 0xFFDA45, 0x41380D, 0xFFF8D6, 0x875800, 0xF3E8C1 } },
            { "herbst", new int[] { 0x2C1D0A, 0xF5A443, 0x422C10, 0xFDF3E3, 0x96480A, 0xF3E2CD } },
            { "weihnachten", new int[] { 0x2A1B1F, 0xE9C46A, -1, 0xFBF6EC, 0xB22234, -1 } },
            { "chanukka", new int[] { 0x172036, 0xA8CCFF, -1, 0xF2F5FC, 0x1F4E9C, -1 } },
            { "ramadan", new int[] { 0x1A1D33, 0xE9C46A, -1, 0xF7F4EC, 0x866A1E, -1 } },
            { "zuckerfest", new int[] { 0x211D36, 0xF2C94C, -1, 0xFAF6FF, 0x7B3FB8, -1 } },
            { "geburtstag", new int[] { 0x2A1E2D, 0xFF8FAB, -1, 0xFFF4F7, 0xC2185B, -1 } },
            { "neujahr", new int[] { 0x14202E, 0x7FE0D2, -1, 0xF1F8F9, 0x0F766E, -1 } },
            { "weltraum", new int[] { 0x181140, 0xFFD45C, 0x362A44, 0xF5F2FF, 0x5B2FC0, 0xE6DEF9 } },
            { "ozean", new int[] { 0x0A2231, 0x4FD8E8, 0x133A49, 0xECFAFC, 0x006C7A, 0xD4ECEF } },
            { "dschungel", new int[] { 0x13230F, 0xA6E35A, 0x263C19, 0xF2F9E9, 0x3D6B12, 0xE0EBD4 } },
            { "einhorn", new int[] { 0x2A1433, 0xFF8EE0, 0x462449, 0xFFF1FA, 0xA8158A, 0xF6DBEF } },
            { "lava", new int[] { 0x29130F, 0xFF8A4C, 0x452217, 0xFFF3EC, 0xB23A00, 0xF7E1D4 } },
            { "goth", new int[] { 0x000000, 0xC9CED9, 0x1C1D1F, 0x000000, 0xC9CED9, 0x1C1D1F } },
        };

        /// Alle Designs mit eigener Palette (Schlüssel wie in tokens.json).
        public static IEnumerable<string> Keys { get { return Designs.Keys; } }

        /// Farben für ein Design (Schlüssel wie ThemeState.Key); ein unbekannter Schlüssel gilt als „standard“.
        public static Palette For(string key, bool dark)
        {
            int[] b = dark ? Dark : Light;
            var p = new Palette();
            p.Bg = b[0]; p.Ink = b[1]; p.Muted = b[2]; p.Faded = b[3]; p.Line = b[4]; p.Accent = b[5]; p.Now = b[6];
            p.Cancel = b[7]; p.Change = b[8]; p.Exam = b[9]; p.OnStatus = b[10];
            int[] d;
            if (Designs.TryGetValue(key ?? "", out d))
            {
                int o = dark ? 0 : 3;
                p.Bg = d[o]; p.Accent = d[o + 1];
                if (d[o + 2] >= 0) p.Now = d[o + 2];
            }
            return p;
        }

        /// Mischt a zum Anteil t (0 bis 1) in Richtung b, je Farbkanal.
        public static int Mix(int a, int b, float t)
        {
            return Channel(a, b, t, 16) << 16 | Channel(a, b, t, 8) << 8 | Channel(a, b, t, 0);
        }

        static int Channel(int a, int b, float t, int shift)
        {
            int ca = (a >> shift) & 0xFF, cb = (b >> shift) & 0xFF;
            return (int)(ca + (cb - ca) * t);
        }
    }
}
