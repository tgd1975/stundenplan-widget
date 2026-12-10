// Tests für die Windows-Variante. Die Abschnitte "Mock" brauchen tools/mock_untis.py auf Port 8765.
// Bauen und starten siehe windows/README.md. Rückgabewert 1, wenn ein Test fehlschlägt.
// Referenzen: StundenplanWidget.exe, System.Web.Extensions.dll (sonst nur mscorlib/System).
using System;
using System.Collections.Generic;
using System.IO;
using System.Net;
using System.Text;
using System.Threading;
using StundenplanWidget;

partial class T
{
    const string Mock = "http://127.0.0.1:8765";
    static int fails = 0, passes = 0;

    static void Check(string name, bool ok, string info)
    {
        Console.WriteLine((ok ? "PASS " : "FAIL ") + name + "  " + info);
        if (ok) passes++; else fails++;
    }

    static void Section(string name, Action body)
    {
        Console.WriteLine("--- " + name);
        try { body(); }
        catch (Exception e) { Check(name + " (Ausnahme)", false, e.ToString()); }
    }

    static string Get(string url)
    {
        using (var wc = new WebClient()) { wc.Encoding = Encoding.UTF8; return wc.DownloadString(url); }
    }

    static string Join<X>(List<X> list, Func<X, string> f)
    {
        var parts = new List<string>();
        foreach (var x in list) parts.Add(f(x));
        return string.Join(",", parts.ToArray());
    }

    static DateTime D(string iso) { return DateTime.ParseExact(iso, "yyyy-MM-dd", null); }
    static string Iso(DateTime d) { return d.ToString("yyyy-MM-dd"); }

    static int Main()
    {
        try { Console.OutputEncoding = new UTF8Encoding(false); } catch { }
        UntisClient.AllowLocalHttp = true;   // nur in den Tests: Mock-Server auf diesem Rechner (SI-5)
        Section("Palette gegen tokens.json", PaletteTokens);
        Section("Zeilensymbole gegen README", SymbolFaktoren);
        Section("Present: was ein Widget zeigt", PresentRules);
        Section("Kompakte Sicht, überfällige Hausübungen", CompactAndOverdue);
        Section("Genau ein Kind: jedes Widget zeigt es", SingleKid);
        Section("Refresh: wann geladen wird", RefreshRules);
        Section("Gemeinsame Fälle: Regeln", CommonRules);
        Section("Gemeinsame Fälle: Auslesen", CommonParsing);
        Section("Gemeinsame Fälle: Feste", CommonFestivals);
        Section("Tageslogik (Mock)", DayLogic);
        Section("Parser", Parsing);
        Section("Klassenbucheinträge, Abwesenheiten, Mitteilungen", ClassregAndMessages);
        Section("Sammelwidget: Bereiche", CombinedSections);
        Section("Sammelwidget: Liste", CombinedList);
        Section("Mock: Schülerkonto", StudentAccount);
        Section("Mock: Eltern-Konto", ParentAccount);
        Section("Mock: Rückfall Tests", ExamFallback);
        Section("Mock: Klassenbuch nicht freigegeben", ClassregMethodMissing);
        Section("Mock: Version der Schule, Rückfall Klassenbuch", ServerVersionTests);
        Section("Mock: Fehlerfälle", Errors);
        Section("Konfiguration und Zwischenspeicher", ConfigAndCache);
        Section("Jahreszeiten & Feste", Festivals);
        Section("Sicherheit", Security);
        Section("Anordnung", Arranging);
        Section("Feste Höhe", FixedHeight);
        Section("Anordnung: Einstellungen", LayoutConfig);
        Section("Info", About);
        Section("Fehlerprotokoll (SI-7)", ErrorLogTests);
        Section("Verbindungstest: Einzahl", SummaryTests);
        Section("Diagnose: Regeln", DiagnoseRules);
        Section("Diagnose: Mock, SI-7", DiagnoseMock);
        Section("Diagnose: gemeinsame Fälle", DiagnoseCases);
        Section("Diagnose: Kennungen in jeder Zahlform", DiagnoseNumbers);
        Section("Diagnose: feste Fehlertexte", DiagnoseErrorTexts);
        Section("Diagnose: Werte aus dem Mock", DiagnoseMockValues);
        Section("Diagnose: Kennungen", DiagnoseIds);
        Section("Mock: Abruf robust (RF-2)", AbrufRobust);
        Section("Sitzung: eine je Zugang (RF-3)", Session);
        Section("Speichern: atomar, Laden, ohne Passwort (RF-3)", SavingSafely);
        Section("Mock-Ausnahme nur im Test-Build, TLS (RF-3)", TestBuildOnly);
        Section("Bilder: jede Widget-Art hell und dunkel", Bilder);
        Section("Bildschirmfotos: Desktop nur in der CI", DesktopRegeln);
        Section("Bildschirmfotos: Einstellungen und Menü", Bildschirmfotos);
        Console.WriteLine(fails == 0 ? "ALL OK (" + passes + " Prüfungen)" : fails + " FAILED, " + passes + " OK");
        Environment.Exit(fails == 0 ? 0 : 1);
        return 0;
    }

    static ThemeState At(string s, ThemeSettings settings, List<KeyValuePair<string, string>> bdays)
    {
        return Feste.ThemeFor(DateTime.ParseExact(s, "yyyy-MM-dd HH:mm", null), settings, bdays);
    }
}
