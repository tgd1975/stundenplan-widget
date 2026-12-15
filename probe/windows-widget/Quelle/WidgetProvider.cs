using System.Globalization;
using System.Text.Json;
using Microsoft.Windows.Widgets.Providers;

namespace ProbeWidget;

/// <summary>Zustand eines angehefteten Widgets; er steht als <c>CustomState</c> beim Board und überlebt einen Neustart.</summary>
internal sealed class Zustand
{
    public string Id = "";
    public string Definition = "";
    public string Groesse = "?";
    public int Pixel = 3;       // Index in Pixelstufen
    public int Dichte = 1;      // 1 = Bildpixel sind Geräteunabhängige Pixel, 2 = Bild in halber Breite gezeigt
    public int Gewicht = 0;     // Index in Gewichtsstufen
    public bool Dunkel;
    public int Zaehler;

    public string Speichern() => string.Join(';', Pixel, Dichte, Gewicht, Dunkel ? 1 : 0, Zaehler);

    public void Laden(string? text)
    {
        var t = (text ?? "").Split(';');
        if (t.Length >= 5 && int.TryParse(t[0], out var p) && int.TryParse(t[1], out var d) && int.TryParse(t[2], out var g)
            && int.TryParse(t[4], out var z))
        {
            Pixel = Math.Clamp(p, 0, WidgetProvider.Pixelstufen.Length - 1);
            Dichte = d == 2 ? 2 : 1;
            Gewicht = Math.Clamp(g, 0, WidgetProvider.Gewichtsstufen.Length - 1);
            Dunkel = t[3] == "1";
            Zaehler = z;
        }
    }
}

/// <summary>Der Widget-Anbieter der Probe. Jeder Aufruf des Boards steht im Protokoll (probe.log).</summary>
internal sealed class WidgetProvider : IWidgetProvider
{
    public static readonly int[] Pixelstufen = [120, 160, 200, 300, 400, 600, 800, 1200, 2000];
    public static readonly int[] Gewichtsstufen = [0, 20_000, 50_000, 100_000, 250_000, 500_000, 1_000_000, 2_000_000, 4_000_000];
    static readonly int[] Leiter = Enumerable.Range(0, 25).Select(i => 100 + 25 * i).ToArray();

    static readonly Dictionary<string, Zustand> Laufend = new();
    static readonly object Sperre = new();
    static readonly ManualResetEvent LeerEreignis = new(false);
    static long _letzteArbeit = Environment.TickCount64;

    public static ManualResetEvent Leer => LeerEreignis;
    public static int Anzahl { get { lock (Sperre) return Laufend.Count; } }
    public static TimeSpan Ruhe => TimeSpan.FromMilliseconds(Environment.TickCount64 - _letzteArbeit);

    public WidgetProvider()
    {
        Protokoll.Schreibe("Anbieter erzeugt (Board hat den COM-Server aktiviert)");
        try
        {
            foreach (var info in WidgetManager.GetDefault().GetWidgetInfos())
            {
                var z = Neu(info.WidgetContext);
                z.Laden(info.CustomState);
                Protokoll.Schreibe($"  vorhanden: {z.Definition} {z.Id} Größe {z.Groesse} Zustand '{info.CustomState}'");
                Senden(z);
            }
        }
        catch (Exception e)
        {
            Protokoll.Fehler("GetWidgetInfos (kein Board?)", e);
        }
    }

    static Zustand Neu(WidgetContext c)
    {
        lock (Sperre)
        {
            if (!Laufend.TryGetValue(c.Id, out var z))
                Laufend[c.Id] = z = new Zustand { Id = c.Id };
            z.Definition = c.DefinitionId;
            z.Groesse = c.Size.ToString().ToLowerInvariant();
            return z;
        }
    }

    static void Beruehrt() => _letzteArbeit = Environment.TickCount64;

    // ---- IWidgetProvider ----

    public void CreateWidget(WidgetContext widgetContext)
    {
        Beruehrt();
        var z = Neu(widgetContext);
        Protokoll.Schreibe($"CreateWidget {z.Definition} {z.Id} Größe {z.Groesse}");
        Senden(z);
    }

    public void DeleteWidget(string widgetId, string customState)
    {
        Beruehrt();
        Protokoll.Schreibe($"DeleteWidget {widgetId}");
        lock (Sperre)
        {
            Laufend.Remove(widgetId);
            if (Laufend.Count == 0) LeerEreignis.Set();
        }
    }

    public void OnActionInvoked(WidgetActionInvokedArgs args)
    {
        Beruehrt();
        var z = Neu(args.WidgetContext);
        Protokoll.Schreibe($"OnActionInvoked {z.Definition} {z.Id} Verb '{args.Verb}' Größe {z.Groesse}");
        lock (Sperre)
        {
            switch (args.Verb)
            {
                case "px-": z.Pixel = Math.Max(0, z.Pixel - 1); break;
                case "px+": z.Pixel = Math.Min(Pixelstufen.Length - 1, z.Pixel + 1); break;
                case "dichte": z.Dichte = z.Dichte == 1 ? 2 : 1; break;
                case "gew-": z.Gewicht = Math.Max(0, z.Gewicht - 1); break;
                case "gew+": z.Gewicht = Math.Min(Gewichtsstufen.Length - 1, z.Gewicht + 1); break;
                case "bg": z.Dunkel = !z.Dunkel; break;
            }
            z.Zaehler++;
        }
        Senden(z);
    }

    public void OnWidgetContextChanged(WidgetContextChangedArgs args)
    {
        Beruehrt();
        var z = Neu(args.WidgetContext);
        Protokoll.Schreibe($"OnWidgetContextChanged {z.Definition} {z.Id} Größe {z.Groesse}");
        Senden(z);
    }

    public void Activate(WidgetContext widgetContext)
    {
        Beruehrt();
        var z = Neu(widgetContext);
        Protokoll.Schreibe($"Activate {z.Definition} {z.Id} Größe {z.Groesse}");
        Senden(z);
    }

    public void Deactivate(string widgetId)
    {
        Beruehrt();
        Protokoll.Schreibe($"Deactivate {widgetId}");
    }

    // ---- Karte bauen und senden ----

    static string Uri(byte[] png) => "data:image/png;base64," + Convert.ToBase64String(png);

    static void Senden(Zustand z)
    {
        try
        {
            var (vorlage, daten) = Bauen(z);
            var optionen = new WidgetUpdateRequestOptions(z.Id)
            {
                Template = vorlage,
                Data = daten,
                CustomState = z.Speichern(),
            };
            WidgetManager.GetDefault().UpdateWidget(optionen);
            Protokoll.Schreibe($"  UpdateWidget ok: Vorlage {vorlage.Length} Zeichen, Daten {daten.Length} Zeichen ({z.Definition}, {z.Groesse})");
        }
        catch (Exception e)
        {
            Protokoll.Fehler($"UpdateWidget {z.Definition}", e);
        }
    }

    static (string vorlage, string daten) Bauen(Zustand z)
    {
        var d = new Dictionary<string, object?>();
        if (z.Definition == "Probe_Bild")
        {
            var w = Pixelstufen[z.Pixel];
            var h = Math.Max(60, w / 2);
            var png = Testbild.Raster(w, h, z.Dunkel);
            var anzeige = z.Dichte == 2 ? w / 2 : w;
            d["titel"] = "Probe: Bild";
            d["bild"] = Uri(png);
            d["bildBreite"] = $"{anzeige}px";
            d["altText"] = $"Testbild {w} mal {h} Pixel";
            var info = $"Bild {w}×{h} px, {png.Length:N0} Byte PNG, gezeigt {anzeige} px breit ({z.Dichte}× Dichte), Stufe {z.Pixel + 1}/{Pixelstufen.Length}, {(z.Dunkel ? "dunkel" : "hell")}";
            var ziel = Gewichtsstufen[z.Gewicht];
            if (ziel > 0)
            {
                var seite = (int)Math.Round(Math.Sqrt(ziel / 3.0));
                var rauschen = Testbild.Rauschen(seite, 7);
                d["rauschen"] = Uri(rauschen);
                d["rauschenBreite"] = $"{Math.Min(seite, 120)}px";
                d["rauschenDa"] = true;
                info += $"; Rauschen {seite}×{seite} px, {rauschen.Length:N0} Byte PNG (Stufe {z.Gewicht}/{Gewichtsstufen.Length - 1})";
            }
            else
            {
                d["rauschen"] = Uri(Testbild.Rauschen(1, 1));
                d["rauschenBreite"] = "1px";
                d["rauschenDa"] = false;
            }
            d["info"] = info + $"; Aktualisierung Nr. {z.Zaehler}";
            return (Vorlagen.Bild, JsonSerializer.Serialize(d));
        }

        // Probe_Masse, Probe_NurKlein, Probe_NurMittel: Leiter aus Balken
        var balken = Leiter.Select((b, i) => new Dictionary<string, object?>
        {
            ["url"] = Uri(Testbild.Balken(b, 10, i)),
            ["breite"] = $"{b}px",
            ["text"] = $"Balken {b} Pixel breit",
        }).ToList();
        d["titel"] = z.Definition switch
        {
            "Probe_Masse" => "Probe: Maße",
            "Probe_NurKlein" => "Probe: nur klein",
            _ => "Probe: nur mittel",
        };
        d["info"] = $"Balken von 100 bis 700 px in 25er-Schritten, je 10 px hoch. Der längste ganz sichtbare Balken (weißer Rand rechts) ist die nutzbare Breite; die Balken darunter zählen die Höhe.";
        d["balken"] = balken;
        d["zaehler"] = z.Zaehler.ToString(CultureInfo.InvariantCulture);
        return (Vorlagen.Masse, JsonSerializer.Serialize(d));
    }
}
