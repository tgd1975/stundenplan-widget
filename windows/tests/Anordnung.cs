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
        }
        finally
        {
            Config.DirOverride = null;
            try { Directory.Delete(dir, true); } catch { }
        }
    }
}
