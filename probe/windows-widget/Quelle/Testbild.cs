using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Drawing.Text;

namespace ProbeWidget;

/// <summary>
/// Die selbst gezeichneten Bilder der Probe (GU-1, Frage GUB-4): ein Testbild, das seine eigenen Pixelmaße zeigt und
/// ein feines Raster, eine Leiter aus Balken zum Ablesen der Kartengröße, ein Rauschbild für die Byte-Grenze und
/// die Bilder des Pakets. Gezeichnet wird mit System.Drawing wie im Painter des Stundenplan-Widgets.
/// </summary>
internal static class Testbild
{
    static Font Schrift(float pixel, FontStyle stil = FontStyle.Regular)
    {
        try { return new Font("Segoe UI", pixel, stil, GraphicsUnit.Pixel); }
        catch (Exception) { return new Font(FontFamily.GenericSansSerif, pixel, stil, GraphicsUnit.Pixel); }
    }

    static byte[] Png(Bitmap bild)
    {
        using var s = new MemoryStream();
        bild.Save(s, ImageFormat.Png);
        return s.ToArray();
    }

    static Bitmap Neu(int w, int h)
    {
        var bild = new Bitmap(w, h, PixelFormat.Format32bppArgb);
        bild.SetResolution(96, 96);
        return bild;
    }

    /// <summary>Das Testbild: Rahmen, Raster alle 10 und 100 Pixel, Streifen und Schachbrett aus 1, 2 und 4 Pixeln,
    /// Text in 9 bis 24 Pixeln, Diagonale und Kreis, in der Mitte die eigenen Maße.</summary>
    public static byte[] Raster(int w, int h, bool dunkel)
    {
        using var bild = Neu(w, h);
        using var g = Graphics.FromImage(bild);
        var grund = dunkel ? Color.FromArgb(20, 20, 24) : Color.White;
        var vorn = dunkel ? Color.White : Color.Black;
        g.Clear(grund);
        g.PixelOffsetMode = PixelOffsetMode.None;
        g.SmoothingMode = SmoothingMode.None;
        g.TextRenderingHint = TextRenderingHint.AntiAliasGridFit;

        using (var fein = new Pen(Color.FromArgb(dunkel ? 70 : 215, dunkel ? 140 : 90, dunkel ? 140 : 90, 255), 1))
        using (var grob = new Pen(Color.FromArgb(dunkel ? 255 : 255, 40, 120, 255), 1))
        using (var klein = Schrift(9))
        using (var pinsel = new SolidBrush(Color.FromArgb(255, 40, 120, 255)))
        {
            for (var x = 0; x < w; x += 10) g.DrawLine(x % 100 == 0 ? grob : fein, x, 0, x, h - 1);
            for (var y = 0; y < h; y += 10) g.DrawLine(y % 100 == 0 ? grob : fein, 0, y, w - 1, y);
            for (var x = 100; x < w; x += 100) g.DrawString(x.ToString(), klein, pinsel, x + 2, 2);
            for (var y = 100; y < h; y += 100) g.DrawString(y.ToString(), klein, pinsel, 2, y + 2);
        }

        // Streifen (1, 2, 4 Pixel) und Schachbrett (1 Pixel): zeigen sofort, ob das Bild 1:1 oder skaliert ankommt.
        var kasten = Math.Max(8, Math.Min(Math.Min(w, h) / 4, 48));
        void Streifen(int x0, int y0, int breite)
        {
            using var b = new SolidBrush(vorn);
            for (var i = 0; i < kasten; i += breite * 2) g.FillRectangle(b, x0 + i, y0, breite, kasten);
            g.DrawRectangle(Pens.Red, x0 - 1, y0 - 1, kasten + 1, kasten + 1);
        }
        var yUnten = h - kasten - 4;
        Streifen(4, yUnten, 1);
        Streifen(4 + kasten + 6, yUnten, 2);
        Streifen(4 + (kasten + 6) * 2, yUnten, 4);
        {
            var x0 = 4 + (kasten + 6) * 3;
            if (x0 + kasten < w - 2)
            {
                for (var y = 0; y < kasten; y++)
                    for (var x = 0; x < kasten; x++)
                        if ((x + y) % 2 == 0) bild.SetPixel(x0 + x, yUnten + y, vorn);
                g.DrawRectangle(Pens.Red, x0 - 1, yUnten - 1, kasten + 1, kasten + 1);
            }
        }

        // Diagonale und Kreis mit Glättung.
        g.SmoothingMode = SmoothingMode.AntiAlias;
        using (var gruen = new Pen(Color.FromArgb(0, 160, 60), 1))
        {
            g.DrawLine(gruen, 0, 0, w - 1, h - 1);
            g.DrawLine(gruen, 0, h - 1, w - 1, 0);
            var r = Math.Min(w, h) / 3;
            g.DrawEllipse(gruen, w / 2 - r, h / 2 - r, 2 * r, 2 * r);
        }
        g.SmoothingMode = SmoothingMode.None;

        // Die eigenen Maße groß, darunter Text in kleinen Größen (Schärfe von Schrift).
        var gross = Math.Max(14, Math.Min(h / 5, w / 7));
        using (var f = Schrift(gross, FontStyle.Bold))
        using (var pv = new SolidBrush(vorn))
        using (var pg = new SolidBrush(grund))
        {
            var text = $"{w} × {h} px";
            var groesse = g.MeasureString(text, f);
            var x = (w - groesse.Width) / 2;
            var y = (h - groesse.Height) / 2 - gross * 0.3f;
            g.FillRectangle(pg, x - 2, y - 1, groesse.Width + 4, groesse.Height + 2);
            g.DrawString(text, f, pv, x, y);
            var yText = y + groesse.Height + 2;
            foreach (var px in new[] { 9, 12, 16, 24 })
            {
                if (yText + px + 2 > h - kasten - 8) break;
                using var kf = Schrift(px);
                var t = $"{px} px: Stundenplan 0123 Üß";
                var m = g.MeasureString(t, kf);
                g.FillRectangle(pg, (w - m.Width) / 2, yText, m.Width, m.Height);
                g.DrawString(t, kf, pv, (w - m.Width) / 2, yText);
                yText += m.Height;
            }
        }

        // Rahmen ganz außen (1 Pixel, rot) mit Eckmarken: fehlt eine Kante, wurde das Bild beschnitten.
        g.DrawRectangle(Pens.Red, 0, 0, w - 1, h - 1);
        using (var rot = new SolidBrush(Color.Red))
        {
            g.FillRectangle(rot, 0, 0, 5, 5);
            g.FillRectangle(rot, w - 5, 0, 5, 5);
            g.FillRectangle(rot, 0, h - 5, 5, 5);
            g.FillRectangle(rot, w - 5, h - 5, 5, 5);
        }
        return Png(bild);
    }

    /// <summary>Ein Balken der Leiter: genau <paramref name="w"/> Pixel breit, die Zahl steht an beiden Enden.</summary>
    public static byte[] Balken(int w, int h, int nr)
    {
        using var bild = Neu(w, h);
        using var g = Graphics.FromImage(bild);
        g.TextRenderingHint = TextRenderingHint.AntiAliasGridFit;
        var farbe = nr % 2 == 0 ? Color.FromArgb(0, 90, 180) : Color.FromArgb(200, 80, 0);
        g.Clear(farbe);
        using var f = Schrift(h - 2, FontStyle.Bold);
        using var weiss = new SolidBrush(Color.White);
        var t = w.ToString();
        g.DrawString(t, f, weiss, 2, -1);
        var m = g.MeasureString(t, f);
        g.DrawString(t, f, weiss, w - m.Width - 2, -1);
        g.FillRectangle(weiss, w - 1, 0, 1, h);   // letzte Spalte weiß: zeigt, ob das Ende zu sehen ist
        return Png(bild);
    }

    /// <summary>Zufällige Pixel (kaum zu verkleinern): so wird die Byte-Grenze geprüft, unabhängig von der Pixelgröße.</summary>
    public static byte[] Rauschen(int seite, int seed)
    {
        using var bild = new Bitmap(seite, seite, PixelFormat.Format24bppRgb);
        bild.SetResolution(96, 96);
        var daten = bild.LockBits(new Rectangle(0, 0, seite, seite), ImageLockMode.WriteOnly, PixelFormat.Format24bppRgb);
        try
        {
            var zeile = Math.Abs(daten.Stride);
            var puffer = new byte[zeile * seite];
            new Random(seed).NextBytes(puffer);
            System.Runtime.InteropServices.Marshal.Copy(puffer, 0, daten.Scan0, puffer.Length);
        }
        finally { bild.UnlockBits(daten); }
        return Png(bild);
    }

    /// <summary>Bilder des Pakets: Logo und Vorschaubild für die Auswahl im Board (300 × 304, abgerundete Ecken).</summary>
    public static byte[] Logo(int w, int h, string text, bool dunkel, bool rund)
    {
        using var bild = Neu(w, h);
        using var g = Graphics.FromImage(bild);
        g.SmoothingMode = SmoothingMode.AntiAlias;
        g.TextRenderingHint = TextRenderingHint.AntiAliasGridFit;
        g.Clear(Color.Transparent);
        var grund = dunkel ? Color.FromArgb(32, 32, 36) : Color.FromArgb(245, 245, 248);
        var vorn = dunkel ? Color.White : Color.FromArgb(20, 20, 24);
        using (var pfad = new GraphicsPath())
        {
            var r = rund ? 16 : 0;
            if (r == 0) pfad.AddRectangle(new Rectangle(0, 0, w, h));
            else
            {
                pfad.AddArc(0, 0, 2 * r, 2 * r, 180, 90);
                pfad.AddArc(w - 2 * r - 1, 0, 2 * r, 2 * r, 270, 90);
                pfad.AddArc(w - 2 * r - 1, h - 2 * r - 1, 2 * r, 2 * r, 0, 90);
                pfad.AddArc(0, h - 2 * r - 1, 2 * r, 2 * r, 90, 90);
                pfad.CloseFigure();
            }
            using var b = new SolidBrush(grund);
            g.FillPath(b, pfad);
        }
        using (var blau = new SolidBrush(Color.FromArgb(40, 120, 255)))
            g.FillRectangle(blau, w / 8, h / 8, w * 3 / 4, Math.Max(3, h / 10));
        using var f = Schrift(Math.Max(8, Math.Min(w / 9, 28)), FontStyle.Bold);
        using var pv = new SolidBrush(vorn);
        var fmt = new StringFormat { Alignment = StringAlignment.Center, LineAlignment = StringAlignment.Center };
        g.DrawString(text, f, pv, new RectangleF(4, h / 4f, w - 8, h / 2f), fmt);
        return Png(bild);
    }
}
