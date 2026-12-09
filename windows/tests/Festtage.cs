// Jahreszeiten und Feste (Uhrzeiten, Verschiebungen, Sonderfälle; die Termine und Tage stehen in den gemeinsamen Fällen)
using System;
using System.Collections.Generic;
using System.IO;
using System.Net;
using System.Text;
using System.Threading;
using StundenplanWidget;

partial class T
{
    static void Festivals()
    {
        var xmas = new ThemeSettings("saisonal", "weihnachten");
        var hanu = new ThemeSettings("saisonal", "chanukka");
        var ram = new ThemeSettings("saisonal", "ramadan");
        // Termine, Reihenfolge und Bilder je Tag: gemeinsame Fälle (feste.json); hier Uhrzeiten, Verschiebungen, Sonderfälle
        Check("Ramadan 2030 zweimal", Feste.RamadanRanges(2030, 0).Count == 2, Feste.RamadanRanges(2030, 0).Count.ToString());
        Check("Verschiebung +1", Iso(Feste.EidAlFitrDays(2027, 1)[0]) == "2027-03-11", Iso(Feste.EidAlFitrDays(2027, 1)[0]));

        // ein Fest: Geburtstag > gewähltes Fest > Jahreszeit
        Check("Standard", At("2026-12-24 10:00", new ThemeSettings(), null).Key == "standard", "");
        Check("kein Fest gewählt", At("2026-12-24 10:00", new ThemeSettings("saisonal"), null).Key == "winter", At("2026-12-24 10:00", new ThemeSettings("saisonal"), null).Key);
        var t = At("2026-12-06 10:00", hanu, null);
        Check("Chanukka 3. Licht (ganztägig)", t.Key == "chanukka" && t.Candles == 3 && t.Ornament == "chanukka3", t.Key + " " + t.Candles);
        Check("Chanukka davor nichts", At("2026-12-03 23:59", hanu, null).Key == "winter", At("2026-12-03 23:59", hanu, null).Key);
        Check("Chanukka 1. Licht ab Mitternacht", At("2026-12-04 00:00", hanu, null).Candles == 1 && At("2026-12-04 15:00", hanu, null).Ornament == "chanukka1", At("2026-12-04 00:00", hanu, null).Candles.ToString());
        Check("Chanukka höchstens 8 Lichter", At("2026-12-12 18:00", hanu, null).Candles == 8 && At("2026-12-13 10:00", hanu, null).Key != "chanukka", At("2026-12-12 18:00", hanu, null).Candles.ToString());
        {
            // Tageswechsel um Mitternacht: Lichter = min(8, Tage seit dem Tag des 1. Abends + 1), 0–24 Uhr; Silvester und Neujahr gehen vor
            string fehler = "";
            foreach (int y in new[] { 2026, 2027, 2035 })
            {
                DateTime eve = Feste.HanukkahFirstDay(y).AddDays(-1);
                for (int k = -2; k <= 11; k++)
                {
                    DateTime tag = eve.AddDays(k);
                    bool nj = (tag.Month == 12 && tag.Day == 31) || (tag.Month == 1 && tag.Day == 1);
                    int soll = (k < 0 || k > 8) ? 0 : Math.Min(8, k + 1);
                    foreach (string uhr in new[] { "00:00", "07:30", "15:59", "16:00", "23:59" })
                    {
                        var st = At(Iso(tag) + " " + uhr, hanu, null);
                        bool ok = soll > 0 && nj ? st.Key == "neujahr"
                                : soll > 0 ? st.Key == "chanukka" && st.Ornament == "chanukka" + soll && st.Candles == soll
                                : st.Key != "chanukka";
                        if (!ok) fehler += Iso(tag) + " " + uhr + " " + st.Key + st.Candles + "; ";
                    }
                }
            }
            Check("Chanukka ganztägig 2026, 2027/28, 2035/36", fehler == "", fehler);
            string l26 = "", l27 = "", l35 = "";
            for (int i = 4; i <= 12; i++) l26 += At("2026-12-" + i.ToString("00") + " 12:00", hanu, null).Candles;
            for (int i = 24; i <= 30; i++) l27 += At("2027-12-" + i + " 12:00", hanu, null).Candles;
            for (int i = 25; i <= 30; i++) l35 += At("2035-12-" + i + " 12:00", hanu, null).Candles;
            Check("Chanukka Lichter 2026: 1–8, letzter Tag 8", l26 == "123456788", l26);
            Check("Chanukka 2027/28: 1–7, dann Feuerwerk", l27 == "1234567" && At("2027-12-31 12:00", hanu, null).Key == "neujahr" && At("2028-01-01 12:00", hanu, null).Key == "neujahr" && At("2028-01-02 12:00", hanu, null).Key == "winter", l27);
            Check("Chanukka 2035/36: 1–6, Feuerwerk, am 2.1.2036 der 8er", l35 == "123456" && At("2035-12-31 12:00", hanu, null).Key == "neujahr" && At("2036-01-01 12:00", hanu, null).Key == "neujahr"
                  && At("2036-01-02 00:00", hanu, null).Candles == 8 && At("2036-01-03 12:00", hanu, null).Key == "winter", l35);
        }
        Check("Chanukka ohne Weihnachten", At("2026-12-24 10:00", hanu, null).Key == "winter" && At("2027-12-25 10:00", hanu, null).Key == "chanukka", At("2027-12-25 10:00", hanu, null).Key);
        Check("Weihnachten ohne Chanukka", At("2026-12-06 10:00", xmas, null).Ornament == "advent2" && At("2027-12-29 10:00", xmas, null).Key == "weihnachten", At("2026-12-06 10:00", xmas, null).Ornament);
        Check("Zuckerfest", At("2027-03-10 10:00", ram, null).Key == "zuckerfest", At("2027-03-10 10:00", ram, null).Key);
        Check("Ramadan", At("2027-02-20 10:00", ram, null).Key == "ramadan" && At("2031-01-03 10:00", ram, null).Key == "ramadan", At("2027-02-20 10:00", ram, null).Key);
        // Ramadan und Zuckerfest: jeden Tag ein anderes Bild, der Reihe nach ab dem 1. Ramadan, nach 15 Tagen von vorn
        {
            string[] r1 = { "2027-02-08", "2027-02-09", "2027-02-22", "2027-02-23", "2027-02-24", "2027-03-09" };   // Tag 1, 2, 15, 16, 17, 30
            string[] w1 = { "ramadan", "ramadan_laterne", "ramadan_lokum", "ramadan", "ramadan_laterne", "ramadan_lokum" };
            bool ok = true; string got = "";
            for (int i = 0; i < r1.Length; i++) { string o = At(r1[i] + " 10:00", ram, null).Ornament; got += o + " "; if (o != w1[i]) ok = false; }
            Check("Ramadan: Tag 1, 2, 15, 16, 17, 30", ok, got);
            bool alle = true;
            for (int i = 0; i < 15; i++) if (At("2027-02-" + (8 + i).ToString("00") + " 10:00", ram, null).Ornament != Feste.RamadanMotive[i]) alle = false;
            Check("Ramadan: 15 Bilder in fester Reihenfolge", alle && Feste.RamadanMotive.Length == 15 && At("2027-02-17 10:00", ram, null).Ornament == "ramadan_tee", "");
            Check("Zuckerfest: drei Bilder", At("2027-03-10 10:00", ram, null).Ornament == "zuckerfest" && At("2027-03-11 10:00", ram, null).Ornament == "zuckerfest_suesses"
                  && At("2027-03-12 10:00", ram, null).Ornament == "zuckerfest_geschenk" && At("2027-03-12 10:00", ram, null).Key == "zuckerfest"
                  && At("2027-03-13 10:00", ram, null).Key == "fruehling", At("2027-03-11 10:00", ram, null).Ornament);
            Check("Ramadan: Tageswechsel um Mitternacht", At("2027-02-07 23:59", ram, null).Key == "winter" && At("2027-02-08 00:00", ram, null).Ornament == "ramadan", "");
            var plus1 = new ThemeSettings("saisonal", "ramadan") { IslamicOffset = 1 };
            var minus2 = new ThemeSettings("saisonal", "ramadan") { IslamicOffset = -2 };
            Check("Ramadan +1: Zählung ab dem verschobenen Beginn", At("2027-02-08 10:00", plus1, null).Key == "winter" && At("2027-02-09 10:00", plus1, null).Ornament == "ramadan"
                  && At("2027-02-10 10:00", plus1, null).Ornament == "ramadan_laterne" && At("2027-02-23 10:00", plus1, null).Ornament == "ramadan_lokum"
                  && At("2027-03-10 10:00", plus1, null).Ornament == "ramadan_lokum"
                  && At("2027-03-11 10:00", plus1, null).Ornament == "zuckerfest" && At("2027-03-12 10:00", plus1, null).Ornament == "zuckerfest_suesses"
                  && At("2027-03-13 10:00", plus1, null).Ornament == "zuckerfest_geschenk" && At("2027-03-14 10:00", plus1, null).Key == "fruehling", At("2027-02-09 10:00", plus1, null).Ornament);
            Check("Ramadan -2: Zählung ab dem verschobenen Beginn", At("2027-02-06 10:00", minus2, null).Ornament == "ramadan" && At("2027-02-07 10:00", minus2, null).Ornament == "ramadan_laterne"
                  && At("2027-02-08 10:00", minus2, null).Ornament == "ramadan_datteln" && At("2027-02-20 10:00", minus2, null).Ornament == "ramadan_lokum"
                  && At("2027-03-07 10:00", minus2, null).Ornament == "ramadan_lokum" && At("2027-03-08 10:00", minus2, null).Ornament == "zuckerfest"
                  && At("2027-03-09 10:00", minus2, null).Ornament == "zuckerfest_suesses" && At("2027-03-10 10:00", minus2, null).Ornament == "zuckerfest_geschenk"
                  && At("2027-03-11 10:00", minus2, null).Key == "fruehling", At("2027-02-08 10:00", minus2, null).Ornament);
            Check("Ramadan über den Jahreswechsel 2030/31", At("2030-12-26 10:00", ram, null).Ornament == "ramadan" && At("2030-12-27 10:00", ram, null).Ornament == "ramadan_laterne"
                  && At("2030-12-30 10:00", ram, null).Ornament == "ramadan_girlande"
                  && At("2030-12-31 10:00", ram, null).Ornament == "neujahr" && At("2031-01-01 10:00", ram, null).Ornament == "neujahr"
                  && At("2031-01-02 10:00", ram, null).Ornament == "ramadan_pide" && At("2031-01-03 10:00", ram, null).Ornament == "ramadan_vollmond"
                  && At("2031-01-24 10:00", ram, null).Ornament == "ramadan_lokum" && At("2031-01-25 10:00", ram, null).Ornament == "zuckerfest"
                  && At("2031-01-27 10:00", ram, null).Ornament == "zuckerfest_geschenk" && At("2031-01-28 10:00", ram, null).Key == "winter", At("2031-01-02 10:00", ram, null).Ornament);
            var gebTag = At("2027-02-20 10:00", ram, new List<KeyValuePair<string, string>> { new KeyValuePair<string, string>("Mia Muster", "20.02.") });
            Check("Ramadan: Geburtstag geht vor", gebTag.Key == "geburtstag" && gebTag.Ornament == "geburtstag", gebTag.Key + " " + gebTag.Ornament);
        }
        Check("Ramadan ohne Weihnachten", At("2030-12-24 10:00", ram, null).Key == "winter", At("2030-12-24 10:00", ram, null).Key);
        Check("ohne Ramadan: Winter", At("2027-02-20 10:00", xmas, null).Key == "winter", "");
        Check("Herbst und Sommer", At("2027-10-01 10:00", xmas, null).Key == "herbst" && At("2027-07-01 10:00", xmas, null).Key == "sommer", "");
        Check("Frühling", At("2027-04-15 10:00", xmas, null).Key == "fruehling" && At("2027-04-15 10:00", xmas, null).Ornament == "fruehling", "");
        Check("Adventsonntage: Kranz, dazwischen Tagesbild", At("2026-12-06 10:00", xmas, null).Ornament == "advent2" && At("2026-12-13 10:00", xmas, null).Ornament == "advent3"
              && At("2026-12-20 10:00", xmas, null).Ornament == "advent4" && At("2026-12-08 10:00", xmas, null).Ornament == "bratapfel"
              && At("2026-12-05 10:00", xmas, null).Ornament == "strohstern" && At("2026-12-07 10:00", xmas, null).Ornament == "schlitten"
              && At("2026-12-15 10:00", xmas, null).Ornament == "vanillekipferl" && At("2026-12-22 10:00", xmas, null).Ornament == "schneemann", At("2026-12-08 10:00", xmas, null).Ornament);
        Check("Nikolaus: Stiefel, am Adventsonntag Kranz", At("2027-12-06 10:00", xmas, null).Ornament == "stiefel" && At("2026-12-06 10:00", xmas, null).Ornament == "advent2"
              && At("2028-12-23 10:00", xmas, null).Ornament == "bratapfel" && At("2028-12-24 10:00", xmas, null).Ornament == "krippe", At("2027-12-06 10:00", xmas, null).Ornament);
        Check("1. Advent im November", At("2026-11-29 10:00", xmas, null).Ornament == "advent1" && At("2026-11-30 10:00", xmas, null).Ornament == "schneemann"
              && At("2026-11-28 10:00", xmas, null).Key == "herbst", At("2026-11-29 10:00", xmas, null).Ornament);
        Check("Adventkranz, dann Krippe, Baum, Engel", At("2026-11-29 10:00", xmas, null).Ornament == "advent1" && At("2026-12-06 10:00", xmas, null).Ornament == "advent2"
              && At("2026-12-23 10:00", xmas, null).Ornament == "geschenk" && At("2026-12-06 10:00", xmas, null).Key == "weihnachten"
              && At("2026-12-24 10:00", xmas, null).Ornament == "krippe" && At("2026-12-25 10:00", xmas, null).Ornament == "weihnachten"
              && At("2026-12-26 10:00", xmas, null).Ornament == "engel" && At("2026-12-28 10:00", xmas, null).Ornament == "weihnachten"
              && At("2028-12-24 10:00", xmas, null).Ornament == "krippe", At("2026-12-06 10:00", xmas, null).Ornament);
        bool neujahr = At("2027-01-01 10:00", new ThemeSettings(), null).Key == "neujahr";   // auch zum Standard
        foreach (var s in new[] { xmas, hanu, ram, new ThemeSettings("saisonal") })   // Silvester und Neujahr immer, vor dem Fest (2031: Ramadan am 1.1.)
        {
            var n = At("2031-01-01 10:00", s, null);
            neujahr = neujahr && n.Key == "neujahr" && n.Ornament == "neujahr" && At("2026-12-31 00:00", s, null).Key == "neujahr" && At("2027-01-01 23:59", s, null).Key == "neujahr" && At("2027-01-02 00:00", s, null).Key != "neujahr";   // am 2. Jänner gilt wieder das gewählte Fest
        }
        Check("Silvester und Neujahr unabhängig vom Fest", neujahr && At("2027-01-03 10:00", hanu, null).Key == "winter" && At("2027-12-30 10:00", hanu, null).Key == "chanukka", At("2031-01-01 10:00", ram, null).Key);
        Check("Weihnachten am 2.1. (kein Feuerwerk), mit und ohne Fest", At("2027-01-02 10:00", xmas, null).Key == "weihnachten" && At("2027-01-02 10:00", xmas, null).Ornament == "weihnachten"
              && At("2027-01-02 10:00", new ThemeSettings(), null).Key != "neujahr" && At("2036-01-01 10:00", hanu, null).Key == "neujahr" && At("2036-01-02 10:00", hanu, null).Key == "chanukka", At("2027-01-02 10:00", xmas, null).Key);
        Check("Weihnachten bis 30.12. und 2.–6.1.", At("2026-12-30 10:00", xmas, null).Ornament == "weihnachten" && At("2027-01-03 10:00", xmas, null).Ornament == "weihnachten"
              && At("2027-01-06 10:00", xmas, null).Key == "weihnachten" && At("2027-01-06 10:00", xmas, null).Ornament == "stern" && At("2027-01-07 10:00", xmas, null).Key == "winter", "");
        Check("alte Festliste", Feste.FestivalFromList(new[] { "chanukka", "weihnachten" }) == "chanukka" && Feste.FestivalFromList(new[] { "zuckerfest" }) == "ramadan"
              && Feste.FestivalFromList(new string[0]) == "" && Feste.FestivalFromList(new[] { "ostern" }) == "", "");
        var bd = new List<KeyValuePair<string, string>> { new KeyValuePair<string, string>("Mia Muster", "06.12.") };
        var b = At("2026-12-06 10:00", hanu, bd);
        Check("Geburtstag vor allem anderen", b.Key == "geburtstag" && b.Ornament == "geburtstag", b.Key + " " + b.Ornament);
        var two = new List<KeyValuePair<string, string>> { new KeyValuePair<string, string>("Max Muster", "6.12."), new KeyValuePair<string, string>("Mia Muster", "06.12.") };
        Check("zwei Geburtstagskinder", At("2026-12-06 10:00", hanu, two).Key == "geburtstag", At("2026-12-06 10:00", hanu, two).Key);
        Check("Geburtstag vor Neujahr", At("2027-01-01 10:00", xmas, new List<KeyValuePair<string, string>> { new KeyValuePair<string, string>("Mia Muster", FiktivBirth(1235, ".")) }).Key == "geburtstag", "");
        Check("Geburtstag auch im Standard", At("2026-12-06 10:00", new ThemeSettings(), bd).Key == "geburtstag", "");
        Check("Fest zu jedem Design, sonst das Design", At("2026-12-24 10:00", new ThemeSettings("goth", "weihnachten"), null).Key == "weihnachten"
              && At("2026-11-09 10:00", new ThemeSettings("goth", "weihnachten"), null).Key == "goth", "");

        int d, m, yy;
        Check("parse_birthday 6.12", Feste.ParseBirthday("6.12", out d, out m, out yy) && d == 6 && m == 12 && yy == 0, d + "." + m + "." + yy);
        Check("parse_birthday mit Strichen (Max, aus dem Mock)", Feste.ParseBirthday(FiktivBirth(1234, "-"), out d, out m, out yy) && d == 14 && m == 3 && yy == 2012, d + "." + m + "." + yy);
        Check("parse_birthday 31.02. ungültig", !Feste.ParseBirthday("31.02.", out d, out m, out yy) && !Feste.IsBirthdayValid("abc") && Feste.IsBirthdayValid("29.02."), "");
        string leap = FiktivLeapBirth();
        var hits = Feste.BirthdayToday(new List<KeyValuePair<string, string>> { new KeyValuePair<string, string>("Mia Muster", leap) }, new DateTime(2027, 2, 28));
        Check("29.02. am 28.02. (kein Schaltjahr)", hits.Count == 1 && hits[0] == "Mia Muster", hits.Count.ToString());
        Check("29.02. im Schaltjahr nicht am 28.02.", Feste.BirthdayToday(new List<KeyValuePair<string, string>> { new KeyValuePair<string, string>("Mia Muster", leap) }, new DateTime(2028, 2, 28)).Count == 0, "");

        // Schmuckbilder sind in die EXE eingebettet
        var names = new List<string>(typeof(Feste).Assembly.GetManifestResourceNames());
        var missing = new List<string>();
        foreach (string o in Feste.Ornaments) if (!names.Contains("decor." + o + ".png")) missing.Add(o);
        Check("alle Schmuckbilder eingebettet", missing.Count == 0, missing.Count == 0 ? Feste.Ornaments.Length + " Bilder" : "fehlt: " + string.Join(", ", missing.ToArray()));
    }
    // ------------------------------------------------------------ Info
    /// Datei im Repository: von STUNDENPLAN_REPO aus, sonst vom Arbeitsordner nach oben suchen.
    static string FindInRepo(string name)
    {
        var starts = new List<string>();
        string env = Environment.GetEnvironmentVariable("STUNDENPLAN_REPO");
        if (!string.IsNullOrEmpty(env)) starts.Add(env);
        starts.Add(Directory.GetCurrentDirectory());
        foreach (string start in starts)
            for (string d = start; !string.IsNullOrEmpty(d); d = Path.GetDirectoryName(d))
                if (File.Exists(Path.Combine(d, name))) return Path.Combine(d, name);
        return null;
    }
}
