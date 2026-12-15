// Tests für die Windows-Variante. Die Abschnitte "Mock" brauchen tools/mock_untis.py auf Port 8765
// (anderer Port: Umgebungsvariable STUNDENPLAN_MOCK_PORT). Bauen und starten: `dotnet test` (windows/README.md, „Tests“).
// Jeder Abschnitt (Section) ist ein Testfall von MSTest (Ausfuehrung.cs); die Prüfungen darin sind Check(…).
using System;
using System.Collections.Generic;
using System.IO;
using System.Net;
using System.Text;
using System.Threading;
using StundenplanWidget;

partial class T
{
    static readonly string Mock = "http://127.0.0.1:" + (Environment.GetEnvironmentVariable("STUNDENPLAN_MOCK_PORT") ?? "8765");
    static int fails = 0, passes = 0;
    static readonly List<string> failures = new List<string>();

    static void Check(string name, bool ok, string info)
    {
        string line = (ok ? "PASS " : "FAIL ") + name + "  " + info;
        Console.WriteLine(line);
        if (ok) passes++; else { fails++; failures.Add(line); }
    }

    // Beim Sammeln (only == null, names != null) merkt sich Section nur den Namen; beim Ausführen läuft nur der Abschnitt `only`.
    static List<string> names;
    static string only;

    static void Section(string name, Action body)
    {
        if (names != null) { names.Add(name); return; }
        if (only != null && only != name) return;
        Console.WriteLine("--- " + name);
        try { body(); }
        catch (Exception e) { Check(name + " (Ausnahme)", false, e.ToString()); }
    }

    /// Abschnitte, die Windows brauchen (DPAPI): im Kern-Lauf auf anderen Systemen übersprungen (tests\kern\KernTests.csproj).
    public static bool NeedsWindows(string name)
    {
        return name == "Konfiguration und Zwischenspeicher" || name == "Sicherheit" || name == "Speichern: atomar, Laden, ohne Passwort (RF-3)";
    }

    /// Die Namen aller Abschnitte in der Reihenfolge, in der sie laufen.
    public static List<string> SectionNames()
    {
        names = new List<string>();
        try { AllSections(); return names; }
        finally { names = null; }
    }

    /// Einen Abschnitt ausführen; liefert die fehlgeschlagenen Prüfungen (leer = alles grün) und die Zahl der Prüfungen.
    public static List<string> RunSection(string name, out int checks)
    {
        fails = 0; passes = 0; failures.Clear();
        only = name;
        UntisClient.AllowLocalHttp = true;   // nur in den Tests: Mock-Server auf diesem Rechner (SI-5)
        try { AllSections(); }
        finally { only = null; }
        checks = passes + fails;
        return new List<string>(failures);
    }

    // Ohne wiederverwendete Verbindungen: der Mock-Server (Python, HTTP/1.0) schließt nach jeder Antwort, und eine
    // zwischengespeicherte Verbindung scheiterte sonst gelegentlich (wie in UntisClient).
    static readonly System.Net.Http.HttpClient mockClient = new System.Net.Http.HttpClient(
        new System.Net.Http.SocketsHttpHandler { PooledConnectionLifetime = TimeSpan.Zero }) { Timeout = TimeSpan.FromSeconds(30) };

    static string Get(string url)
    {
        return mockClient.GetStringAsync(url).GetAwaiter().GetResult();
    }

    static string Join<X>(List<X> list, Func<X, string> f)
    {
        var parts = new List<string>();
        foreach (var x in list) parts.Add(f(x));
        return string.Join(",", parts.ToArray());
    }

    static DateTime D(string iso) { return DateTime.ParseExact(iso, "yyyy-MM-dd", null); }
    static string Iso(DateTime d) { return d.ToString("yyyy-MM-dd"); }

    static void AllSections()
    {
#if !NUR_KERN   // Zeichnen und Oberfläche gibt es im Kern allein nicht (tests\kern\KernTests.csproj)
        Section("Palette gegen tokens.json", PaletteTokens);
        Section("Zeilensymbole gegen README", SymbolFaktoren);
        Section("Present: was ein Widget zeigt", PresentRules);
        Section("Kompakte Sicht, überfällige Hausübungen", CompactAndOverdue);
        Section("Genau ein Kind: jedes Widget zeigt es", SingleKid);
        Section("Refresh: wann geladen wird", RefreshRules);
#endif
        Section("Gemeinsame Fälle: Regeln", CommonRules);
        Section("Gemeinsame Fälle: Auslesen", CommonParsing);
        Section("Gemeinsame Fälle: Feste", CommonFestivals);
        Section("Tageslogik (Mock)", DayLogic);
        Section("Parser", Parsing);
        Section("Json: Formen und Rundlauf", JsonForms);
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
        Section("Gemeinsame Fälle: Größe und Bildschirme (GU-8)", CommonScreens);
        Section("Größe und Bildschirme: Mitte, Auswahl", CenterAndChoices);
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
        Section("Karten: Arten, Größen und Maße (GU-4)", KartenArtenUndMasse);
        Section("Karten: Zustand im Board", KartenZustandRegeln);
        Section("Karten: Dienst mit Ersatz für Zeichnen und Board", KartenDienstRegeln);
        Section("Karten: ohne Zugang und ohne Daten", KartenOhneZugangUndDaten);
        Section("Karten: Inhalt je Größe", KartenInhalt);
        Section("Karten: Widget anpassen und Vorlagen", KartenEinstellungen);
        Section("Lücken: Texte mit Platzhaltern (GU-11)", TexteVollstaendig);
        Section("Lücken: Zwischenspeicher bei Fehlern (GU-11)", ZwischenspeicherFehler);
        Section("Lücken: JSON-Leser der Diagnose (GU-11)", RawJsonRandfaelle);
        Section("Lücken: Diagnose-Schreiber und Zahlenschlüssel (GU-11)", DiagnoseSchreiberRandfaelle);
        Section("Lücken: Klassen- und Schulsuche (GU-11)", SucheRandfaelle);
#if !NUR_KERN
        Section("Bilder: jede Widget-Art hell und dunkel", Bilder);
        Section("Karten: klein am Sperrbildschirm (Fehler, Vorname, Stand)", KartenKleinSperrbildschirm);
        Section("Größe: Widget bei 80, 100 und 130 % und mit dem Maßstab des Bildschirms (GU-8)", GroessePainter);
        Section("Größe und Bildschirme: Fenster, Anordnung und Menü (GU-8)", GroesseProgramm);
        Section("Bildschirmfotos: Desktop nur in der CI", DesktopRegeln);
        Section("Bildschirmfotos: Einstellungen und Menü", Bildschirmfotos);
        Section("Karten: Bilder je Art und Größe, hell und dunkel", KartenBilderZeichnen);
        Section("Karten: Bilder des Pakets", KartenPaketbilder);
        Section("Store: Bildschirmfotos für die Liste (GU-5)", StoreBilderZeichnen);
#endif
    }

    static ThemeState At(string s, ThemeSettings settings, List<KeyValuePair<string, string>> bdays)
    {
        return Feste.ThemeFor(DateTime.ParseExact(s, "yyyy-MM-dd HH:mm", null), settings, bdays);
    }
}
