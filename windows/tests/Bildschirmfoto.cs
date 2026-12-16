// Bildschirmfotos: das Einstellungsfenster (Abschnitt „Design“ mit „Feste“) und das Menü eines Widgets, aufgenommen vom
// Desktop, auf dem die Tests laufen (in der CI der Desktop des Windows-Rechners). Das echte Programm (der Test-Build mit
// MOCK) läuft gegen den Mock-Server aus tools/mock_untis.py, in einem eigenen Ordner (Config.DirOverride); es gibt nur
// fiktive Daten (SI-7), nichts vom Rechner des Besitzers. Mit STUNDENPLAN_BILDER landen die PNG dort (Artefakt
// „windows-bilder“), die ganzen Bildschirme im Unterordner roh. Den Desktop fotografiert nur die CI (GITHUB_ACTIONS);
// sonst, auch bei einem lokalen Lauf auf einem echten Desktop, nie. Geht das
// Foto nicht (kein Desktop, schwarzes Bild) oder läuft der Test woanders, zeichnet DrawToBitmap die Fenster; welcher Weg es war, steht in der Ausgabe.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Imaging;
using System.IO;
using System.Threading;
using System.Windows.Forms;
using StundenplanWidget;

/// Eine einfarbige Unterlage hinter dem Menü: Auf dem Desktop der CI liegen sonst Fenster der Runner-Software dahinter.
class Unterlage : Form
{
    public Unterlage(Rectangle r)
    {
        FormBorderStyle = FormBorderStyle.None; StartPosition = FormStartPosition.Manual; ShowInTaskbar = false;
        BackColor = Color.White; Bounds = r;
    }
    protected override bool ShowWithoutActivation { get { return true; } }
}

partial class T
{
    static void Pump(int ms)
    {
        DateTime end = DateTime.Now.AddMilliseconds(ms);
        while (DateTime.Now < end) { Application.DoEvents(); Thread.Sleep(15); }
    }

    static bool PumpUntil(Func<bool> ok, int ms)
    {
        DateTime end = DateTime.Now.AddMilliseconds(ms);
        while (DateTime.Now < end) { Application.DoEvents(); if (ok()) return true; Thread.Sleep(15); }
        return ok();
    }

    static void FindAll<X>(Control c, List<X> found) where X : Control
    {
        foreach (Control k in c.Controls) { X x = k as X; if (x != null) found.Add(x); FindAll(k, found); }
    }

    /// Mehr als ein paar Farben auf einem Raster: ein leeres oder schwarzes Bild ist kein Bildschirmfoto.
    static bool HatInhalt(Bitmap bmp)
    {
        var colors = new HashSet<int>();
        for (int y = 0; y < bmp.Height; y += 3) for (int x = 0; x < bmp.Width; x += 3) colors.Add(bmp.GetPixel(x, y).ToArgb());
        return colors.Count >= 6;
    }

    /// Das Rechteck (Bildschirmkoordinaten) vom Desktop fotografieren; ohne brauchbares Foto die Fenster mit DrawToBitmap zeichnen.
    static Bitmap Foto(Rectangle r, string name, bool desktop, out string weg, params Control[] fenster)
    {
        r.Intersect(Screen.PrimaryScreen.Bounds);
        string grund = "";
        try
        {
            // Den Desktop fotografiert nur die CI oder ein eigener Xvfb (siehe DesktopErlaubt): auf einem Rechner mit echten Fenstern zeichnet DrawToBitmap nur unsere eigenen.
            if (!desktop) throw new InvalidOperationException("nicht in der CI");
            var bmp = new Bitmap(r.Width, r.Height);
            using (var g = Graphics.FromImage(bmp)) g.CopyFromScreen(r.Location, Point.Empty, r.Size);
            if (HatInhalt(bmp)) { weg = "Bildschirmfoto"; return bmp; }
            bmp.Dispose();
            grund = "das Foto war leer";
        }
        catch (Exception ex) { grund = ex.GetType().Name + ": " + ex.Message; }
        Console.WriteLine("INFO " + name + ": kein Bildschirmfoto (" + grund + "), DrawToBitmap");
        var res = new Bitmap(r.Width, r.Height);
        using (var g = Graphics.FromImage(res))
        {
            g.Clear(SystemColors.Control);
            foreach (Control c in fenster)
            {
                Point o = c.PointToScreen(Point.Empty);
                using (var one = new Bitmap(Math.Max(1, c.ClientSize.Width), Math.Max(1, c.ClientSize.Height)))
                {
                    c.DrawToBitmap(one, new Rectangle(Point.Empty, one.Size));
                    g.DrawImageUnscaled(one, o.X - r.X, o.Y - r.Y);
                }
            }
        }
        weg = "DrawToBitmap";
        return res;
    }

    static string BilderOrdner(string unter)
    {
        string dir = Environment.GetEnvironmentVariable("STUNDENPLAN_BILDER");
        if (string.IsNullOrEmpty(dir)) return null;
        dir = string.IsNullOrEmpty(unter) ? dir : Path.Combine(dir, unter);
        Directory.CreateDirectory(dir);
        return dir;
    }

    static void Speichern(Bitmap bmp, string unter, string name)
    {
        string dir = BilderOrdner(unter);
        if (dir != null) bmp.Save(Path.Combine(dir, name + ".png"), ImageFormat.Png);
    }

    /// Ein Foto des ganzen Bildschirms, nur zum Nachsehen, wenn etwas nicht stimmt.
    /// Den Desktop fotografieren wir nur in der CI (GITHUB_ACTIONS, SI-7): ein lokaler Lauf mit STUNDENPLAN_BILDER auf einem echten
    /// Desktop würde sonst den ganzen Bildschirm fotografieren.
    static bool DesktopErlaubt(string githubActions) { return !string.IsNullOrEmpty(githubActions); }

    static bool InDerCi()
    {
        return DesktopErlaubt(Environment.GetEnvironmentVariable("GITHUB_ACTIONS"));
    }

    static void Rohbild(string name, bool desktop)
    {
        if (!desktop) return;
        try
        {
            Rectangle s = Screen.PrimaryScreen.Bounds;
            using (var bmp = new Bitmap(s.Width, s.Height))
            {
                using (var g = Graphics.FromImage(bmp)) g.CopyFromScreen(s.Location, Point.Empty, s.Size);
                Speichern(bmp, "roh", name);
            }
        }
        catch (Exception ex) { Console.WriteLine("INFO Rohbild " + name + ": " + ex.Message); }
    }

    /// Der Desktop wird nur in der CI fotografiert, sonst zeichnet DrawToBitmap und es entsteht kein Rohbild.
    static void DesktopRegeln()
    {
        Check("Desktop-Foto: GITHUB_ACTIONS erlaubt es", DesktopErlaubt("true"), "");
        Check("Desktop-Foto: ohne GITHUB_ACTIONS (echter Desktop) erlaubt es nicht", !DesktopErlaubt(null) && !DesktopErlaubt(""), "");

        string dir = Path.Combine(Path.GetTempPath(), "spw-roh-" + Guid.NewGuid().ToString("N"));
        string vorher = Environment.GetEnvironmentVariable("STUNDENPLAN_BILDER");
        Environment.SetEnvironmentVariable("STUNDENPLAN_BILDER", dir);
        try
        {
            Rohbild("probe", false);
            Check("Desktop-Foto: ohne Erlaubnis schreibt Rohbild nichts", !Directory.Exists(dir) || Directory.GetFileSystemEntries(dir, "*", SearchOption.AllDirectories).Length == 0, "");
            string weg;
            using (Bitmap bmp = Foto(new Rectangle(0, 0, 40, 40), "Probe", false, out weg)) { }
            Check("Desktop-Foto: ohne Erlaubnis zeichnet Foto mit DrawToBitmap", weg == "DrawToBitmap", weg);
        }
        finally
        {
            Environment.SetEnvironmentVariable("STUNDENPLAN_BILDER", vorher);
            try { Directory.Delete(dir, true); } catch { }
        }
    }

    /// Ob nichts im Reiter über dessen rechten Rand hinausragt.
    static bool RechtsOk(Control seite)
    {
        foreach (Control c in seite.Controls) if (c.Right > seite.ClientSize.Width) return false;
        return true;
    }

    static void Bildschirmfotos()
    {
        string dir = Path.Combine(Path.GetTempPath(), "spw-fotos-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(dir);
        Config.DirOverride = dir;
        WidgetApp app = null;
        SettingsForm einstellungen = null;
        try
        {
            // Eigene Einstellungen: ein Zugang auf den Mock-Server, helles Grunddesign, Standard-Design, kein Fest.
            MockConfig("reset=1");
            MockConfig("bilder=1&heute=20261109");
            var cfg = new Config();
            var a = new Account(); a.Id = "a1"; a.Server = Mock; a.School = "gym-musterstadt"; a.User = "eltern"; a.Password = "geheim";
            cfg.Accounts.Add(a);
            cfg.Theme = "light"; cfg.Design = "standard";
            cfg.Save();
            Check("Bildschirmfotos: eigener Ordner statt %APPDATA%", Config.Dir == dir, Config.Dir);

            Rectangle schirm = Screen.PrimaryScreen.Bounds;
            Console.WriteLine("INFO Bildschirm " + schirm.Width + "x" + schirm.Height + ", Arbeitsbereich " + Screen.PrimaryScreen.WorkingArea.Width + "x" + Screen.PrimaryScreen.WorkingArea.Height);
            app = new WidgetApp();
            bool geladen = PumpUntil(delegate { return !app.Loading && app.AllKids().Count > 0; }, 20000);
            Check("Bildschirmfotos: das Programm hat die Kinder aus dem Mock geladen", geladen, app.AllKids().Count + " Kinder");
            Pump(500);

            // ---- Einstellungsfenster: je Reiter ein Bild bei 100 % und bei 150 % Skalierung des Systems (die Schrift 13,5 statt 9 pt), ohne Rollen
            var bildschirme = new List<Bildschirm>
            {
                new Bildschirm(1366, 768, 0, 0, true, 100, new Box(0, 0, 1366, 720)),
                new Bildschirm(2560, 1440, 1366, 0, false, 150, new Box(1366, 0, 2560, 1400))
            };
            string[] reiterNamen = { "zugaenge", "widgets", "anordnung", "design", "allgemein" };
            foreach (float pt in new[] { 9f, 13.5f })
            {
                string skala = pt > 9f ? "150" : "100";
                float faktor = pt / 9f;
                einstellungen = new SettingsForm(app.Cfg, app.States, bildschirme, pt);
                einstellungen.Show();
                einstellungen.Activate();
                Pump(800);
                TabControl tabs = einstellungen.Reiter;
                Check("Einstellungen " + skala + " %: fünf Reiter, der Dialog rollt nicht", tabs.TabCount == 5 && !einstellungen.AutoScroll && !einstellungen.HorizontalScroll.Visible && !einstellungen.VerticalScroll.Visible,
                      tabs.TabCount + " Reiter, AutoScroll " + einstellungen.AutoScroll);
                // Auf 1366 × 768 bleibt unten die Taskleiste (48 Punkte × Skalierung): so viel Höhe hat der Dialog höchstens
                int hoechst = 768 - (int)Math.Round(48 * faktor);
                Check("Einstellungen " + skala + " %: das Fenster passt auf 1366 × 768 (" + einstellungen.Width + " × " + einstellungen.Height + ", höchstens 1366 × " + hoechst + ")",
                      einstellungen.Width <= 1366 && einstellungen.Height <= hoechst, einstellungen.Width + "x" + einstellungen.Height);
                for (int t = 0; t < tabs.TabCount; t++)
                {
                    tabs.SelectedIndex = t;
                    Pump(400);
                    TabPage seite = tabs.TabPages[t];
                    int unterkante = 0;
                    foreach (Control c in seite.Controls) unterkante = Math.Max(unterkante, c.Bottom);
                    Check("Einstellungen " + skala + " %, Reiter " + reiterNamen[t] + ": der Inhalt passt in den Reiter (" + unterkante + " von " + seite.ClientSize.Height + ")", unterkante <= seite.ClientSize.Height, "");
                    Check("Einstellungen " + skala + " %, Reiter " + reiterNamen[t] + ": nichts ragt zur Seite hinaus", seite.Controls.Count > 0 && RechtsOk(seite), "");
                    einstellungen.Activate();
                    Rohbild("einstellungen_" + reiterNamen[t] + "_" + skala, InDerCi());
                    Point o = einstellungen.PointToScreen(Point.Empty);
                    var r = new Rectangle(o.X, o.Y, einstellungen.ClientSize.Width, einstellungen.ClientSize.Height);
                    string weg;
                    using (Bitmap bmp = Foto(r, "Einstellungen " + reiterNamen[t], InDerCi(), out weg, einstellungen))
                    {
                        Check("Bild Einstellungen " + skala + " %, Reiter " + reiterNamen[t] + ": aufgenommen (" + weg + ")", bmp.Width >= 300 && bmp.Height >= 150 && HatInhalt(bmp), bmp.Width + "x" + bmp.Height);
                        // Bei 100 % gelten die Namen wie bisher (windows-einstellung_design-standard-hell steht auf der Website), bei 150 % mit Zusatz
                        Speichern(bmp, "", "windows-einstellung_" + reiterNamen[t] + (skala == "150" ? "_150" : "") + "-standard-hell");
                    }
                }
                einstellungen.Close(); einstellungen.Dispose(); einstellungen = null;
                Pump(300);
            }

            // ---- Menü eines Widgets mit geöffnetem „Widget hinzufügen“
            WidgetForm widget = null;
            foreach (Form f in Application.OpenForms) { WidgetForm w = f as WidgetForm; if (w != null) widget = w; }
            Check("Menü: ein Widget-Fenster ist offen", widget != null, "");
            if (widget != null)
            {
                ContextMenuStrip menue = widget.ContextMenuStrip;
                var unterlage = new Unterlage(new Rectangle(schirm.Left + 40, schirm.Top + 40, 560, 480));   // hoch genug für das Menü mit Größe (GU-8)
                unterlage.Show();
                Pump(300);
                menue.Show(new Point(schirm.Left + 60, schirm.Top + 60));
                Pump(500);
                ToolStripMenuItem hinzu = null;
                foreach (ToolStripItem it in menue.Items) if (it.Text == Texte.MenueWidgetHinzufuegen) hinzu = it as ToolStripMenuItem;
                if (hinzu != null) hinzu.ShowDropDown();
                Pump(600);
                Console.WriteLine("INFO Menü sichtbar: " + menue.Visible + ", Untermenü sichtbar: " + (hinzu != null && hinzu.DropDown.Visible));
                Rohbild("menue", InDerCi());
                Rectangle ru = menue.Bounds;
                var fenster = new List<Control>(); fenster.Add(menue);
                if (hinzu != null && hinzu.DropDown.Visible) { ru = Rectangle.Union(ru, hinzu.DropDown.Bounds); fenster.Add(hinzu.DropDown); }
                ru.Inflate(10, 10);
                string weg;
                using (Bitmap bmp = Foto(ru, "Menü", InDerCi(), out weg, fenster.ToArray()))
                {
                    Check("Bild Menü: aufgenommen (" + weg + ")", menue.Visible && hinzu != null && hinzu.DropDown.Visible && bmp.Width >= 200 && bmp.Height >= 150 && HatInhalt(bmp), bmp.Width + "x" + bmp.Height);
                    Speichern(bmp, "", "windows-menu-standard-hell");
                }
                menue.Close();
                unterlage.Close(); unterlage.Dispose();
            }
        }
        finally
        {
            if (einstellungen != null) { try { einstellungen.Close(); einstellungen.Dispose(); } catch { } }
            if (app != null) { try { app.Exit(); } catch { } }
            for (int i = 0; i < 5; i++)   // das Programm kann den Mock noch kurz halten
            {
                try { MockConfig("reset=1"); break; }
                catch (Exception ex) { Console.WriteLine("INFO Mock zurücksetzen, Versuch " + (i + 1) + ": " + ex.Message); Pump(500); }
            }
            Config.DirOverride = null;
            try { Directory.Delete(dir, true); } catch { }
        }
    }
}
