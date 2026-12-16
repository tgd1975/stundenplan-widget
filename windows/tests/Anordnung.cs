// Anordnung der Widgets (Arranger, feste Höhe, Einstellungen)
using System;
using System.Collections.Generic;
using System.IO;
using System.Net;
using System.Text;
using System.Threading;
using StundenplanWidget;

partial class T
{
    static void Arranging()
    {
        var wa = new Box(0, 0, 3000, 2000);
        var sizes = new List<Box> { new Box(352, 300), new Box(352, 500), new Box(352, 200) };
        Check("Abstand und Rand 24", Arranger.Gap == 24 && Arranger.Edge == 24, "");
        Check("frei: nichts setzen", Arranger.Arrange("frei", "rechts", 2, sizes, wa, 24, 40) == null && Arranger.Arrange("quatsch", "rechts", 2, sizes, wa, 24, 40) == null, "");
        Check("ohne Widgets: leer", Arranger.Arrange("zeile", "rechts", 2, new List<Box>(), wa, 24, 40).Count == 0, "");
        // wie test_layouts in linux/test_stundenplan.py: Zellen 352 breit, Höhen 300/500/200, Abstand 24
        string r = Pts(Arranger.Arrange("zeile", "rechts", 2, sizes, wa, 24, 40));
        Check("Zeile rechts: nebeneinander von rechts nach links", r == "2608,40 2232,40 1856,40", r);
        r = Pts(Arranger.Arrange("zeile", "links", 2, sizes, wa, 24, 40));
        Check("Zeile links", r == "40,40 416,40 792,40", r);
        r = Pts(Arranger.Arrange("spalte", "links", 2, sizes, wa, 24, 40));
        Check("Spalte links: untereinander mit 24 px", r == "40,40 40,364 40,888", r);
        r = Pts(Arranger.Arrange("block", "rechts", 2, sizes, wa, 24, 40));
        Check("Block 2 Spalten: zweite Zeile unter der höheren", r == "2608,40 2232,40 2608,564", r);
        r = Pts(Arranger.Arrange("block", "links", 1, sizes, wa, 24, 40));
        Check("Block 1 Spalte = Spalte", r == "40,40 40,364 40,888", r);
        r = Pts(Arranger.Arrange("zeile", "mitte", 2, sizes, wa, 24, 40));
        Check("Zeile mittig: Gruppe in der Mitte", r == "948,40 1324,40 1700,40", r);
        r = Pts(Arranger.Arrange("spalte", "rechts", 2, sizes, new Box(0, 0, 3000, 1000), 24, 40));
        Check("Spalte bricht um, wenn sie nicht in die Höhe passt", r == "2608,40 2608,364 2232,40", r);
        r = Pts(Arranger.Arrange("zeile", "rechts", 2, sizes, new Box(0, 0, 900, 2000), 24, 40));
        Check("Zeile bricht um, wenn sie nicht in die Breite passt (zwei nebeneinander)", r == "508,40 132,40 508,564", r);
        r = Pts(Arranger.Arrange("block", "rechts", 3, sizes, new Box(0, 0, 900, 2000), 24, 40));
        Check("Block bricht um, wenn er zu breit wird (3 gewählt, 2 passen)", r == "508,40 132,40 508,564", r);
        r = Pts(Arranger.Arrange("block", "rechts", 3, sizes, new Box(0, 0, 3000, 2000), 24, 40));
        Check("Block mit Platz: gewählte Spaltenzahl", r == "2608,40 2232,40 1856,40", r);
        r = Pts(Arranger.Arrange("zeile", "rechts", 2, sizes, new Box(0, 0, 300, 2000), 24, 40));
        Check("Zeile: mindestens eine Spalte", r == "-92,40 -92,364 -92,888", r);
        // Arbeitsbereich mit Versatz (Taskleiste links/oben)
        r = Pts(Arranger.Arrange("spalte", "links", 2, sizes, new Box(60, 30, 1000, 1000), 24, 16));
        Check("Arbeitsbereich mit Versatz (die dritte bricht um)", r == "76,46 76,370 452,46", r);
        // Höhe ändert sich: der Rest rückt nach
        var taller = new List<Box> { sizes[0], new Box(352, 700), sizes[2] };
        r = Pts(Arranger.Arrange("spalte", "links", 2, taller, wa, 24, 40));
        Check("zweites Widget höher: das dritte rückt nach unten", r == "40,40 40,364 40,1088", r);
        // nichts überlappt, in jeder Anordnung
        bool overlap = false;
        foreach (string lay in Arranger.Layouts)
            foreach (string side in Arranger.Sides)
                foreach (int cols in new[] { 1, 2, 3 })
                {
                    var pos = Arranger.Arrange(lay, side, cols, taller, new Box(0, 0, 1500, 1100), 24, 16);
                    if (pos == null) continue;
                    for (int i = 0; i < pos.Count; i++)
                        for (int j = i + 1; j < pos.Count; j++)
                        {
                            Box a = pos[i], b = pos[j];
                            if (a.Grow(23).Overlaps(b)) overlap = true;   // mindestens 24 px dazwischen
                        }
                }
        Check("keine Überlappung, immer 24 px Abstand", !overlap, "");

        // neues Widget: erster freier Platz mit seiner echten Höhe
        var area = new Box(0, 0, 1000, 800);
        var size = new Box(300, 200);
        var taken = new List<Box>();
        var p0 = Arranger.FreeSpot(area, 16, 24, 20, size, taken);
        Check("erster Platz oben rechts", p0.X == 684 && p0.Y == 16, p0.X + "," + p0.Y);
        taken.Add(p0);
        var p1 = Arranger.FreeSpot(area, 16, 24, 20, size, taken);
        Check("zweiter Platz bündig links daneben, 24 px Abstand", p1.X == 360 && p1.Y == 16, p1.X + "," + p1.Y);
        taken.Add(p1);
        var p2 = Arranger.FreeSpot(area, 16, 24, 20, size, taken);
        Check("dritter Platz: nach links, solange er passt", p2.Y == 16 && p2.X >= 0 && p2.X + 300 + 24 <= 360, p2.X + "," + p2.Y);
        taken.Add(p2);
        var p3 = Arranger.FreeSpot(area, 16, 24, 20, size, taken);
        Check("danach unter dem ersten, rechts beginnend", p3.X == 684 && p3.Y == 240, p3.X + "," + p3.Y);
        var tall = Arranger.FreeSpot(area, 16, 24, 20, new Box(300, 700), new List<Box> { new Box(684, 16, 300, 200) });
        Check("echte Höhe zählt: ein hohes Widget passt nicht unter das erste, daneben schon", tall.Y == 16 && tall.X == 360, tall.X + "," + tall.Y);
        bool clear = true;
        var q = Arranger.FreeSpot(area, 16, 24, 20, size, new List<Box> { new Box(0, 0, 1000, 800) });
        Check("kein Platz: versetzt im Arbeitsbereich", clear && q.X >= 0 && q.Y >= 0, q.X + "," + q.Y);
    }

    // ------------------------------------------------------------ Größe und Bildschirme: die gemeinsamen Fälle (GU-8)
    static int JInt(object o) { return Json.ToInt(o); }

    static List<Bildschirm> BildschirmeAus(object list)
    {
        var mons = new List<Bildschirm>();
        var arr = Json.Arr(list);
        if (arr == null) return mons;
        foreach (object o in arr)
        {
            var m = Json.Obj(o);
            var wa = Json.Arr(Json.Get(m, "arbeitsbereich"));
            mons.Add(new Bildschirm(Json.Int(m, "breite"), Json.Int(m, "hoehe"), Json.Int(m, "x"), Json.Int(m, "y"), Json.Bool(m, "haupt"), Json.Int(m, "skalierung"),
                                    new Box(JInt(wa[0]), JInt(wa[1]), JInt(wa[2]), JInt(wa[3]))));
        }
        return mons;
    }

    static Box FensterAus(object pair)
    {
        var a = Json.Arr(pair);
        return new Box(JInt(a[0]), JInt(a[1]));
    }

    /// Größe, Fenstergröße, Bildschirme, Abstecken, Zuordnung und die Ecken der Anordnung gegen gemeinsam/faelle/anordnung.json (Referenz: linux/).
    static void CommonScreens()
    {
        var doc = Faelle("anordnung.json");
        if (doc == null) return;
        var groesse = Json.Obj(Json.Get(Json.Obj(doc), "groesse"));
        var bereich = Json.Obj(Json.Get(groesse, "bereich"));
        Check("Größe: Bereich 70 bis 130 in Fünfern, Vorgabe 100", Groesse.Min == Json.Int(bereich, "min") && Groesse.Max == Json.Int(bereich, "max")
              && Groesse.Step == Json.Int(bereich, "schritt") && Groesse.Standard == Json.Int(bereich, "vorgabe"), "");
        foreach (object co in Cases(Json.Obj(doc)["groesse"], "normieren", 15))
        {
            var c = Json.Obj(co);
            int got = Groesse.Norm(Json.Get(c, "eingabe"));
            Check("Größe normieren " + Json.Get(c, "eingabe"), got == Json.Int(c, "ergebnis"), got.ToString());
        }
        Check("Größe: nan und inf ergeben 100", Groesse.Norm(double.NaN) == 100 && Groesse.Norm(double.PositiveInfinity) == 100 && Groesse.Norm(double.NegativeInfinity) == 100, "");
        Check("Größer und kleiner: ein Fünfer, in den Grenzen", Groesse.Bigger(100) == 105 && Groesse.Smaller(100) == 95 && Groesse.Bigger(130) == 130 && Groesse.Smaller(70) == 70, "");
        var pixel = Cases(Json.Obj(doc)["groesse"], "pixel", 30);
        var prozente = new HashSet<int>(); bool negativ = false, identisch = true;
        foreach (object co in pixel)
        {
            var c = Json.Obj(co);
            int got = Groesse.Scaled(Json.Int(c, "wert"), Json.Int(c, "prozent"));
            prozente.Add(Json.Int(c, "prozent")); negativ |= Json.Int(c, "wert") < 0;
            if (Json.Int(c, "prozent") == 100 && Json.Int(c, "wert") != Json.Int(c, "ergebnis")) identisch = false;
            Check("Pixel " + Json.Int(c, "wert") + " bei " + Json.Int(c, "prozent") + " %", got == Json.Int(c, "ergebnis"), got.ToString());
        }
        Check("Pixel: 80, 100 und 130 % geprüft, auch negative Werte, 100 % ändert nichts", prozente.SetEquals(new[] { 80, 100, 130 }) && negativ && identisch, "");
        foreach (object co in Cases(doc, "fenster", 10))
        {
            var c = Json.Obj(co);
            int got = Groesse.WindowScaled(Json.Int(c, "grundwert"), Json.Int(c, "groesse"), Json.Int(c, "massstab"));
            Check("Fenstergröße " + Json.Int(c, "grundwert") + " × " + Json.Int(c, "groesse") + " % × " + Json.Int(c, "massstab") + " %", got == Json.Int(c, "ergebnis"), got.ToString());
        }
        Check("Fenstergröße: 352 × 130 % × 150 % einmal gerundet ergibt 686 (zweimal 687)", Groesse.WindowScaled(352, 130, 150) == 686, "");
        Check("Maßstab aus der DPI: 96, 120, 144, 168, 192 dpi", Groesse.ScaleFromDpi(96) == 100 && Groesse.ScaleFromDpi(120) == 125 && Groesse.ScaleFromDpi(144) == 150
              && Groesse.ScaleFromDpi(168) == 175 && Groesse.ScaleFromDpi(192) == 200 && Groesse.ScaleFromDpi(0) == 0, "");
        Check("Runden: ab .5 aufwärts, negativ gespiegelt, Kommafehler fangen", Groesse.Round(2.5) == 3 && Groesse.Round(-2.5) == -3 && Groesse.Round(2.4999999999) == 3 && Groesse.Round(2.49) == 2, "");

        foreach (object co in Cases(doc, "bildschirme", 10))
        {
            var c = Json.Obj(co); string name = Json.Str(c, "name");
            var mons = BildschirmeAus(Json.Get(c, "bildschirme"));
            var e = Json.Obj(Json.Get(c, "ergebnis"));
            bool found;
            int chosen = Bildschirme.Choose(mons, Json.Str(c, "gespeichert"), out found);
            var list = Json.Arr(Json.Get(e, "liste"));
            var ordered = Bildschirme.Ordered(mons);
            bool same = list.Count == ordered.Count;
            int main = Bildschirme.MainIndex(mons);
            for (int i = 0; same && i < ordered.Count; i++)
            {
                var want = Json.Obj(list[i]);
                bool isMain = ordered[i] == main;
                same = Bildschirme.Number(mons, ordered[i]) == Json.Int(want, "nummer")
                    && (isMain ? "" : Bildschirme.Key(mons[ordered[i]], mons[main])) == Json.Str(want, "schluessel")
                    && (isMain ? "" : Bildschirme.Side(mons[ordered[i]], mons[main])) == Json.Str(want, "lage");
            }
            var wirksam = Json.Obj(Json.Get(e, "wirksam"));
            bool eff = wirksam == null ? chosen < 0 : chosen >= 0 && Bildschirme.Number(mons, chosen) == Json.Int(wirksam, "nummer") && found == Json.Bool(wirksam, "gefunden");
            Check("Bildschirme " + name, same && eff, "gewählt " + chosen);
        }
        Check("Bildschirme: ohne Liste kein Bildschirm", Bildschirme.MainIndex(new List<Bildschirm>()) < 0 && Bildschirme.Ordered(new List<Bildschirm>()).Count == 0
              && Bildschirme.Describe(new List<Bildschirm>(), 0) == "", "");

        foreach (object co in Cases(doc, "abstecken", 2))
        {
            var c = Json.Obj(co); string name = Json.Str(c, "name"), stored = Json.Str(c, "gespeichert");
            var found = new List<bool>();
            foreach (object so in Cases(c, "schritte", 3))
            {
                var step = Json.Obj(so);
                var mons = BildschirmeAus(Json.Get(step, "bildschirme"));
                bool f;
                int chosen = Bildschirme.Choose(mons, stored, out f);
                var e = Json.Obj(Json.Get(step, "ergebnis"));
                Check("Abstecken " + name + ": Bildschirm " + Json.Int(e, "bildschirm") + ", gespeichert bleibt", Bildschirme.Number(mons, chosen) == Json.Int(e, "bildschirm") && f == Json.Bool(e, "gefunden")
                      && stored == Json.Str(e, "gespeichert_danach"), "");
                found.Add(f);
            }
            Check("Abstecken " + name + ": angesteckt, abgesteckt, wieder angesteckt", found.Count == 3 && found[0] && !found[1] && found[2], "");
        }

        foreach (object co in Cases(doc, "zuordnung", 5))
        {
            var c = Json.Obj(co);
            var mons = BildschirmeAus(Json.Get(c, "bildschirme"));
            var w = Json.Arr(Json.Get(c, "fenster"));
            int at = Bildschirme.OfWindow(mons, new Box(JInt(w[0]), JInt(w[1]), JInt(w[2]), JInt(w[3])));
            Check("Zuordnung " + Json.Str(c, "name"), Bildschirme.Number(mons, at) == Json.Int(Json.Obj(Json.Get(c, "ergebnis")), "bildschirm"), "Bildschirm " + Bildschirme.Number(mons, at));
        }
        Check("Zuordnung: ohne Bildschirme keiner", Bildschirme.OfWindow(new List<Bildschirm>(), new Box(0, 0, 100, 100)) < 0 && Bildschirme.Containing(new List<Bildschirm>(), new Box(0, 0, 100, 100)) < 0, "");

        var massstaebe = new HashSet<int>(); bool negativeLage = false, hoeher = false;
        foreach (object co in Cases(doc, "anordnung", 25))
        {
            var c = Json.Obj(co); string name = Json.Str(c, "name");
            var mons = BildschirmeAus(Json.Get(c, "bildschirme"));
            bool found;
            int at = Bildschirme.Choose(mons, Json.Str(c, "gespeichert"), out found);
            var m = mons[at];
            int rand = Groesse.Scaled(Arranger.Edge, m.Scale);
            var e = Json.Obj(Json.Get(c, "ergebnis"));
            massstaebe.Add(m.Scale); negativeLage |= m.X < 0; hoeher |= m.Y < 0;
            bool kopf = Bildschirme.Number(mons, at) == Json.Int(e, "bildschirm") && found == Json.Bool(e, "gefunden") && rand == Json.Int(e, "rand");
            var sizes = new List<Box>();
            foreach (object fo in Json.Arr(Json.Get(c, "fenster"))) sizes.Add(FensterAus(fo));
            var corners = Arranger.Arrange(Json.Str(c, "layout"), Json.Str(c, "seite"), Json.Int(c, "spalten"), sizes, m.WorkArea, rand, rand);
            var want = Json.Arr(Json.Get(e, "ecken"));
            bool ok = kopf;
            if (want == null) ok = ok && corners == null;   // „frei“: nichts zu rechnen
            else
            {
                ok = ok && corners != null && corners.Count == want.Count;
                for (int i = 0; ok && i < want.Count; i++)
                {
                    var p = Json.Arr(want[i]);
                    ok = corners[i].X == JInt(p[0]) && corners[i].Y == JInt(p[1]);
                }
                // unabhängig vom Erwarteten: keine zwei Fenster überlappen sich
                for (int i = 0; ok && corners != null && i < corners.Count; i++)
                    for (int j = i + 1; ok && j < corners.Count; j++)
                        ok = !new Box(corners[i].X, corners[i].Y, sizes[i].W, sizes[i].H).Overlaps(new Box(corners[j].X, corners[j].Y, sizes[j].W, sizes[j].H));
            }
            Check("Anordnung " + name, ok, Pts(corners));
        }
        Check("Anordnung: zweiter Bildschirm links, höher und mit anderem Maßstab vorhanden", massstaebe.Count >= 2 && negativeLage && hoeher, string.Join(",", massstaebe));
    }

    /// „Mitte“ rundet ab (Python //), auch wenn die Gruppe breiter ist als der Arbeitsbereich: −91 ÷ 2 ist −46, nicht −45.
    static void CenterRounding()
    {
        var sizes = new List<Box> { new Box(301, 100) };
        var r = Arranger.Arrange("zeile", "mitte", 1, sizes, new Box(0, 0, 210, 500), 24, 24);
        Check("Mitte: abrunden, auch bei negativem Rest", r[0].X == -46, r[0].X.ToString());
        Check("FloorDiv: abgerundet, auch negativ", Bildschirme.FloorDiv(7, 2) == 3 && Bildschirme.FloorDiv(-7, 2) == -4 && Bildschirme.FloorDiv(-8, 2) == -4 && Bildschirme.FloorDiv(0, 2) == 0, "");
    }

    static void CenterAndChoices() { CenterRounding(); ScreenChoices(); }

    /// Die Auswahl „Bildschirm“ im Einstellungsfenster: der Hauptbildschirm, jeder weitere, und ein gemerkter, der fehlt.
    static void ScreenChoices()
    {
        var mons = new List<Bildschirm> {
            new Bildschirm(1920, 1080, 0, 0, true, 100, new Box(0, 0, 1920, 1040)),
            new Bildschirm(2560, 1440, 1920, 0, false, 150, new Box(1920, 0, 2560, 1400)) };
        bool missing;
        var all = Bildschirme.Choices(mons, "", 0, out missing);
        Check("Auswahl: Hauptbildschirm und Bildschirm 2 mit Lage", !missing && all.Count == 2 && all[0].Key == "" && all[0].Text == Texte.EinstBildschirmHaupt
              && all[1].Key == "2560x1440+1920+0" && all[1].Number == 2 && all[1].Text == "Bildschirm 2 · 2560 × 1440 · rechts vom Hauptbildschirm", all[1].Text);
        var gone = Bildschirme.Choices(mons, "1280x720-1280+0", 3, out missing);
        Check("Auswahl: ein gemerkter Bildschirm, der fehlt, steht „nicht angeschlossen“ dabei", missing && gone.Count == 3 && gone[2].Key == "1280x720-1280+0" && gone[2].Number == 3
              && gone[2].Text == "Bildschirm 3 (nicht angeschlossen)", gone[gone.Count - 1].Text);
        var unknown = Bildschirme.Choices(mons, "1280x720-1280+0", 0, out missing);
        Check("Auswahl: ohne gemerkte Nummer die nächste freie", unknown[2].Number == 3, unknown[2].Number.ToString());
        Check("Auswahl: Lage links, oben, unten", Bildschirme.Side(new Bildschirm(800, 600, -800, 0, false, 100, new Box()), mons[0]) == "links"
              && Bildschirme.Side(new Bildschirm(1920, 1080, 0, -1080, false, 100, new Box()), mons[0]) == "oben"
              && Bildschirme.Side(new Bildschirm(1920, 1080, 0, 1080, false, 100, new Box()), mons[0]) == "unten"
              && Bildschirme.SideText("links") == Texte.BildschirmLageLinks && Bildschirme.SideText("oben") == Texte.BildschirmLageOben && Bildschirme.SideText("unten") == Texte.BildschirmLageUnten, "");
        Check("Schlüssel: negative Lage mit Minus, gleiche Monitore unterscheiden sich durch die Lage",
              Bildschirme.Key(new Bildschirm(1920, 1080, -1920, 0, false, 100, new Box()), mons[0]) == "1920x1080-1920+0"
              && Bildschirme.Key(new Bildschirm(1920, 1080, 1920, 0, false, 100, new Box()), mons[0]) != Bildschirme.Key(new Bildschirm(1920, 1080, -1920, 0, false, 100, new Box()), mons[0]), "");
    }

    // ------------------------------------------------------------ Feste Höhe: ganze Einträge, „+ N weitere“
    static void FixedHeight()
    {
        int[] e = { 50, 50, 50, 50 };
        Check("passt alles: alle Einträge, kein Hinweis", Fit.KeepCount(e, 100, 20, 300) == 4 && Fit.KeepCount(e, 100, 20, 400) == 4, "");
        Check("ein Pixel zu wenig: der Hinweis braucht Platz", Fit.KeepCount(e, 100, 20, 299) == 3 && Fit.KeepCount(e, 100, 20, 270) == 3, Fit.KeepCount(e, 100, 20, 270).ToString());
        Check("Hinweis passt nicht mehr daneben: einer weniger", Fit.KeepCount(e, 100, 20, 269) == 2 && Fit.KeepCount(e, 100, 20, 220) == 2, Fit.KeepCount(e, 100, 20, 269).ToString());
        Check("nur ganze Einträge", Fit.KeepCount(e, 100, 20, 239) == 2, "");
        Check("nichts passt: null Einträge", Fit.KeepCount(e, 100, 20, 150) == 0 && Fit.KeepCount(e, 100, 20, 0) == 0, "");
        Check("keine Einträge", Fit.KeepCount(new int[0], 100, 20, 50) == 0, "");
        Check("unterschiedlich hohe Einträge von vorn", Fit.KeepCount(new[] { 30, 80, 20, 20 }, 40, 15, 170) == 2 && Fit.KeepCount(new[] { 30, 80, 20, 20 }, 40, 15, 185) == 3, "");
        Check("Hinweis „+ N weitere“", Views.ListMoreText(3) == "+ 3 weitere" && Views.ListMoreText(1) == "+ 1 weitere", Views.ListMoreText(3));
        // Laufende Stunde oben (Fit.SkipTop): die Stunden sind vier Einträge ab Nummer 2, davor stehen zwei Einträge eines anderen Bereichs
        int[] mix = { 40, 40, 50, 50, 50, 50 };
        int keep;
        int skip = Fit.SkipTop(mix, 2, 4, 2, 60, 20, 60 + 20 + 80 + 100, out keep);
        Check("Stunden nicht vorn: die ersten beiden Stunden fallen weg, die davor bleiben", skip == 2 && keep == 4, skip + "/" + keep);
        skip = Fit.SkipTop(mix, 2, 4, 2, 60, 20, 60 + 80 + 200, out keep);
        Check("Stunden nicht vorn: passt alles, fällt nichts weg", skip == 0 && keep == 6, skip + "/" + keep);
        skip = Fit.SkipTop(mix, 2, 4, 1, 60, 20, 60 + 20 + 80 + 100, out keep);
        Check("Stunden nicht vorn: höchstens bis zur laufenden Stunde", skip == 1 && keep == 4, skip + "/" + keep);
        skip = Fit.SkipTop(mix, 2, 4, 0, 60, 20, 60 + 20 + 80, out keep);
        Check("Stunden nicht vorn: läuft die erste, bleibt alles (unten gekürzt)", skip == 0 && keep == 2, skip + "/" + keep);
        skip = Fit.SkipTop(e, 0, 4, 2, 100, 20, 100 + 20 + 100, out keep);
        Check("Stunden vorn wie bisher", skip == 2 && keep == 2, skip + "/" + keep);
        int shown = Fit.KeepCount(e, 100, 20, 270);
        Check("gezeigt + weggelassen = alle", shown + (e.Length - shown) == 4 && Views.ListMoreText(e.Length - shown) == "+ 1 weitere", "");
    }

    // ------------------------------------------------------------ Einstellungen: Anordnung, Reihenfolge, Höhe
    static void LayoutConfig()
    {
        string dir = Path.Combine(Path.GetTempPath(), "spw-test-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(dir);
        Config.DirOverride = dir;
        try
        {
            string file = Path.Combine(dir, "config.txt");
            // Einstellungen älterer Versionen ohne Anordnung und Höhe: frei, Positionen und Reihenfolge bleiben
            File.WriteAllText(file, "version=2\r\nwidget.b.kind=exams\r\nwidget.b.x=300\r\nwidget.b.y=40\r\nwidget.a.kind=timetable\r\nwidget.a.x=10\r\nwidget.a.y=20\r\nwidget.a.width=320\r\n", new UTF8Encoding(false));
            var c = Config.Load();
            // Anordnung aus dem Dialog nur, wenn der Dialog sie geändert hat (RFB-25)
            var at = c.Clone(); at.Layout = "zeile"; at.LayoutSide = "links"; at.LayoutColumns = 3;     // Stand beim Öffnen
            var jetzt = c.Clone(); jetzt.Layout = "frei"; jetzt.LayoutSide = "rechts"; jetzt.LayoutColumns = 3;   // inzwischen frei geworden
            var ergebnis = at.Clone(); ergebnis.LayoutSide = "rechts";                                     // der Dialog änderte nur die Seite
            ergebnis.KeepLayoutIfUnchanged(at, jetzt);
            Check("Dialog: ungeänderte Anordnung nimmt den neueren Stand, geänderte bleibt", ergebnis.Layout == "frei" && ergebnis.LayoutSide == "rechts" && ergebnis.LayoutColumns == 3,
                  ergebnis.Layout + "/" + ergebnis.LayoutSide + "/" + ergebnis.LayoutColumns);
            Check("alt: Anordnung frei", c.Layout == "frei" && c.LayoutSide == "rechts" && c.LayoutColumns == 2, c.Layout);
            Check("alt: Positionen und Reihenfolge bleiben", c.Widgets.Count == 2 && c.Widgets[0].Id == "b" && c.Widgets[0].X == 300 && c.Widgets[0].Y == 40
                  && c.Widgets[1].Id == "a" && c.Widgets[1].X == 10 && c.Widgets[1].Y == 20, "");
            Check("alt: Höhe nach Inhalt", c.Widgets[0].Height == 0 && c.Widgets[1].Height == 0, "");
            // speichern und wieder laden
            c.Layout = "block"; c.LayoutSide = "mitte"; c.LayoutColumns = 3;
            c.Widgets[0].Height = 400; c.Widgets.Reverse();
            c.Save();
            var d = Config.Load();
            Check("Anordnung: gespeicherte Werte sind feste Schlüssel, nicht die angezeigten Texte", string.Join(",", Arranger.Sides) == "rechts,links,mitte"
                  && File.ReadAllText(Path.Combine(dir, "config.txt")).Contains("layoutSide=mitte"), string.Join(",", Arranger.Sides));
            Check("Anordnung gespeichert", d.Layout == "block" && d.LayoutSide == "mitte" && d.LayoutColumns == 3, d.Layout + " " + d.LayoutSide + " " + d.LayoutColumns);
            Check("Reihenfolge der Liste gespeichert", d.Widgets.Count == 2 && d.Widgets[0].Id == "a" && d.Widgets[1].Id == "b", d.Widgets[0].Id + d.Widgets[1].Id);
            Check("Höhe je Widget gespeichert", d.Widgets[1].Height == 400 && d.Widgets[0].Height == 0, "");
            Check("Kopie behält Anordnung und Höhe", d.Clone().Layout == "block" && d.Clone().Widgets[1].Height == 400, "");
            string text = File.ReadAllText(file);
            Check("Schlüssel in der Datei", text.Contains("layout=block") && text.Contains("layoutSide=mitte") && text.Contains("layoutColumns=3") && text.Contains("widget.b.height=400"), "");
            // ungültige Werte
            File.WriteAllText(file, "version=2\r\nlayout=diagonal\r\nlayoutSide=oben\r\nlayoutColumns=99\r\nwidget.a.kind=exams\r\nwidget.a.height=5\r\nwidget.b.kind=exams\r\nwidget.b.height=99999\r\nwidget.c.kind=exams\r\nwidget.c.height=-3\r\n", new UTF8Encoding(false));
            var e = Config.Load();
            Check("ungültig: frei, rechts, höchstens 6 Spalten", e.Layout == "frei" && e.LayoutSide == "rechts" && e.LayoutColumns == 6, e.Layout + " " + e.LayoutSide + " " + e.LayoutColumns);
            Check("Höhe begrenzt, negativ = nach Inhalt", e.Widgets[0].Height == Config.MinHeight && e.Widgets[1].Height == Config.MaxHeight && e.Widgets[2].Height == 0,
                  e.Widgets[0].Height + " " + e.Widgets[1].Height + " " + e.Widgets[2].Height);
            // Größe je Widget und Bildschirm der Anordnung (GU-8)
            Check("Größe: ohne gespeicherten Wert 100, Bildschirm: Hauptbildschirm", c.Widgets[0].Scale == 100 && c.Widgets[1].Scale == 100 && c.Screen == "" && c.ScreenNr == 0, c.Widgets[0].Scale + " " + c.Screen);
            c.Widgets[0].Scale = 85; c.Widgets[1].Scale = 130; c.Screen = "2560x1440+1920+0"; c.ScreenNr = 2;
            c.Save();
            var g = Config.Load();
            Check("Größe und Bildschirm gespeichert", g.Widgets[0].Scale == 85 && g.Widgets[1].Scale == 130 && g.Screen == "2560x1440+1920+0" && g.ScreenNr == 2 && g.Clone().Widgets[0].Scale == 85
                  && File.ReadAllText(file).Contains("widget.a.scale=85") && File.ReadAllText(file).Contains("screen=2560x1440+1920+0") && File.ReadAllText(file).Contains("screenNr=2"), g.Screen);
            File.WriteAllText(file, "version=2\r\nscreen= 1920x1080-1920+0 \r\nscreenNr=-4\r\nwidget.a.kind=exams\r\nwidget.a.scale=87\r\nwidget.b.kind=exams\r\nwidget.b.scale=1000\r\nwidget.c.kind=exams\r\nwidget.c.scale=abc\r\nwidget.d.kind=exams\r\nwidget.d.scale=82.5\r\nwidget.e.kind=exams\r\nwidget.e.scale=NaN\r\n", new UTF8Encoding(false));
            var h = Config.Load();
            Check("Größe: auf den nächsten Fünfer, begrenzt, Nicht-Zahlen ergeben 100", h.Widgets[0].Scale == 85 && h.Widgets[1].Scale == 130 && h.Widgets[2].Scale == 100 && h.Widgets[3].Scale == 85 && h.Widgets[4].Scale == 100,
                  h.Widgets[0].Scale + " " + h.Widgets[1].Scale + " " + h.Widgets[2].Scale + " " + h.Widgets[3].Scale + " " + h.Widgets[4].Scale);
            Check("Bildschirm: Leerzeichen weg, negative Nummer ergibt 0", h.Screen == "1920x1080-1920+0" && h.ScreenNr == 0, h.Screen + " " + h.ScreenNr);
            var atScreen = h.Clone(); var nowScreen = h.Clone(); nowScreen.Screen = ""; var result = atScreen.Clone();
            result.KeepLayoutIfUnchanged(atScreen, nowScreen);
            Check("Dialog: ein ungeänderter Bildschirm nimmt den neueren Stand", result.Screen == "", result.Screen);
            result = atScreen.Clone(); result.Screen = "2560x1440+1920+0"; result.KeepLayoutIfUnchanged(atScreen, nowScreen);
            Check("Dialog: ein geänderter Bildschirm bleibt", result.Screen == "2560x1440+1920+0", result.Screen);
        }
        finally
        {
            Config.DirOverride = null;
            try { Directory.Delete(dir, true); } catch { }
        }
    }
}
