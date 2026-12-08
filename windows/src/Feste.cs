// Stundenplan-Widget für Windows – Design „Jahreszeiten & Feste“ (Portierung von linux/feste.py).
// Bestimmt für einen Zeitpunkt das aktive Design: Geburtstag, Zuckerfest, Weihnachten, Chanukka,
// Ramadan, Weihnachtszeit oder die Jahreszeit. Regeln: docs/DESIGN.md.
//
// Kalender:
// - Chanukka: 25. Kislew im jüdischen Kalender, acht Tage (exakt nach Dershowitz/Reingold,
//   "Calendrical Calculations").
// - Ramadan/Zuckerfest: arithmetischer islamischer Kalender; der tatsächliche Beginn hängt von der
//   Mondsichtung ab (±1–2 Tage) → einstellbare Verschiebung (IslamicOffset).
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Globalization;

namespace StundenplanWidget
{
    public class ThemeState
    {
        public string Key = "standard";   // Schlüssel aus Feste.Palettes
        public string Ornament = "";      // Bildname (decor.<name>.png), "" = keins
        public int Candles;               // Chanukka: Zahl der Lichter (1–8)

        public ThemeState(string key, string ornament, int candles)
        {
            Key = key; Ornament = ornament ?? ""; Candles = candles;
        }
        public ThemeState(string key) : this(key, "", 0) { }

        /// Hintergrund und Akzentfarbe für das Grunddesign (dunkel/hell).
        public Color Bg(bool dark) { return Feste.PaletteColor(Key, dark, 0); }
        public Color Accent(bool dark) { return Feste.PaletteColor(Key, dark, 1); }
    }

    public class ThemeSettings
    {
        public string Theme = "standard";                     // eines aus Feste.Designs
        public string Festival = "";                          // "" oder eines aus Feste.Festivals
        public int IslamicOffset;                             // −2 … +2 Tage
        public ThemeSettings() { }
        public ThemeSettings(string theme, string festival = "")
        {
            Theme = theme;
            Festival = festival ?? "";
        }
    }

    public static class Feste
    {
        /// Wählbare Feste – höchstens eines. "ramadan" umfasst Ramadan und Zuckerfest.
        public static readonly string[] Festivals = { "weihnachten", "chanukka", "ramadan" };

        /// Auswahl älterer Versionen (Liste, mehrere Feste) → ein Fest: das erste der Liste,
        /// "zuckerfest" zählt als "ramadan".
        public static string FestivalFromList(IEnumerable<string> old)
        {
            if (old == null) return "";
            foreach (string raw in old)
            {
                string f = (raw ?? "").Trim();
                if (f == "zuckerfest") f = "ramadan";
                if (Array.IndexOf(Festivals, f) >= 0) return f;
            }
            return "";
        }

        public static string FestivalName(string f)
        {
            switch (f)
            {
                case "weihnachten": return Texte.FestWeihnachten;
                case "chanukka": return Texte.FestChanukka;
                case "ramadan": return Texte.FestRamadan;
            }
            return f;
        }

        // Bilder an den Tagen zwischen den Adventsonntagen, der Reihe nach ab dem 1. Advent (wie ADVENT_MOTIVE in feste.py).
        static readonly string[] AdventMotive = {
            "tanne", "schneemann", "geschenk", "glocke", "kerze", "vanillekipferl", "strohstern", "kugel", "schlitten",
            "bratapfel", "faeustlinge" };

        // Bilder im Ramadan, der Reihe nach ab dem 1. Ramadan (Tag 1 = Index 0), danach wieder von vorn (wie RAMADAN_MOTIVE in feste.py).
        public static readonly string[] RamadanMotive = {
            "ramadan", "ramadan_laterne", "ramadan_datteln", "ramadan_kalender", "ramadan_girlande", "ramadan_kekse",
            "ramadan_fenster", "ramadan_pide", "ramadan_vollmond", "ramadan_tee", "ramadan_suppe", "ramadan_kaffee",
            "ramadan_laternen", "ramadan_sterne", "ramadan_lokum" };

        // Bilder am 1., 2. und 3. Schawwal (wie ZUCKERFEST_MOTIVE in feste.py).
        public static readonly string[] ZuckerfestMotive = { "zuckerfest", "zuckerfest_suesses", "zuckerfest_geschenk" };

        public static readonly string[] Ornaments = {
            "winter", "fruehling", "sommer", "herbst", "weihnachten", "ramadan", "zuckerfest", "geburtstag", "neujahr",
            "ramadan_laterne", "ramadan_datteln", "ramadan_kalender", "ramadan_girlande", "ramadan_kekse", "ramadan_fenster",
            "ramadan_pide", "ramadan_vollmond", "ramadan_tee", "ramadan_suppe", "ramadan_kaffee", "ramadan_laternen",
            "ramadan_sterne", "ramadan_lokum", "zuckerfest_suesses", "zuckerfest_geschenk",
            "advent1", "advent2", "advent3", "advent4", "krippe", "engel", "stern", "stiefel",
            "tanne", "schneemann", "geschenk", "glocke", "kerze", "vanillekipferl", "strohstern", "kugel", "schlitten",
            "bratapfel", "faeustlinge",
            "chanukka1", "chanukka2", "chanukka3", "chanukka4", "chanukka5", "chanukka6", "chanukka7", "chanukka8" };

        // Farbvorlagen: feste Farben ohne Schmuckbild, wählbar statt "standard" oder "saisonal".
        public static readonly string[] ColorThemes = { "weltraum", "ozean", "dschungel", "einhorn", "lava", "goth" };
        public static readonly string[] ColorThemeNames = { Texte.DesignWeltraum, Texte.DesignOzean, Texte.DesignDschungel, Texte.DesignEinhorn, Texte.DesignLava, Texte.DesignGoth };
        public static readonly string[] Designs = { "standard", "saisonal", "weltraum", "ozean", "dschungel", "einhorn", "lava", "goth" };

        public static bool IsAlwaysDark(string key) { return key == "goth"; }

        public static bool IsColorTheme(string key) { return Array.IndexOf(ColorThemes, key) >= 0; }
        public static readonly string[] Seasons = { "winter", "fruehling", "sommer", "herbst" };
        // Farbvorlagen und Jahreszeiten färben auch den Titel; Feste nur Akzent und Schmuck.
        public static bool IsVivid(string key) { return IsColorTheme(key) || Array.IndexOf(Seasons, key) >= 0; }

        // Farben je Design: Hintergrund und Akzent, dunkel und hell (wie PALETTES in feste.py).
        // Textfarben bleiben die des Grunddesigns (Lesbarkeit).
        static readonly Dictionary<string, string[]> Palettes = new Dictionary<string, string[]>
        {
            { "standard",    new[] { "20242E", "5CA0FF", "FCFCFE", "1A73E8" } },
            { "winter",      new[] { "122637", "DDF4FF", "E8F6FF", "0B628C" } },
            { "fruehling",   new[] { "132818", "8BE8A2", "EDFAEF", "14743F" } },
            { "sommer",      new[] { "2A2406", "FFDA45", "FFF8D6", "875800" } },
            { "herbst",      new[] { "2C1D0A", "F5A443", "FDF3E3", "96480A" } },
            { "weihnachten", new[] { "2A1B1F", "E9C46A", "FBF6EC", "B22234" } },
            { "chanukka",    new[] { "172036", "A8CCFF", "F2F5FC", "1F4E9C" } },
            { "ramadan",     new[] { "1A1D33", "E9C46A", "F7F4EC", "866A1E" } },
            { "zuckerfest",  new[] { "211D36", "F2C94C", "FAF6FF", "7B3FB8" } },
            { "geburtstag",  new[] { "2A1E2D", "FF8FAB", "FFF4F7", "C2185B" } },
            { "neujahr",     new[] { "14202E", "7FE0D2", "F1F8F9", "0F766E" } },
            { "weltraum",    new[] { "181140", "FFD45C", "F5F2FF", "5B2FC0" } },
            { "ozean",       new[] { "0A2231", "4FD8E8", "ECFAFC", "006C7A" } },
            { "dschungel",   new[] { "13230F", "A6E35A", "F2F9E9", "3D6B12" } },
            { "einhorn",     new[] { "2A1433", "FF8EE0", "FFF1FA", "A8158A" } },
            { "lava",        new[] { "29130F", "FF8A4C", "FFF3EC", "B23A00" } },
            { "goth",       new[] { "000000", "C9CED9", "000000", "C9CED9" } },
        };

        public static Color PaletteColor(string key, bool dark, int which)
        {
            string[] p;
            if (!Palettes.TryGetValue(key ?? "", out p)) p = Palettes["standard"];
            string hex = p[(dark ? 0 : 2) + which];
            return Color.FromArgb(int.Parse(hex.Substring(0, 2), NumberStyles.HexNumber),
                                  int.Parse(hex.Substring(2, 2), NumberStyles.HexNumber),
                                  int.Parse(hex.Substring(4, 2), NumberStyles.HexNumber));
        }

        // ------------------------------------------------------------ Hilfen
        /// Ganzzahlige Division mit Abrundung (wie // in Python).
        static long FloorDiv(long a, long b) { long q = a / b; return (a % b != 0 && ((a < 0) != (b < 0))) ? q - 1 : q; }
        static long FloorMod(long a, long b) { return a - b * FloorDiv(a, b); }
        static DateTime FromOrdinal(long rd) { return new DateTime(1, 1, 1).AddDays(rd - 1); }

        // ------------------------------------------------------------ Jüdischer Kalender
        const long HebrewEpoch = -1373427;   // R.D. des 1. Tischri 1 (= 7. Oktober 3761 v. Chr., julianisch)

        static long HebrewElapsedDays(long y)
        {
            long months = FloorDiv(235 * y - 234, 19);
            long parts = 12084 + 13753 * months;
            long days = 29 * months + FloorDiv(parts, 25920);
            return FloorMod(3 * (days + 1), 7) < 3 ? days + 1 : days;
        }

        static long HebrewNewYear(long y)
        {
            long ny0 = HebrewElapsedDays(y - 1), ny1 = HebrewElapsedDays(y), ny2 = HebrewElapsedDays(y + 1);
            long correction = ny2 - ny1 == 356 ? 2 : ny1 - ny0 == 382 ? 1 : 0;
            return HebrewEpoch + ny1 + correction;
        }

        static long HebrewYearDays(long y) { return HebrewNewYear(y + 1) - HebrewNewYear(y); }

        /// Erster Tag (25. Kislew) des Chanukka-Fests, das im Dezember (bzw. Ende November)
        /// des angegebenen Jahres liegt. Die erste Kerze brennt am Abend davor.
        public static DateTime HanukkahFirstDay(int gregYear)
        {
            long y = gregYear + 3761;   // jüdisches Jahr, das im Herbst dieses Jahres beginnt
            long length = HebrewYearDays(y);
            long marheshvan = length == 355 || length == 385 ? 30 : 29;
            // 1. Tischri + 30 Tage Tischri + Marcheschwan + 24 Tage = 25. Kislew
            return FromOrdinal(HebrewNewYear(y) + 30 + marheshvan + 24);
        }

        // ------------------------------------------------------------ Islamischer Kalender
        const long IslamicEpoch = 227015;    // R.D. des 1. Muharram 1 (16. Juli 622, julianisch)

        public static DateTime IslamicToDate(int year, int month, int day)
        {
            long rd = day + 29 * (month - 1) + FloorDiv(6 * month - 1, 11) + (long)(year - 1) * 354 + FloorDiv(3 + 11L * year, 30)
                      + IslamicEpoch - 1;
            return FromOrdinal(rd);
        }

        static List<int> IslamicYearsAround(int gregYear)
        {
            int approx = (int)((gregYear - 622) * 33 / 32.0) + 1;
            var list = new List<int>();
            for (int y = approx - 2; y < approx + 2; y++) list.Add(y);   // ein Jahr kann zwei Ramadan-Monate berühren
            return list;
        }

        /// (1. Ramadan, letzter Ramadan-Tag) für alle Ramadan-Monate, die dieses Jahr berühren.
        public static List<DateTime[]> RamadanRanges(int gregYear, int offset)
        {
            var list = new List<DateTime[]>();
            foreach (int iy in IslamicYearsAround(gregYear))
            {
                DateTime start = IslamicToDate(iy, 9, 1).AddDays(offset);
                DateTime end = IslamicToDate(iy, 10, 1).AddDays(offset - 1);
                if (start.Year == gregYear || end.Year == gregYear) list.Add(new DateTime[] { start, end });
            }
            return list;
        }

        /// Erster Tag des Zuckerfests (1. Schawwal) – gefeiert werden meist drei Tage.
        public static List<DateTime> EidAlFitrDays(int gregYear, int offset)
        {
            var list = new List<DateTime>();
            foreach (int iy in IslamicYearsAround(gregYear))
            {
                DateTime d = IslamicToDate(iy, 10, 1).AddDays(offset);
                if (d.Year == gregYear) list.Add(d);
            }
            return list;
        }

        // ------------------------------------------------------------ Christliche Zeiten
        /// n-ter Advent (1–4): der 4. Advent ist der Sonntag vor dem 25. Dezember.
        public static DateTime AdventSunday(int year, int n)
        {
            var xmas = new DateTime(year, 12, 25);
            int back = (int)xmas.DayOfWeek;   // Python: (weekday() + 1) % 7
            if (back == 0) back = 7;
            return xmas.AddDays(-back).AddDays(-7 * (4 - n));
        }

        /// Meteorologische Jahreszeit (Nordhalbkugel).
        public static string Season(DateTime d)
        {
            int m = d.Month;
            if (m == 12 || m <= 2) return "winter";
            if (m <= 5) return "fruehling";
            if (m <= 8) return "sommer";
            return "herbst";
        }

        // ------------------------------------------------------------ Geburtstage
        /// "14.03." / "14.3" / "14.03.2014" → true mit Tag, Monat, Jahr (oder 0).
        public static bool ParseBirthday(string s, out int day, out int month, out int year)
        {
            day = month = year = 0;
            var parts = new List<string>();
            foreach (string p in (s ?? "").Trim().Replace("-", ".").Split('.')) if (p.Length > 0) parts.Add(p);
            if (parts.Count < 2) return false;
            int d, m, y = 0;
            if (!int.TryParse(parts[0], NumberStyles.Integer, CultureInfo.InvariantCulture, out d)) return false;
            if (!int.TryParse(parts[1], NumberStyles.Integer, CultureInfo.InvariantCulture, out m)) return false;
            if (parts.Count > 2 && !int.TryParse(parts[2], NumberStyles.Integer, CultureInfo.InvariantCulture, out y)) return false;
            if (m < 1 || m > 12 || d < 1 || d > DateTime.DaysInMonth(2000, m)) return false;   // 29.02. erlaubt
            day = d; month = m; year = y;
            return true;
        }

        public static bool IsBirthdayValid(string s) { int d, m, y; return ParseBirthday(s, out d, out m, out y); }

        /// Namen der Kinder mit Geburtstag am Tag d. Am 28.02. feiern 29.02.-Kinder
        /// in Nicht-Schaltjahren mit. birthdays: Paare aus Name und Angabe.
        public static List<string> BirthdayToday(List<KeyValuePair<string, string>> birthdays, DateTime d)
        {
            var list = new List<string>();
            foreach (var b in birthdays)
            {
                int day, month, year;
                if (!ParseBirthday(b.Value, out day, out month, out year)) continue;
                bool hit = d.Day == day && d.Month == month;
                if (day == 29 && month == 2 && !DateTime.IsLeapYear(d.Year)) hit = d.Day == 28 && d.Month == 2;
                if (hit) list.Add(b.Key);
            }
            return list;
        }

        // ------------------------------------------------------------ Aktives Design
        /// Geburtstag > Silvester und Neujahr > gewähltes Fest > gewähltes Design. Feste gelten zu jedem Design.
        public static ThemeState ThemeFor(DateTime now, ThemeSettings settings, List<KeyValuePair<string, string>> birthdays)
        {
            if (settings == null) return new ThemeState("standard");
            DateTime d = now.Date;
            string fest = settings.Festival ?? "";

            if (BirthdayToday(birthdays ?? new List<KeyValuePair<string, string>>(), d).Count > 0)
                return new ThemeState("geburtstag", "geburtstag", 0);

            if ((d.Month == 12 && d.Day == 31) || (d.Month == 1 && d.Day == 1))   // Silvester und Neujahr: unabhängig vom Fest
                return new ThemeState("neujahr", "neujahr", 0);

            if (fest == "weihnachten")
            {
                DateTime ersterAdvent = AdventSunday(d.Year, 1);
                if (d >= ersterAdvent && d < new DateTime(d.Year, 12, 24))   // auch ein 1. Advent im November
                {
                    for (int i = 1; i <= 4; i++)
                        if (d == AdventSunday(d.Year, i)) return new ThemeState("weihnachten", "advent" + i, 0);   // Adventkranz nur am Adventsonntag
                    if (d.Month == 12 && d.Day == 6) return new ThemeState("weihnachten", "stiefel", 0);          // Nikolaus
                    int tage = (int)(d - ersterAdvent).TotalDays;
                    return new ThemeState("weihnachten", AdventMotive[tage % AdventMotive.Length], 0);             // sonst jeden Tag ein anderes Bild
                }
                if ((d.Month == 12 && d.Day >= 24) || (d.Month == 1 && d.Day <= 6))
                {
                    // Krippe, Engel, Stern zu Dreikönig, sonst Christbaum
                    string bild = d.Month == 12 && d.Day == 24 ? "krippe" : d.Month == 12 && d.Day == 26 ? "engel" : d.Month == 1 && d.Day == 6 ? "stern" : "weihnachten";
                    return new ThemeState("weihnachten", bild, 0);
                }
            }

            if (fest == "chanukka")
                foreach (int y in new int[] { d.Year, d.Year - 1 })
                {
                    DateTime first = HanukkahFirstDay(y);
                    DateTime eve = first.AddDays(-1);
                    int lit = (int)(d - eve).TotalDays + (now.Hour >= 16 ? 1 : 0);
                    if (eve <= d && d <= first.AddDays(7) && lit >= 1)
                    {
                        int n = Math.Min(8, lit);
                        return new ThemeState("chanukka", "chanukka" + n, n);
                    }
                }

            if (fest == "ramadan")
            {
                int off = Math.Max(-2, Math.Min(2, settings.IslamicOffset));
                foreach (int y in new int[] { d.Year, d.Year - 1 })
                    foreach (DateTime first in EidAlFitrDays(y, off))
                        if (first <= d && d <= first.AddDays(2))
                            return new ThemeState("zuckerfest", ZuckerfestMotive[(int)(d - first).TotalDays], 0);
                foreach (int y in new int[] { d.Year, d.Year - 1 })
                    foreach (DateTime[] r in RamadanRanges(y, off))
                        if (r[0] <= d && d <= r[1])
                            return new ThemeState("ramadan", RamadanMotive[(int)(d - r[0]).TotalDays % RamadanMotive.Length], 0);   // jeden Tag ein anderes Bild
            }

            if (settings.Theme == "saisonal")
            {
                string s = Season(d);
                return new ThemeState(s, s, 0);
            }
            return new ThemeState(IsColorTheme(settings.Theme) ? settings.Theme : "standard");
        }
    }
}
