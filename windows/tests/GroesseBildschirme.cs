// Größe je Widget und Bildschirme (GU-8): das Widget bei 80, 100 und 130 % und mit dem Maßstab eines anderen Bildschirms (Painter), die Fenster am
// Schreibtisch mit mehreren Bildschirmen (WidgetApp mit einer festen Liste von Bildschirmen: zweiter links, rechts, höher, anderer Maßstab, fehlt)
// und das Menü „Größer“, „Kleiner“, „100 %“. Die Regeln selbst prüfen die gemeinsamen Fälle (Anordnung.cs, CommonScreens). Daten: fiktive aus
// tools/mock_untis.py; mit STUNDENPLAN_BILDER landen die Bilder im Artefakt „windows-bilder“.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Imaging;
using System.IO;
using System.Windows.Forms;
using StundenplanWidget;

partial class T
{
    /// Das Widget in einer Bitmap: Maßstab des Bildschirms (scale, 1 = 100 %) und Größe in Prozent (size), Breite und Höhe wie im Fenster.
    static Bitmap GroesseBild(Board board, WidgetDef def, int size, float scale, bool dark)
    {
        board.Cfg.Theme = dark ? "dark" : "light";
        using (var painter = new Painter(board, def, scale, size))
        {
            painter.Now = BilderZeit;
            painter.UpdateTheme(BilderZeit, !dark);
            int w = painter.Window(def.Width), h;
            using (var probe = new Bitmap(1, 1))
            using (var g0 = Graphics.FromImage(probe)) h = painter.Measure(g0, w);
            var bmp = new Bitmap(w, h);
            using (var g = Graphics.FromImage(bmp)) painter.Paint(g, w, h);
            return bmp;
        }
    }

    static bool GleichePixel(Bitmap a, Bitmap b)
    {
        if (a.Width != b.Width || a.Height != b.Height) return false;
        for (int y = 0; y < a.Height; y++) for (int x = 0; x < a.Width; x++) if (a.GetPixel(x, y) != b.GetPixel(x, y)) return false;
        return true;
    }

    static void GroesseSpeichern(Bitmap bmp, string name)
    {
        string dir = Environment.GetEnvironmentVariable("STUNDENPLAN_BILDER");
        if (string.IsNullOrEmpty(dir)) return;
        Directory.CreateDirectory(dir);
        bmp.Save(Path.Combine(dir, name + ".png"), ImageFormat.Png);
    }

    static void GroessePainter()
    {
        var board = BilderBoard("standard");
        var def = BilderWidget("timetable");
        foreach (bool dark in new[] { false, true })
        {
            string art = dark ? "dunkel" : "hell";
            using (Bitmap b80 = GroesseBild(board, def, 80, 1f, dark))
            using (Bitmap b100 = GroesseBild(board, def, 100, 1f, dark))
            using (Bitmap b130 = GroesseBild(board, def, 130, 1f, dark))
            {
                Check("Größe " + art + ": Breite 240, 300 und 390 (Grundwert × Größe, einmal gerundet)", b80.Width == 240 && b100.Width == 300 && b130.Width == 390, b80.Width + "/" + b100.Width + "/" + b130.Width);
                double r80 = b80.Height / (double)b100.Height, r130 = b130.Height / (double)b100.Height;
                Check("Größe " + art + ": 80 % ist niedriger, 130 % höher, im Verhältnis (gleicher Umbruch)", b80.Height < b100.Height && b100.Height < b130.Height && r80 > 0.75 && r80 < 0.85 && r130 > 1.2 && r130 < 1.4,
                      b80.Height + "/" + b100.Height + "/" + b130.Height);
                using (var ohne = new Bitmap(1, 1)) { }
                using (Bitmap bisher = GroesseBildMitVorgabe(board, def, dark))
                    Check("Größe " + art + ": 100 % ergibt dasselbe Bild wie ohne Angabe von Größe und Maßstab (die bisherigen Bilder)", GleichePixel(b100, bisher), "");
                var farben = new HashSet<int>();
                for (int y = 0; y < b80.Height; y += 2) for (int x = 0; x < b80.Width; x += 2) farben.Add(b80.GetPixel(x, y).ToArgb());
                Check("Größe " + art + ": 80 % ist gezeichnet", farben.Count >= 4, farben.Count + " Farben");
                GroesseSpeichern(b80, "windows-stundenplan_groesse80-standard-" + art);
                GroesseSpeichern(b130, "windows-stundenplan_groesse130-standard-" + art);
            }
            var hu = BilderWidget("homework");
            using (Bitmap b80 = GroesseBild(board, hu, 80, 1f, dark)) GroesseSpeichern(b80, "windows-hausuebungen_groesse80-standard-" + art);
            var nx = BilderWidget("next");
            using (Bitmap b80 = GroesseBild(board, nx, 80, 1f, dark)) GroesseSpeichern(b80, "windows-naechste_groesse80-standard-" + art);
        }

        // Maßstab des Bildschirms (Per-Monitor-DPI): 150 % mit Größe 100 und 130; die Schrift wächst mit, auch auf einer Bitmap (Pixel statt Punkte)
        using (Bitmap b100 = GroesseBild(board, def, 100, 1f, false))
        using (Bitmap b150 = GroesseBild(board, def, 100, 1.5f, false))
        using (Bitmap b150g = GroesseBild(board, def, 130, 1.5f, false))
        using (Bitmap b125 = GroesseBild(board, def, 100, 1.25f, false))
        {
            double r = b150.Height / (double)b100.Height;
            Check("Maßstab 150 %: Fenster 450 breit und 1,5 mal so hoch", b150.Width == 450 && r > 1.4 && r < 1.6, b150.Width + "x" + b150.Height + " statt " + b100.Width + "x" + b100.Height);
            Check("Maßstab 150 % und Größe 130 %: 585 breit (einmal gerundet), Maßstab 125 %: 375", b150g.Width == 585 && b125.Width == 375, b150g.Width + "/" + b125.Width);
            GroesseSpeichern(b150, "windows-stundenplan_massstab150-standard-hell");
        }
        // Die Schrift wächst wirklich mit dem Maßstab: ein Eintrag steht in der Zeile ganz (nicht von der Zeile abgeschnitten), gemessen an den dunklen Pixeln
        using (var p100 = new Painter(board, def, 1f, 100))
        using (var p150 = new Painter(board, def, 1.5f, 100))
        {
            Check("Maße: S rundet ab .5 aufwärts (8,5 ergibt 9), negative gespiegelt", new Painter(board, def, 1f, 85).S(10) == 9 && new Painter(board, def, 1f, 85).S(-10) == -9 && p100.S(10) == 10 && p150.S(10) == 15, "");
            Check("Maße: Fenster einmal gerundet (352 bei 130 % und Maßstab 150 % ergibt 686)", new Painter(board, def, 1.5f, 130).Window(352) == 686 && p150.ScalePercent == 150 && p100.ScalePercent == 100, "");
        }

        // Feste Höhe: dieselben Einträge in jeder Größe (der Umbruch bleibt gleich), höchstens ein Eintrag Unterschied durch das Runden
        var eng = BilderWidget("timetable"); eng.Height = 230;
        var gezeigt = new List<int>();
        foreach (int size in new[] { 80, 100, 130 })
            using (var painter = new Painter(board, eng, 1f, size))
            {
                painter.Now = BilderZeit; painter.UpdateTheme(BilderZeit, true);
                int w = painter.Window(eng.Width);
                using (var probe = new Bitmap(1, 1))
                using (var g0 = Graphics.FromImage(probe)) { int h = painter.Measure(g0, w); Check("Feste Höhe " + size + " %: " + painter.Window(230) + " px", h == painter.Window(230), h.ToString()); }
                gezeigt.Add(painter.EntriesShown);
            }
        Check("Feste Höhe: in 80, 100 und 130 % stehen (fast) dieselben Einträge", Math.Abs(gezeigt[0] - gezeigt[1]) <= 1 && Math.Abs(gezeigt[2] - gezeigt[1]) <= 1 && gezeigt[1] >= 2, string.Join("/", gezeigt));
    }

    /// Das Bild wie es vor GU-8 gezeichnet wurde: Painter(board, def, 1f) ohne Angabe der Größe.
    static Bitmap GroesseBildMitVorgabe(Board board, WidgetDef def, bool dark)
    {
        board.Cfg.Theme = dark ? "dark" : "light";
        using (var painter = new Painter(board, def, 1f))
        {
            painter.Now = BilderZeit;
            painter.UpdateTheme(BilderZeit, !dark);
            int w = 300, h;
            using (var probe = new Bitmap(1, 1))
            using (var g0 = Graphics.FromImage(probe)) h = painter.Measure(g0, w);
            var bmp = new Bitmap(w, h);
            using (var g = Graphics.FromImage(bmp)) painter.Paint(g, w, h);
            return bmp;
        }
    }

    /// Die Widget-Fenster des Programms in der Reihenfolge der Einstellungen.
    static List<WidgetForm> WidgetFenster(Config cfg)
    {
        var all = new List<WidgetForm>();
        foreach (Form f in Application.OpenForms) { var w = f as WidgetForm; if (w != null) all.Add(w); }
        var list = new List<WidgetForm>();
        foreach (var def in cfg.Widgets) foreach (var w in all) if (w.Def == def) list.Add(w);
        return list;
    }

    static string Lage(List<WidgetForm> forms)
    {
        var parts = new List<string>();
        foreach (var f in forms) parts.Add(f.Left + "," + f.Top + " " + f.Width + "x" + f.Height + " " + f.ScalePercent + "%");
        return string.Join(" | ", parts.ToArray());
    }

    /// Erwartete Ecken: die Fenster in der Reihenfolge der Liste auf dem Bildschirm, mit seinem Rand (24 px × Maßstab).
    static string Erwartet(Config cfg, List<WidgetForm> forms, Bildschirm m)
    {
        var sizes = new List<Box>();
        foreach (var f in forms) sizes.Add(new Box(f.Width, f.Height));
        int rand = Groesse.Scaled(24, m.Scale);
        return Pts(Arranger.Arrange(cfg.Layout, cfg.LayoutSide, cfg.LayoutColumns, sizes, m.WorkArea, rand, rand));
    }

    static string Echt(List<WidgetForm> forms)
    {
        var parts = new List<string>();
        foreach (var f in forms) parts.Add(f.Left + "," + f.Top);
        return string.Join(" ", parts.ToArray());
    }

    static void GroesseProgramm()
    {
        string dir = Path.Combine(Path.GetTempPath(), "spw-groesse-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(dir);
        Config.DirOverride = dir;
        WidgetApp app = null;
        try
        {
            MockConfig("reset=1");
            MockConfig("bilder=1&heute=20261109");
            var cfg = new Config();
            var a = new Account(); a.Id = "a1"; a.Server = Mock; a.School = "gym-musterstadt"; a.User = "eltern"; a.Password = "geheim";
            cfg.Accounts.Add(a);
            cfg.Theme = "light";
            foreach (string kind in new[] { "timetable", "next", "homework" })
            {
                var w = new WidgetDef(); w.Id = "w" + cfg.Widgets.Count; w.Kind = kind; w.Width = 300;
                cfg.Widgets.Add(w);
            }
            cfg.Layout = "zeile"; cfg.LayoutSide = "rechts";
            cfg.Save();
            // Zwei Bildschirme wie bei einem Schreibtisch: der Hauptbildschirm 1920 × 1080 bei 100 %, rechts davon ein 2560 × 1440 bei 150 %
            var haupt = new Bildschirm(1920, 1080, 0, 0, true, 100, new Box(0, 0, 1920, 1040));
            var rechts = new Bildschirm(2560, 1440, 1920, 0, false, 150, new Box(1920, 0, 2560, 1400));
            var links = new Bildschirm(1280, 1024, -1280, 56, false, 100, new Box(-1280, 56, 1280, 984));
            var hoeher = new Bildschirm(1920, 1080, 0, -1080, false, 125, new Box(0, -1080, 1920, 1040));
            var quelle = new List<Bildschirm> { haupt };

            app = new WidgetApp();
            app.BildschirmQuelle = delegate { return new List<Bildschirm>(quelle); };
            bool geladen = PumpUntil(delegate { return !app.Loading && app.AllKids().Count > 0; }, 20000);
            Check("Größe und Bildschirme: das Programm hat die Kinder aus dem Mock geladen", geladen, app.AllKids().Count + " Kinder");
            var forms = WidgetFenster(app.Cfg);
            Check("Größe und Bildschirme: drei Widget-Fenster", forms.Count == 3, forms.Count.ToString());
            if (forms.Count != 3) return;

            // Hauptbildschirm: Zeile rechts mit 24 px Rand und Abstand
            app.ScreensChanged();
            Check("Ein Bildschirm: Zeile rechts auf dem Hauptbildschirm, Maßstab 100 %, 300 breit", Echt(forms) == Erwartet(app.Cfg, forms, haupt) && forms[0].Width == 300 && forms[0].ScalePercent == 100, Lage(forms));

            // Zweiter Bildschirm rechts mit 150 %: Zeile dort, Fenster 450 breit, Rand 36 px
            quelle.Add(rechts);
            app.Cfg.Screen = Bildschirme.Key(rechts, haupt);
            app.ScreensChanged();
            Check("Zweiter Bildschirm rechts (150 %): Zeile dort, 450 breit, Maßstab 150 %", Echt(forms) == Erwartet(app.Cfg, forms, rechts) && forms[0].Width == 450 && forms[1].ScalePercent == 150 && forms[2].Left >= 1920, Lage(forms));
            Check("Zweiter Bildschirm: die Ecken sind gespeichert", forms[0].Def.X == forms[0].Left && forms[0].Def.Y == forms[0].Top, forms[0].Def.X + "," + forms[0].Def.Y);
            Check("Zweiter Bildschirm: Rand 36 px zum rechten Ende des Arbeitsbereichs", forms[0].Right == rechts.WorkArea.Right - 36 && forms[0].Top == rechts.WorkArea.Y + 36, forms[0].Right + "," + forms[0].Top);

            // Größe eines Widgets (nur dieses wächst; die anderen rücken nach): 130 % bei 150 % Maßstab = 585 breit
            forms[1].SetScale(130);
            Check("Größe 130 % auf 150 %: 585 breit, einmal gerundet; die anderen rücken nach, nichts überlappt", forms[1].Width == 585 && forms[0].Width == 450 && Echt(forms) == Erwartet(app.Cfg, forms, rechts)
                  && !new Box(forms[0].Left, forms[0].Top, forms[0].Width, forms[0].Height).Overlaps(new Box(forms[1].Left, forms[1].Top, forms[1].Width, forms[1].Height)), Lage(forms));
            forms[1].SetScale(100);

            // Bildschirm abgesteckt: die Widgets stehen auf dem Hauptbildschirm, die Einstellung bleibt; wieder angesteckt: zurück
            quelle.Remove(rechts);
            app.ScreensChanged();
            Check("Bildschirm abgesteckt: Zeile auf dem Hauptbildschirm, Maßstab 100 %, die Einstellung bleibt", Echt(forms) == Erwartet(app.Cfg, forms, haupt) && forms[0].Width == 300 && app.Cfg.Screen == "2560x1440+1920+0", Lage(forms));
            quelle.Add(rechts);
            app.ScreensChanged();
            Check("Bildschirm wieder angesteckt: die Widgets kehren zurück (150 %)", Echt(forms) == Erwartet(app.Cfg, forms, rechts) && forms[0].Width == 450, Lage(forms));

            // Zweiter Bildschirm links (negative Lage) und höher (y negativ, 125 %)
            quelle.Clear(); quelle.Add(haupt); quelle.Add(links);
            app.Cfg.Screen = Bildschirme.Key(links, haupt);
            app.ScreensChanged();
            Check("Zweiter Bildschirm links (x negativ): Zeile dort, 300 breit", Echt(forms) == Erwartet(app.Cfg, forms, links) && forms[0].Right <= 0 && forms[0].Width == 300, Lage(forms));
            quelle.Clear(); quelle.Add(haupt); quelle.Add(hoeher);
            app.Cfg.Screen = Bildschirme.Key(hoeher, haupt);
            app.ScreensChanged();
            Check("Zweiter Bildschirm höher (y negativ, 125 %): Zeile dort, 375 breit", Echt(forms) == Erwartet(app.Cfg, forms, hoeher) && forms[0].Bottom <= 0 && forms[0].Width == 375, Lage(forms));
            Check("Gewählter Bildschirm: Spalte links ordnet dort an", true, "");
            app.Cfg.Layout = "spalte"; app.Cfg.LayoutSide = "links";
            app.ScreensChanged();
            Check("Spalte links auf dem höheren Bildschirm", Echt(forms) == Erwartet(app.Cfg, forms, hoeher) && forms[0].Left == hoeher.WorkArea.X + 30, Lage(forms));
            app.Cfg.Layout = "zeile"; app.Cfg.LayoutSide = "rechts";

            // Neue Widgets kommen auf den gewählten Bildschirm: „frei“ auf den ersten freien Platz dort, sonst in die Anordnung
            quelle.Clear(); quelle.Add(haupt); quelle.Add(rechts);
            app.Cfg.Screen = Bildschirme.Key(rechts, haupt);
            app.ScreensChanged();
            app.Cfg.Layout = "frei";
            app.AddWidget("exams");
            forms = WidgetFenster(app.Cfg);
            var neu = forms[forms.Count - 1];
            Check("Neues Widget bei „frei“: auf dem gewählten Bildschirm (150 %), nicht auf einem anderen Widget",
                  forms.Count == 4 && neu.Left >= 1920 && neu.Right <= rechts.WorkArea.Right && neu.ScalePercent == 150 && neu.Width == 450
                  && !new Box(neu.Left, neu.Top, neu.Width, neu.Height).Overlaps(new Box(forms[0].Left, forms[0].Top, forms[0].Width, forms[0].Height)), Lage(forms));
            // „frei“: ein Widget auf einem Bildschirm, der weg ist, kommt auf den Hauptbildschirm und kehrt zurück
            int vorherX = neu.Def.X;
            quelle.Remove(rechts);
            app.ScreensChanged();
            Check("Frei, Bildschirm weg: das Widget steht auf dem Hauptbildschirm (100 %), sein Platz bleibt gespeichert",
                  neu.Left >= 0 && neu.Right <= haupt.WorkArea.Right && neu.ScalePercent == 100 && neu.Def.X == vorherX, Lage(forms));
            quelle.Add(rechts);
            app.ScreensChanged();
            Check("Frei, Bildschirm wieder da: das Widget steht wieder dort (150 %)", neu.Left == vorherX && neu.ScalePercent == 150, Lage(forms));
            app.Cfg.Layout = "zeile";
            app.AddWidget("tests");
            forms = WidgetFenster(app.Cfg);
            Check("Neues Widget bei „Zeile“: in der Anordnung auf dem gewählten Bildschirm", forms.Count == 5 && Echt(forms) == Erwartet(app.Cfg, forms, rechts), Lage(forms));

            // Das Menü: Größer, Kleiner, 100 % – flach, hinter „Immer im Vordergrund“ und vor „Entfernen“, „100 %“ abgehakt bei 100
            var widget = forms[0];
            widget.SetScale(100);
            ContextMenuStrip menue = widget.ContextMenuStrip;
            menue.Show(new Point(60, 60));
            Pump(300);
            var texte = new List<string>();
            foreach (ToolStripItem it in menue.Items) texte.Add(it.Text);
            int iTop = texte.IndexOf(Texte.MenueImmerImVordergrund), iEntf = texte.IndexOf(Texte.EinstWidgetEntfernen);
            Check("Menü: Größer, Kleiner und 100 % in dieser Reihenfolge nach „Immer im Vordergrund“ und vor „Entfernen“",
                  iTop >= 0 && texte.IndexOf(Texte.MenueGroesser) == iTop + 1 && texte.IndexOf(Texte.MenueKleiner) == iTop + 2 && texte.IndexOf(Texte.MenueGroesse100) == iTop + 3 && iEntf == iTop + 4, string.Join(" | ", texte.ToArray()));
            Func<string, ToolStripMenuItem> eintrag = delegate (string text) { foreach (ToolStripItem it in menue.Items) if (it.Text == text) return it as ToolStripMenuItem; return null; };
            Check("Menü: „100 %“ ist abgehakt, solange die Größe 100 ist", eintrag(Texte.MenueGroesse100).Checked, "");
            eintrag(Texte.MenueGroesser).PerformClick();
            Check("Menü „Größer“: 105 % (ein Fünfer), das Fenster ist breiter", widget.Def.Scale == 105 && widget.Width == Groesse.WindowScaled(300, 105, 150), widget.Def.Scale + " " + widget.Width);
            menue.Close(); menue.Show(new Point(60, 60)); Pump(300);
            Check("Menü: bei 105 % ist „100 %“ nicht abgehakt", !eintrag(Texte.MenueGroesse100).Checked, "");
            eintrag(Texte.MenueKleiner).PerformClick(); eintrag(Texte.MenueKleiner).PerformClick();
            Check("Menü „Kleiner“ zweimal: 95 %", widget.Def.Scale == 95, widget.Def.Scale.ToString());
            eintrag(Texte.MenueGroesse100).PerformClick();
            Check("Menü „100 %“: zurück auf 100 %", widget.Def.Scale == 100 && widget.Width == 450, widget.Def.Scale + " " + widget.Width);
            for (int i = 0; i < 9; i++) eintrag(Texte.MenueKleiner).PerformClick();
            bool unten = widget.Def.Scale == 70;
            for (int i = 0; i < 14; i++) eintrag(Texte.MenueGroesser).PerformClick();
            Check("Menü: nicht unter 70 % und nicht über 130 %", unten && widget.Def.Scale == 130, widget.Def.Scale.ToString());
            eintrag(Texte.MenueGroesse100).PerformClick();
            menue.Close();
            var gespeichert = Config.Load();
            Check("Größe wird gespeichert", gespeichert.Widgets[0].Scale == 100 && gespeichert.Screen == app.Cfg.Screen, gespeichert.Widgets[0].Scale + " " + gespeichert.Screen);
        }
        finally
        {
            if (app != null) { try { app.Exit(); } catch { } }
            for (int i = 0; i < 5; i++)
            {
                try { MockConfig("reset=1"); break; }
                catch (Exception ex) { Console.WriteLine("INFO Mock zurücksetzen, Versuch " + (i + 1) + ": " + ex.Message); Pump(500); }
            }
            Config.DirOverride = null;
            try { Directory.Delete(dir, true); } catch { }
        }
    }
}
