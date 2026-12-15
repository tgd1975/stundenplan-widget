// Stundenplan-Widget für Windows – das Bild einer Karte im Widget-Board (GU-4, GUE-1): der vorhandene Painter zeichnet das Widget in der
// Größe der Fläche in der Karte, in doppelter Dichte (scharf bei 150 und 200 %), als PNG.
using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.IO;

namespace StundenplanWidget
{
    public class KartenBild : IKartenZeichner
    {
        public byte[] Zeichne(Board board, WidgetDef def, KartenZustand z, bool systemHell, DateTime jetzt)
        {
            using (var painter = new Painter(board, def, KartenMasse.Dichte, KartenMasse.Schrift(z.Groesse)))
            {
                painter.Now = jetzt;
                painter.KidIndex = z.KidIndex;
                painter.Karte = z.Groesse;
                painter.UpdateTheme(jetzt, systemHell);
                int w = painter.S(def.Width);
                int h;
                using (var probe = new Bitmap(1, 1))
                using (var g0 = Graphics.FromImage(probe)) h = painter.Measure(g0, w);
                using (var bmp = new Bitmap(w, h, PixelFormat.Format32bppArgb))
                {
                    using (var g = Graphics.FromImage(bmp)) painter.Paint(g, w, h);
                    return Png(bmp);
                }
            }
        }

        public static byte[] Png(Bitmap bmp)
        {
            using (var ms = new MemoryStream())
            {
                bmp.Save(ms, ImageFormat.Png);
                return ms.ToArray();
            }
        }

        // ------------------------------------------------------------ Bilder des Pakets (Auswahl im Board, Symbole)

        /// Vorschau in der Widget-Auswahl des Systems: 300 × 304, mittlere Größe, abgerundete Ecken, außen durchsichtig (Doku „Integrate with
        /// the widget picker“). Es zeigt den Kartenkopf mit dem Namen der Art und darunter das Bild der Karte.
        public static byte[] Vorschau(string name, byte[] karte)
        {
            using (var bmp = new Bitmap(300, 304, PixelFormat.Format32bppArgb))
            using (var inhalt = Image.FromStream(new MemoryStream(karte)))
            {
                using (var g = Graphics.FromImage(bmp))
                using (var pfad = Rund(new Rectangle(0, 0, 300, 304), 8))
                {
                    g.SmoothingMode = SmoothingMode.AntiAlias;
                    g.InterpolationMode = InterpolationMode.HighQualityBicubic;
                    g.Clear(Color.Transparent);
                    using (var grund = new SolidBrush(Hintergrund(inhalt))) g.FillPath(grund, pfad);
                    g.SetClip(pfad);
                    int breite = 300 - 2 * KartenMasse.Rand;
                    int hoehe = 304 - KartenMasse.Kopf - KartenMasse.Rand - KartenMasse.Aktionen;
                    g.DrawImage(inhalt, new Rectangle(KartenMasse.Rand, KartenMasse.Kopf, breite, hoehe), 0, 0, inhalt.Width, inhalt.Height, GraphicsUnit.Pixel);
                    g.ResetClip();
                    using (var f = new Font("Segoe UI", 9f, FontStyle.Bold))
                    using (var b = new SolidBrush(Text(inhalt)))
                        g.DrawString(name, f, b, KartenMasse.Rand, 16);
                }
                return Png(bmp);
            }
        }

        static Color Hintergrund(Image bild) { return ((Bitmap)bild).GetPixel(2, 2); }

        /// Schrift des Kopfes: hell auf dunklem Grund, sonst dunkel.
        static Color Text(Image bild)
        {
            Color c = Hintergrund(bild);
            return c.R + c.G + c.B > 3 * 128 ? Color.FromArgb(255, 0x1B, 0x1B, 0x1B) : Color.White;
        }

        static GraphicsPath Rund(Rectangle r, int radius)
        {
            var p = new GraphicsPath();
            int d = radius * 2;
            p.AddArc(r.X, r.Y, d, d, 180, 90);
            p.AddArc(r.Right - d, r.Y, d, d, 270, 90);
            p.AddArc(r.Right - d, r.Bottom - d, d, d, 0, 90);
            p.AddArc(r.X, r.Bottom - d, d, d, 90, 90);
            p.CloseFigure();
            return p;
        }

        /// Das Symbol der App (docs/gestaltung/app-symbol.svg) als Bild für das Paket und die Widget-Auswahl.
        public static byte[] Symbol(int groesse)
        {
            using (var bmp = new Bitmap(groesse, groesse, PixelFormat.Format32bppArgb))
            {
                using (var g = Graphics.FromImage(bmp)) { g.Clear(Color.Transparent); WidgetApp.DrawAppSymbol(g, groesse); }
                return Png(bmp);
            }
        }
    }
}
