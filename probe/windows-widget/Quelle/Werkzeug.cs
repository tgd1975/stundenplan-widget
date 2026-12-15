using System.Text;

namespace ProbeWidget;

/// <summary>Die beiden Hilfsaufrufe ohne COM: Bilder für das Paket und ein Selbsttest, den die CI ausführt.</summary>
internal static class Werkzeug
{
    public static void Assets(string ordner)
    {
        Directory.CreateDirectory(ordner);
        void Schreibe(string name, byte[] png) => File.WriteAllBytes(Path.Combine(ordner, name), png);
        Schreibe("StoreLogo.png", Testbild.Logo(50, 50, "P", false, false));
        Schreibe("Square44x44Logo.png", Testbild.Logo(44, 44, "P", false, false));
        Schreibe("Square150x150Logo.png", Testbild.Logo(150, 150, "Probe", false, false));
        foreach (var (kennung, titel) in new[] { ("Bild", "Probe: Bild"), ("Masse", "Probe: Maße"), ("NurKlein", "nur klein"), ("NurMittel", "nur mittel") })
        {
            Schreibe($"Symbol_{kennung}.png", Testbild.Logo(44, 44, titel[..1], false, false));
            Schreibe($"Vorschau_{kennung}_hell.png", Testbild.Logo(300, 304, titel, false, true));
            Schreibe($"Vorschau_{kennung}_dunkel.png", Testbild.Logo(300, 304, titel, true, true));
        }
    }

    public static void Selbsttest(string ordner)
    {
        Directory.CreateDirectory(ordner);
        var befund = new StringBuilder();
        befund.AppendLine($"Selbsttest {DateTime.Now:yyyy-MM-dd HH:mm}, {Protokoll.System()}");
        foreach (var dunkel in new[] { false, true })
            foreach (var w in WidgetProvider.Pixelstufen)
            {
                var h = Math.Max(60, w / 2);
                var png = Testbild.Raster(w, h, dunkel);
                var name = $"testbild_{w}x{h}_{(dunkel ? "dunkel" : "hell")}.png";
                File.WriteAllBytes(Path.Combine(ordner, name), png);
                befund.AppendLine($"{name}: {png.Length} Byte, Base64 {(png.Length + 2) / 3 * 4} Zeichen");
            }
        foreach (var ziel in WidgetProvider.Gewichtsstufen.Skip(1))
        {
            var seite = (int)Math.Round(Math.Sqrt(ziel / 3.0));
            var png = Testbild.Rauschen(seite, 7);
            befund.AppendLine($"rauschen {seite}x{seite} (Ziel {ziel}): {png.Length} Byte");
        }
        File.WriteAllBytes(Path.Combine(ordner, "balken_300.png"), Testbild.Balken(300, 10, 0));
        File.WriteAllText(Path.Combine(ordner, "befund.txt"), befund.ToString());
        Console.Write(befund.ToString());
    }
}
