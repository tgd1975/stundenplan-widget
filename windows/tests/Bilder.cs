// Bilder: jede Widget-Art hell und dunkel in eine Bitmap gezeichnet (Sicherheitsnetz für den Umbau und Nachweis der CI).
// Mit STUNDENPLAN_BILDER (ci.cmd setzt es auf windows\tests\bilder) landen die PNG dort, die CI lädt sie als Artefakt
// „windows-bilder“ hoch; ohne die Variable wird nur gezeichnet und geprüft. Daten: fiktive aus tools/mock_untis.py.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Imaging;
using System.IO;
using StundenplanWidget;

partial class T
{
    /// Ein Montag mit Entfall, Vertretung, Raumänderung und Prüfung im Mock (bilder=1); 9:50 Uhr: die dritte Stunde beginnt (läuft), wie in allen Bildläufen.
    static readonly DateTime BilderZeit = new DateTime(2026, 11, 9, 9, 50, 0);

    static Board BilderBoard(string design)
    {
        MockConfig("reset=1");
        MockConfig("bilder=1&ueberfaellig=1&heute=20261109");
        AccountData data = UntisClient.FetchAccount(Mock, "gym-musterstadt", "eltern", "geheim", "", BilderZeit.Date);
        MockConfig("reset=1");
        data.FetchedAt = new DateTime(2026, 11, 9, 9, 50, 0);   // „Stand 09:50“ in jedem Bild gleich
        var cfg = new Config();
        var a = new Account(); a.Id = "a1"; a.Server = "bilder.example"; a.School = "gym-musterstadt"; a.User = "eltern"; a.Password = "x";
        cfg.Accounts.Add(a);
        cfg.Design = design;
        var board = new Board(cfg);
        board.States[a.Id] = data;
        return board;
    }

    static WidgetDef BilderWidget(string kind)
    {
        var w = new WidgetDef(); w.Id = "w1"; w.Kind = kind; w.Width = 300;
        return w;
    }

    /// Zeichnet ein Widget in eine Bitmap, prüft sie und schreibt sie, wenn ein Ordner angegeben ist. Gibt die Bitmap zurück.
    static Bitmap BilderZeichnen(string name, Board board, WidgetDef def, bool dark) { return BilderZeichnen(name, board, def, dark, BilderZeit); }

    /// Wie oben, aber zu einer anderen Uhrzeit (am 9. November: „Nächste Stunde“ in der Pause und nach der letzten Stunde).
    static Bitmap BilderZeichnen(string name, Board board, WidgetDef def, bool dark, DateTime at)
    {
        board.Cfg.Theme = dark ? "dark" : "light";
        string dir = Environment.GetEnvironmentVariable("STUNDENPLAN_BILDER");
        using (var painter = new Painter(board, def, 1f))
        {
            painter.Now = at;
            painter.UpdateTheme(at, !dark);
            int w = 300, h;
            using (var probe = new Bitmap(1, 1))
            using (var g0 = Graphics.FromImage(probe)) h = painter.Measure(g0, w);
            var bmp = new Bitmap(w, h);
            using (var g = Graphics.FromImage(bmp)) painter.Paint(g, w, h);
            var colors = new HashSet<int>();
            for (int y = 0; y < h; y += 2) for (int x = 0; x < w; x += 2) colors.Add(bmp.GetPixel(x, y).ToArgb());
            Check("Bild " + name + ": gezeichnet", h > 90 && colors.Count >= 4, w + "x" + h + ", " + colors.Count + " Farben");
            if (!string.IsNullOrEmpty(dir))
            {
                Directory.CreateDirectory(dir);
                bmp.Save(Path.Combine(dir, name + ".png"), ImageFormat.Png);
            }
            return bmp;
        }
    }

    static void Bilder()
    {
        string[][] arten = {
            new string[] { "timetable", "stundenplan" }, new string[] { "next", "naechste" }, new string[] { "homework", "hausuebungen" },
            new string[] { "exams", "tests" }, new string[] { "classreg", "klassenbuch" },
            new string[] { "absences", "abwesenheiten" }, new string[] { "messages", "mitteilungen" },
            new string[] { "all", "sammelwidget" }, new string[] { "overview", "uebersicht" } };
        var board = BilderBoard("standard");
        foreach (var art in arten)
        {
            var widget = BilderWidget(art[0]);
            widget.Compact = WidgetDef.CompactDefault(art[0]);   // das Sammelwidget kompakt, wie App.NewWidgetDef es neu anlegt
            Bitmap hell = BilderZeichnen("windows-" + art[1] + "-standard-hell", board, widget, false);
            Bitmap dunkel = BilderZeichnen("windows-" + art[1] + "-standard-dunkel", board, widget, true);
            Check("Bild " + art[1] + ": hell und dunkel unterscheiden sich", Brightness(hell.GetPixel(2, 2)) > Brightness(dunkel.GetPixel(2, 2)) + 100,
                  Brightness(hell.GetPixel(2, 2)) + " / " + Brightness(dunkel.GetPixel(2, 2)));
            hell.Dispose(); dunkel.Dispose();
        }
        // Kompakte Sicht, Hausübungen mit überfälligen und der Stundenplan bei knapper Höhe (die laufende Stunde steht oben)
        var kompakt = BilderWidget("timetable"); kompakt.Compact = true;
        var ueberfaellig = BilderWidget("homework"); ueberfaellig.Overdue = true;
        var eng = BilderWidget("timetable"); eng.Height = 230;
        var besonders = new Dictionary<string, WidgetDef>();
        besonders["stundenplan_kompakt"] = kompakt; besonders["hausuebungen_ueberfaellig"] = ueberfaellig; besonders["stundenplan_laufende_stunde"] = eng;
        foreach (var kv in besonders)
        {
            BilderZeichnen("windows-" + kv.Key + "-standard-hell", board, kv.Value, false).Dispose();
            BilderZeichnen("windows-" + kv.Key + "-standard-dunkel", board, kv.Value, true).Dispose();
        }
        // „Nächste Stunde“ in der Pause (nach der dritten Stunde, die vierte entfällt) und nach der letzten Stunde
        foreach (var zeit in new KeyValuePair<string, DateTime>[] {
            new KeyValuePair<string, DateTime>("naechste_pause", new DateTime(2026, 11, 9, 10, 40, 0)),
            new KeyValuePair<string, DateTime>("naechste_schluss", new DateTime(2026, 11, 9, 18, 0, 0)) })
        {
            BilderZeichnen("windows-" + zeit.Key + "-standard-hell", board, BilderWidget("next"), false, zeit.Value).Dispose();
            BilderZeichnen("windows-" + zeit.Key + "-standard-dunkel", board, BilderWidget("next"), true, zeit.Value).Dispose();
        }
        // Farbvorlagen und Jahreszeit (am 9. November: Herbst) am Stundenplan
        foreach (string design in new string[] { "weltraum", "goth", "saisonal" })
        {
            var b = BilderBoard(design);
            string name = design == "saisonal" ? "herbst" : design;
            BilderZeichnen("windows-stundenplan-" + name + "-hell", b, BilderWidget("timetable"), false).Dispose();
            BilderZeichnen("windows-stundenplan-" + name + "-dunkel", b, BilderWidget("timetable"), true).Dispose();
        }
    }

    static int Brightness(Color c) { return c.R + c.G + c.B; }
}
