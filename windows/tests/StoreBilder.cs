// Bildschirmfotos für die Liste im Microsoft Store (GU-5): die Widgets des Desktops, gezeichnet vom echten Painter mit den fiktiven Daten des
// Mock-Servers (SI-7), auf eine Fläche von 1920 × 1080 gesetzt, hell und dunkel, je Design. Der Store verlangt mindestens ein Bild ab 1366 × 768.
// Nur mit STUNDENPLAN_STOREBILDER (Ordner) werden die PNG geschrieben (Ablauf „Windows-Paket“, Artefakt „windows-store-bilder“); sonst wird nur
// gezeichnet und geprüft. Die Unterlage ist ein einfacher Farbverlauf, kein nachgemaltes Windows: keine Taskleiste, kein Startmenü, kein Board.
using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.IO;
using StundenplanWidget;

partial class T
{
    const int StoreBreite = 1920, StoreHoehe = 1080, StoreRand = 64, StoreLuecke = 40;
    const float StoreSkalierung = 1.5f;   // wie ein Laptop mit 150 %

    /// Die Bilder: Dateiname, Design, Widgets in der Reihenfolge, in der die Spalten gefüllt werden.
    static readonly string[][] StoreBilderListe = {
        new string[] { "standard", "timetable", "next", "exams", "homework", "absences", "overview" },
        new string[] { "weltraum", "overview", "timetable", "next", "messages", "exams" },
        new string[] { "saisonal", "timetable", "next", "homework", "classreg", "exams", "absences" },
    };

    static Bitmap StoreWidget(Board board, string art, bool dark)
    {
        var def = BilderWidget(art);
        def.Compact = WidgetDef.CompactDefault(art);
        board.Cfg.Theme = dark ? "dark" : "light";
        using (var painter = new Painter(board, def, StoreSkalierung))
        {
            painter.Now = BilderZeit;
            painter.UpdateTheme(BilderZeit, !dark);
            int w = painter.S(def.Width), h;
            using (var probe = new Bitmap(1, 1))
            using (var g0 = Graphics.FromImage(probe)) h = painter.Measure(g0, w);
            var bmp = new Bitmap(w, h);
            using (var g = Graphics.FromImage(bmp)) painter.Paint(g, w, h);
            return bmp;
        }
    }

    /// Setzt die Widgets nacheinander in Spalten von oben nach unten; passt das nächste nicht mehr unter das vorige, beginnt die nächste Spalte.
    /// Ein Widget, das auch am Anfang einer leeren Spalte nicht ganz zwischen die Ränder passt (zum Beispiel das Sammelwidget), bleibt weg:
    /// nie ein abgeschnittenes Widget auf einem Bild. Die Rechtecke der gesetzten Widgets stehen in „platziert“ (für die Prüfung).
    static Bitmap StoreBild(Board board, string[] arten, bool dark, out int gesetzt, List<Rectangle> platziert)
    {
        var bmp = new Bitmap(StoreBreite, StoreHoehe, PixelFormat.Format32bppArgb);
        gesetzt = 0;
        using (var g = Graphics.FromImage(bmp))
        {
            Color oben = dark ? Color.FromArgb(20, 26, 42) : Color.FromArgb(222, 233, 246);
            Color unten = dark ? Color.FromArgb(44, 58, 92) : Color.FromArgb(160, 190, 228);
            using (var pinsel = new LinearGradientBrush(new Rectangle(0, 0, StoreBreite, StoreHoehe), oben, unten, 60f)) g.FillRectangle(pinsel, 0, 0, StoreBreite, StoreHoehe);
            int x = StoreRand, y = StoreRand, spaltenBreite = 0;
            foreach (string art in arten)
            {
                using (Bitmap w = StoreWidget(board, art, dark))
                {
                    if (w.Height > StoreHoehe - 2 * StoreRand) continue;   // zu hoch für das Bild: weglassen
                    if (y > StoreRand && y + w.Height > StoreHoehe - StoreRand) { x += spaltenBreite + StoreLuecke; y = StoreRand; spaltenBreite = 0; }
                    if (x + w.Width > StoreBreite - StoreRand) break;   // kein Platz mehr: die übrigen Widgets bleiben weg
                    g.DrawImageUnscaled(w, x, y);
                    platziert.Add(new Rectangle(x, y, w.Width, w.Height));
                    y += w.Height + StoreLuecke; spaltenBreite = Math.Max(spaltenBreite, w.Width); gesetzt++;
                }
            }
        }
        return bmp;
    }

    static void StoreBilderZeichnen()
    {
        string dir = Environment.GetEnvironmentVariable("STUNDENPLAN_STOREBILDER");
        if (!string.IsNullOrEmpty(dir)) Directory.CreateDirectory(dir);
        int bilder = 0;
        foreach (var zeile in StoreBilderListe)
        {
            string design = zeile[0];
            var arten = new string[zeile.Length - 1];
            Array.Copy(zeile, 1, arten, 0, arten.Length);
            var board = BilderBoard(design);
            foreach (bool dunkel in new[] { false, true })
            {
                int gesetzt;
                var platziert = new List<Rectangle>();
                string name = "windows-store-" + (design == "saisonal" ? "herbst" : design) + (dunkel ? "-dunkel" : "-hell");
                using (Bitmap bmp = StoreBild(board, arten, dunkel, out gesetzt, platziert))
                {
                    Check("Store-Bild " + name + ": " + StoreBreite + "x" + StoreHoehe + " (mindestens 1366x768) mit mindestens vier Widgets", bmp.Width >= 1366 && bmp.Height >= 768 && gesetzt >= 4, gesetzt + " Widgets");
                    var innen = new Rectangle(StoreRand, StoreRand, StoreBreite - 2 * StoreRand, StoreHoehe - 2 * StoreRand);
                    bool alleInnen = true;
                    foreach (var r in platziert) if (!innen.Contains(r)) alleInnen = false;
                    Check("Store-Bild " + name + ": kein Widget ragt über den Rand oder ist abgeschnitten", alleInnen && platziert.Count == gesetzt, platziert.Count + " Widgets");
                    var farben = new HashSet<int>();
                    for (int y = 0; y < bmp.Height; y += 7) for (int x = 0; x < bmp.Width; x += 7) farben.Add(bmp.GetPixel(x, y).ToArgb());
                    Check("Store-Bild " + name + ": nicht leer", farben.Count > 50, farben.Count + " Farben");
                    if (!string.IsNullOrEmpty(dir)) bmp.Save(Path.Combine(dir, name + ".png"), ImageFormat.Png);
                }
                bilder++;
            }
        }
        Check("Store-Bilder: sechs, hell und dunkel", bilder == 6, bilder + " Bilder");
    }
}
