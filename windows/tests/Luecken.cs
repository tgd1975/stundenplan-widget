// Lücken schließen (GU-11): Texte, Zwischenspeicher, JSON-Leser, Diagnose-Schreiber, Schulsuche, Klassensuche.
// Läuft ohne Windows (Kern-Lauf); jede Prüfung behauptet ein Ergebnis, nicht nur einen Aufruf.
using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Text;
using StundenplanWidget;

partial class T
{
    /// Jeder Text mit Platzhaltern setzt jeden übergebenen Wert genau einmal ein (RF-6: die Texte stehen in gemeinsam/texte.json).
    static void TexteVollstaendig()
    {
        int geprueft = 0;
        foreach (MethodInfo m in typeof(Texte).GetMethods(BindingFlags.Public | BindingFlags.Static))
        {
            if (m.ReturnType != typeof(string) || m.GetParameters().Length == 0) continue;
            var args = new List<object>();
            var werte = new List<string>();
            int i = 0;
            foreach (ParameterInfo p in m.GetParameters())
            {
                i++;
                if (p.ParameterType == typeof(int)) { int n = 70 + i; args.Add(n); werte.Add(n.ToString()); }
                else { string w = "W" + i + "x"; args.Add(w); werte.Add(w); }
            }
            string text = (string)m.Invoke(null, args.ToArray());
            geprueft++;
            Check("Text " + m.Name + ": nicht leer, keine Klammern offen", text.Length > 0 && !text.Contains("{"), text);
            foreach (string w in werte)
            {
                int vorkommen = text.Split(new[] { w }, StringSplitOptions.None).Length - 1;
                Check("Text " + m.Name + ": " + w + " genau einmal", vorkommen == 1, text);
            }
        }
        Check("Texte: alle Funktionen mit Platzhaltern gefunden", geprueft > 60, geprueft.ToString());
    }

    /// Zwischenspeicher: ein Fehler beim Schreiben, Lesen oder Löschen ist nie ein Absturz und nie falsche Daten.
    static void ZwischenspeicherFehler()
    {
        string dir = Path.Combine(Path.GetTempPath(), "stundenplan-cache-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(dir);
        Config.DirOverride = dir;
        try
        {
            var a = new Account(); a.Id = "c1"; a.Server = Mock; a.School = "gym-musterstadt"; a.User = "eltern";
            var data = new AccountData(); data.Error = "Probe"; data.ErrorCode = -7;
            string f = Path.Combine(dir, "cache-c1.json");

            // Lesen: beschädigte Datei → leere Daten, die Datei bleibt (der nächste Abruf überschreibt sie)
            File.WriteAllText(f, "{ das ist kein JSON", new UTF8Encoding(false));
            var kaputt = Cache.Load(a);
            Check("Cache: beschädigte Datei gibt leere Daten", !kaputt.HasData && kaputt.Error.Length == 0 && kaputt.ErrorCode == 0, kaputt.Error);
            File.WriteAllText(f, "[1,2]", new UTF8Encoding(false));
            Check("Cache: falsche Form gibt leere Daten", !Cache.Load(a).HasData, "");
            File.Delete(f);
            Check("Cache: ohne Datei leere Daten", !Cache.Load(a).HasData, "");

            // Schreiben: steht an der Stelle der Zwischendatei ein Ordner, scheitert das Schreiben still, und eine alte Datei bleibt
            Cache.Save(a, data);
            Check("Cache: Schreiben und Lesen", Cache.Load(a).ErrorCode == -7, "");
            Directory.CreateDirectory(f + ".tmp");
            var neu = new AccountData(); neu.ErrorCode = -9;
            Cache.Save(a, neu);
            Check("Cache: Schreibfehler ändert die alte Datei nicht und wirft nichts", Cache.Load(a).ErrorCode == -7, Cache.Load(a).ErrorCode.ToString());
            Directory.Delete(f + ".tmp");

            // Löschen: fehlende Datei ist kein Fehler, ein Ordner an ihrer Stelle auch nicht
            Cache.Delete("c1");
            Check("Cache: gelöscht", !File.Exists(f) && !Cache.Load(a).HasData, "");
            Cache.Delete("c1");
            Directory.CreateDirectory(f);
            Cache.Delete("c1");
            Check("Cache: Löschen wirft nichts, wenn es nicht geht", Directory.Exists(f), "");
        }
        finally
        {
            Config.DirOverride = null;
            try { Directory.Delete(dir, true); } catch { }
        }
    }

    /// JSON-Leser der Diagnose: jede Escape-Folge und jeder Formfehler.
    static void RawJsonRandfaelle()
    {
        Check("RawJson: alle Escape-Folgen", (string)RawJson.Parse("\"\\\\ \\/ \\b \\f \\n \\r \\t \\\" \\u00e4\"") == "\\ / \b \f \n \r \t \" ä", "");
        foreach (string schlecht in new[] { "\"\\x\"", "\"\\u12\"", "\"\\uZZZZ\"", "[1 2]", "[1,", "{\"a\":1 \"b\":2}", "{\"a\" 1}", "{1:2}", "\"abc", "\"a\nb\"", "tru", "[01]x", "" })
            Check("RawJson: Fehler bei " + schlecht.Replace("\n", "\\n"), Thrown2(schlecht), schlecht);
        var tief = new StringBuilder();
        for (int i = 0; i < 2000; i++) tief.Append('[');
        Check("RawJson: zu tief verschachtelt", Thrown2(tief.ToString()), "");
    }

    /// Diagnose-Bericht: Schreibweise wie Pythons json.dumps und Vergleichsschlüssel für Zahlen in jeder Größe.
    static void DiagnoseSchreiberRandfaelle()
    {
        var d = new Dictionary<string, object>();
        d["t"] = "a\rb\tc\bd\fe\nf\"g\\h\u0001";
        string text = Diagnose.Format(d);
        Check("Diagnose: Steuerzeichen werden ausgeschrieben", text.Contains("\"a\\rb\\tc\\bd\\fe\\nf\\\"g\\\\h\\u0001\""), text);
        Check("Diagnose: Umlaute bleiben stehen", Diagnose.Format("Müller ä").Contains("Müller ä"), "");

        // Ein Exponent ab 10^17 wird als Text gerechnet: Nachkommastellen ziehen ab, Nullen hinten zählen dazu
        string basis = "1" + new string('0', 20);   // 10^20
        Check("Zahlenschlüssel: Nachkommastelle zieht vom Riesen-Exponenten ab (mit Übertrag)",
              Diagnose.NumberKeyOfText("1.5e" + basis) == "15e" + new string('9', 20), Diagnose.NumberKeyOfText("1.5e" + basis));
        Check("Zahlenschlüssel: Nullen hinten zählen zum Riesen-Exponenten", Diagnose.NumberKeyOfText("1000e" + basis) == "1e" + "100000000000000000003", Diagnose.NumberKeyOfText("1000e" + basis));
        Check("Zahlenschlüssel: negativer Riesen-Exponent",
              Diagnose.NumberKeyOfText("1.5e-" + basis) == "15e-100000000000000000001", Diagnose.NumberKeyOfText("1.5e-" + basis));
        Check("Zahlenschlüssel: gleicher Wert, gleicher Schlüssel",
              Diagnose.NumberKeyOfText("12e" + basis) == Diagnose.NumberKeyOfText("120e" + "99999999999999999999"), "");
        Check("Zahlenschlüssel: keine Zahl", Diagnose.NumberKeyOfText("1e") == null && Diagnose.NumberKeyOfText("abc") == null && Diagnose.NumberKeyOfText(".") == null, "");
    }

    /// Klassen- und Schulsuche gegen den Mock: der Treffer, die Schreibweise und jeder Fehlerweg.
    static void SucheRandfaelle()
    {
        var c = new UntisClient(Mock, "gym-musterstadt");
        c.Login("eltern", "geheim");
        int id = c.FindClassId(" 5A ");
        Check("Klassensuche: Groß- und Kleinschreibung und Leerzeichen egal", id > 0 && id == c.FindClassId("5a"), id.ToString());
        UntisException nicht = null;
        try { c.FindClassId("9z"); } catch (UntisException e) { nicht = e; }
        Check("Klassensuche: unbekannte Klasse mit festem Text", nicht != null && nicht.Fixed == Texte.FehlerKlasseNichtGefundenKurz && nicht.Message == Texte.FehlerKlasseNichtGefunden("9z"),
              nicht == null ? "kein Fehler" : nicht.Message);

        string such = Mock + "/schoolquery2";
        Get(Mock + "/_config?reset=1");
        try
        {
            // zu kurz: nichts geht über das Netz
            UntisException kurz = null;
            try { UntisClient.SearchSchoolsAt("ab", new[] { such }); } catch (UntisException e) { kurz = e; }
            Check("Schulsuche: zu kurz ohne Aufruf", kurz != null && kurz.Code == -6003 && kurz.Message == Texte.FehlerSucheZuKurz, kurz == null ? "" : kurz.Message);

            // Fehler des Servers (5xx): die nächste Adresse kommt dran
            Get(Mock + "/_config?fehler=searchSchool:500:1");
            var treffer = UntisClient.SearchSchoolsAt("Muster", new[] { such, such });
            Check("Schulsuche: nach einem 5xx gilt die nächste Adresse", treffer.Count == 1 && treffer[0].LoginName == "gym-musterstadt", treffer.Count.ToString());

            // alle Adressen scheitern: der letzte Fehler zählt, ohne Text des Servers
            Get(Mock + "/_config?reset=1&fehler=searchSchool:500");
            UntisException letzter = null;
            try { UntisClient.SearchSchoolsAt("Muster", new[] { such, such }); } catch (UntisException e) { letzter = e; }
            Check("Schulsuche: alle Adressen scheitern", letzter != null && letzter.Code == 500 && letzter.Connection, letzter == null ? "kein Fehler" : letzter.Code + " " + letzter.Message);

            // eine echte Antwort des Servers (Fehlercode im JSON) bricht sofort ab
            Get(Mock + "/_config?reset=1&fehler=searchSchool:rpc-8509");
            UntisException echt = null;
            try { UntisClient.SearchSchoolsAt("Muster", new[] { such, such }); } catch (UntisException e) { echt = e; }
            Check("Schulsuche: Fehlercode des Servers bricht ab, ohne dessen Text", echt != null && echt.Code == -8509 && echt.Message == Texte.Rpc8509, echt == null ? "kein Fehler" : echt.Message);

            // keine Adresse: fester Satz
            Get(Mock + "/_config?reset=1");
            UntisException keine = null;
            try { UntisClient.SearchSchoolsAt("Muster", new string[0]); } catch (UntisException e) { keine = e; }
            Check("Schulsuche: ohne Adresse „nicht erreichbar“", keine != null && keine.Message == Texte.FehlerSucheNichtErreichbar, keine == null ? "kein Fehler" : keine.Message);

            // kein https:// und kein Testschalter: nie ein Aufruf (SI-5)
            UntisClient.AllowLocalHttp = false;
            UntisException http = null;
            try { UntisClient.SearchSchoolsAt("Muster", new[] { such }); } catch (UntisException e) { http = e; }
            UntisClient.AllowLocalHttp = true;
            Check("Schulsuche: http:// wird abgelehnt (SI-5)", http != null && http.Message == Texte.FehlerNurHttps, http == null ? "kein Fehler" : http.Message);
        }
        finally { Get(Mock + "/_config?reset=1"); UntisClient.AllowLocalHttp = true; }
    }
}
