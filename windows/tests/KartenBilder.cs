// Karten: die Bilder der Karten im Widget-Board (GU-4, GUE-1) – jede Art in jeder angebotenen Größe, hell und dunkel, in doppelter Dichte,
// und die Bilder des Pakets (Symbol, Vorschau in der Widget-Auswahl). Mit STUNDENPLAN_BILDER (ci.cmd) landen die PNG im Artefakt
// „windows-bilder“, mit STUNDENPLAN_PAKETBILDER (Ablauf „Windows-Paket“) die Bilder des Pakets in diesem Ordner.
// Daten: fiktive aus tools/mock_untis.py.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.IO;
using StundenplanWidget;

partial class T
{
    static string KartenName(string groesse) { return groesse == Karten.Klein ? "klein" : groesse == Karten.Gross ? "gross" : "mittel"; }

    /// Wie viele Einträge das zuletzt mit KartenPng gezeichnete Bild ganz zeigt und wie viele in „+ N weitere“ stehen.
    static int KartenGezeigt, KartenFehlen;
    static bool KartenFehlerWeg, KartenArtWeg, KartenFachGekuerzt, KartenBeginn;

    static byte[] KartenPng(Board board, KartenArt art, string groesse, bool dunkel, DateTime jetzt)
    {
        board.Cfg.Theme = dunkel ? "dark" : "light";
        var z = KartenZustand.Neu("w", art.Id, groesse);
        var bild = new KartenBild();
        byte[] png = bild.Zeichne(board, z.ZuWidget(groesse), z, !dunkel, jetzt);
        KartenGezeigt = bild.Gezeigt; KartenFehlen = bild.Fehlen; KartenFehlerWeg = bild.FehlerWeg;
        KartenArtWeg = bild.ArtWeg; KartenFachGekuerzt = bild.FachGekuerzt; KartenBeginn = bild.BeginnGezeigt;
        return png;
    }

    static void KartenBilderZeichnen()
    {
        var board = KartenBoard();
        string dir = Environment.GetEnvironmentVariable("STUNDENPLAN_BILDER");
        if (!string.IsNullOrEmpty(dir)) Directory.CreateDirectory(dir);
        foreach (var art in Karten.Arten)
            foreach (string g in art.Groessen)
            {
                var helligkeit = new int[2];
                for (int i = 0; i < 2; i++)
                {
                    bool dunkel = i == 1;
                    string name = "windows-karte-" + art.Id.ToLowerInvariant() + "-" + KartenName(g) + "-" + (dunkel ? "dunkel" : "hell");
                    byte[] png = KartenPng(board, art, g, dunkel, KartenZeit);
                    // Das gezeichnete Bild, nicht nur das Modell: mindestens ein Eintrag steht ganz da (nicht nur „+ N weitere“); in klein zeigt
                    // „Nächste Stunde“ Jetzt und Dann, Tests und Hausübungen die Zeilen von Karten.Reduziere ohne „+ N weitere“.
                    Check("Karte " + name + ": mindestens ein Eintrag ganz gezeichnet", KartenGezeigt >= 1, KartenGezeigt + " gezeigt, " + KartenFehlen + " fehlen");
                    if (g == Karten.Klein && art.Kind == "next") Check("Karte " + name + ": Jetzt und Dann beide gezeichnet", KartenGezeigt == 2 && KartenFehlen == 0, KartenGezeigt + " gezeigt, " + KartenFehlen + " fehlen");
                    if (g == Karten.Klein && (art.Kind == "exams" || art.Kind == "homework")) Check("Karte " + name + ": der nächste Eintrag ganz, keiner fehlt", KartenFehlen == 0, KartenGezeigt + " gezeigt, " + KartenFehlen + " fehlen");
                    // Tests und Hausübungen mittel: keine halb leeren Zeilen; es stehen alle Einträge da, die in die Höhe passen (Hausübungen: 4 im Mock)
                    if (g == Karten.Mittel && art.Kind == "homework") Check("Karte " + name + ": alle vier Einträge ganz (einzeilig ohne Text)", KartenGezeigt >= 4 && KartenFehlen == 0, KartenGezeigt + " gezeigt, " + KartenFehlen + " fehlen");
                    if (g == Karten.Mittel && art.Kind == "exams") Check("Karte " + name + ": alle Tests ganz", KartenFehlen == 0 && KartenGezeigt >= 2, KartenGezeigt + " gezeigt, " + KartenFehlen + " fehlen");
                    if (g == Karten.Mittel && art.Kind == "timetable") Check("Karte " + name + ": etwa fünf Stunden gezeichnet", KartenGezeigt >= 5, KartenGezeigt + " gezeigt, " + KartenFehlen + " fehlen");
                    if (g == Karten.Klein && art.Kind == "timetable") Check("Karte " + name + ": mindestens zwei Stunden gezeichnet", KartenGezeigt >= 2, KartenGezeigt + " gezeigt, " + KartenFehlen + " fehlen");
                    // Das Fach darf nie fehlen und nie gekürzt sein, bei den Demodaten: Stundenplan (Nummer, Fach, Raum) und Tests (Tag, Fach, Art)
                    if (g == Karten.Klein && (art.Kind == "timetable" || art.Kind == "exams")) Check("Karte " + name + ": das Fach steht in jeder Zeile ungekürzt", !KartenFachGekuerzt, "gekürzt: " + KartenFachGekuerzt);
                    if (g == Karten.Klein && art.Kind == "exams") Check("Karte " + name + ": die Art steht dabei, wo Platz ist", !KartenArtWeg, "Art weg: " + KartenArtWeg);
                    using (var bmp = new Bitmap(new MemoryStream(png)))
                    {
                        int w = 2 * KartenMasse.Breite(g), h = 2 * KartenMasse.Hoehe(g);
                        var farben = new HashSet<int>();
                        for (int y = 0; y < bmp.Height; y += 2) for (int x = 0; x < bmp.Width; x += 2) farben.Add(bmp.GetPixel(x, y).ToArgb());
                        Check("Karte " + name + ": Größe der Fläche in doppelter Dichte", Math.Abs(bmp.Width - w) <= 2 && Math.Abs(bmp.Height - h) <= 3, bmp.Width + "x" + bmp.Height + " statt " + w + "x" + h);
                        Check("Karte " + name + ": gezeichnet", farben.Count >= 3, farben.Count + " Farben");
                        helligkeit[i] = Brightness(bmp.GetPixel(3, 3));
                    }
                    if (!string.IsNullOrEmpty(dir)) File.WriteAllBytes(Path.Combine(dir, name + ".png"), png);
                }
                Check("Karte " + art.Id + " " + g + ": hell und dunkel unterscheiden sich", helligkeit[0] > helligkeit[1] + 100, helligkeit[0] + " / " + helligkeit[1]);
            }

        // Tests klein bei zu wenig Höhe: erst fällt die Art weg, der Eintrag mit Tag und Fach bleibt ganz (das Fach darf nie fehlen)
        {
            var z = KartenZustand.Neu("w", "Tests", "small");
            var def = z.ZuWidget("small");
            int hoehe = def.Height;
            bool artWeg = false, fachDa = false;
            for (int hh = hoehe; hh > hoehe / 2 && !artWeg; hh -= 2)
            {
                def.Height = hh;
                var bild = new KartenBild();
                bild.Zeichne(board, def, z, true, KartenZeit);
                if (bild.ArtWeg) { artWeg = true; fachDa = bild.Gezeigt == 1 && bild.Fehlen == 0 && !bild.FachGekuerzt; }
            }
            Check("Karte Tests klein bei knapper Höhe: die Art entfällt, Tag und Fach bleiben ganz", artWeg && fachDa, "Art weg: " + artWeg + ", Fach da: " + fachDa);
        }

        // Stundenplan klein: der Beginn steht nur, wo er in jeder Zeile neben dem Fach Platz hat (in der schmalen Karte nicht, in einer breiteren schon)
        {
            var z = KartenZustand.Neu("w", "Stundenplan", "small");
            var def = z.ZuWidget("small");
            var schmal = new KartenBild();
            schmal.Zeichne(board, def, z, true, KartenZeit);
            def.Width *= 2;
            var breit = new KartenBild();
            breit.Zeichne(board, def, z, true, KartenZeit);
            Check("Karte Stundenplan klein: der Beginn steht nur, wenn er neben dem Fach Platz hat", !schmal.BeginnGezeigt && breit.BeginnGezeigt && !breit.FachGekuerzt, schmal.BeginnGezeigt + " / " + breit.BeginnGezeigt);
        }

        // Der Dienst mit dem echten Zeichnen: zwei PNG in der Karte, in „auto“ je Thema eines
        board.Cfg.Theme = "auto";
        var senke = new KartenSenkeErsatz();
        var dienst = new KartenDienst(board, new KartenBild(), senke, () => KartenZeit, null);
        dienst.Anlegen("w1", "Stundenplan", "medium", null);
        var daten = Json.Obj(Json.Parse(senke.Letzte[2]));
        string hell = Json.Str(daten, "bildHell"), dunkelUri = Json.Str(daten, "bildDunkel");
        Check("Karte: zwei verschiedene Bilder, wenn das Thema dem System folgt", hell.StartsWith("data:image/png;base64,") && dunkelUri.StartsWith("data:image/png;base64,") && hell != dunkelUri && !(bool)Json.Get(daten, "gleich"), "");
        Check("Karte: Größe der Nutzdaten (Bild hell + dunkel)", senke.Letzte[2].Length < 400000, senke.Letzte[2].Length + " Zeichen");

        // Goth ist immer dunkel: nur ein Bild
        var goth = KartenBoard("goth");
        var s2 = new KartenSenkeErsatz();
        new KartenDienst(goth, new KartenBild(), s2, () => KartenZeit, null).Anlegen("w1", "Tests", "medium", null);
        Check("Karte: Goth in beiden Themen gleich, ein Bild", (bool)Json.Get(Json.Obj(Json.Parse(s2.Letzte[2])), "gleich"), "");

        // Farbvorlagen und Jahreszeit gelten auch in der Karte (am 9. November: Herbst)
        foreach (string design in new[] { "weltraum", "saisonal" })
        {
            var b = KartenBoard(design);
            byte[] png = KartenPng(b, Karten.Art("Stundenplan"), Karten.Mittel, false, KartenZeit);
            byte[] standard = KartenPng(KartenBoard(), Karten.Art("Stundenplan"), Karten.Mittel, false, KartenZeit);
            Check("Karte: Design " + design + " sieht anders aus als Standard", png.Length != standard.Length || !EqualBytes(png, standard), "");
            if (!string.IsNullOrEmpty(dir)) File.WriteAllBytes(Path.Combine(dir, "windows-karte-stundenplan-mittel-" + (design == "saisonal" ? "herbst" : design) + "-hell.png"), png);
        }

        // Vorschau in der Widget-Auswahl: 300 × 304, außen durchsichtig
        foreach (var art in Karten.Arten)
            foreach (bool dunkel in new[] { false, true })
            {
                byte[] vorschau = KartenBild.Vorschau(art.Name, KartenPng(board, art, Karten.Mittel, dunkel, KartenZeit));
                using (var bmp = new Bitmap(new MemoryStream(vorschau)))
                {
                    Check("Vorschau " + art.Id + (dunkel ? " dunkel" : " hell") + ": 300 × 304, Ecken durchsichtig", bmp.Width == 300 && bmp.Height == 304 && bmp.GetPixel(0, 0).A == 0 && bmp.GetPixel(150, 150).A == 255, bmp.Width + "x" + bmp.Height);
                }
                if (!string.IsNullOrEmpty(dir)) File.WriteAllBytes(Path.Combine(dir, "windows-karte-vorschau-" + art.Id.ToLowerInvariant() + "-" + (dunkel ? "dunkel" : "hell") + ".png"), vorschau);
            }
    }

    static bool EqualBytes(byte[] a, byte[] b)
    {
        if (a.Length != b.Length) return false;
        for (int i = 0; i < a.Length; i++) if (a[i] != b[i]) return false;
        return true;
    }

    /// Die Bilder des Pakets (Symbol, Vorschau in der Auswahl): nur mit STUNDENPLAN_PAKETBILDER in diesen Ordner, sonst wird nur gezeichnet.
    static void KartenPaketbilder()
    {
        string dir = Environment.GetEnvironmentVariable("STUNDENPLAN_PAKETBILDER");
        if (!string.IsNullOrEmpty(dir)) Directory.CreateDirectory(dir);
        var board = KartenBoard();
        Action<string, byte[]> schreibe = delegate (string name, byte[] bytes) { if (!string.IsNullOrEmpty(dir)) File.WriteAllBytes(Path.Combine(dir, name), bytes); };
        foreach (var s in new[] { new KeyValuePair<string, int>("StoreLogo.png", 50), new KeyValuePair<string, int>("Square44x44Logo.png", 44), new KeyValuePair<string, int>("Square150x150Logo.png", 150) })
        {
            byte[] png = KartenBild.Symbol(s.Value);
            using (var bmp = new Bitmap(new MemoryStream(png))) Check("Paket: " + s.Key, bmp.Width == s.Value && bmp.Height == s.Value, "");
            schreibe(s.Key, png);
        }
        foreach (var art in Karten.Arten)
        {
            schreibe("Symbol_" + art.Id + ".png", KartenBild.Symbol(44));
            foreach (bool dunkel in new[] { false, true })
                schreibe("Vorschau_" + art.Id + (dunkel ? "_dunkel" : "_hell") + ".png", KartenBild.Vorschau(art.Name, KartenPng(board, art, Karten.Mittel, dunkel, KartenZeit)));
        }
        Check("Paket: Bilder gezeichnet", true, string.IsNullOrEmpty(dir) ? "ohne Ordner" : dir);
    }
}
