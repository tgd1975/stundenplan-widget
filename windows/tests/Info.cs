// Info, Fehlerprotokoll, Verbindungstest
using System;
using System.Collections.Generic;
using System.IO;
using System.Net;
using System.Text;
using System.Threading;
using StundenplanWidget;

partial class T
{
    static string SettingsFormColors() { return Brand.AccentLight; }

    /// error.log: nur Zeit, Typ und eigene Aufrufe – nie die Meldung der Ausnahme (SI-7).
    static void ErrorLogTests()
    {
        string secret = "Max Muster gym-musterstadt " + Server + " C:\\Users\\max\\AppData 8b";
        string text;
        try { throw new InvalidOperationException(secret); }
        catch (Exception ex) { text = ErrorLog.Entry(ex, new DateTime(2026, 12, 8, 7, 30, 0)); }
        Check("Protokoll: Zeit und Typ", text.StartsWith("2026-12-08T07:30:00  System.InvalidOperationException") && text.Contains("ErrorLogTests"), text);
        Check("Protokoll: keine Meldung der Ausnahme", !text.Contains("Max Muster") && !text.Contains("gym-musterstadt") && !text.Contains(Server)
              && !text.Contains("Users") && !text.Contains("AppData"), text);
        Check("Protokoll: keine Dateipfade der Stapelzeilen", !text.Contains(" in ") || !text.Contains(":line "), text);
        try { throw new Exception("außen", new ArgumentException(secret)); }
        catch (Exception ex) { text = ErrorLog.Entry(ex, DateTime.Now); }
        Check("Protokoll: auch die innere Ausnahme ohne Meldung", text.Contains("System.ArgumentException") && !text.Contains("Max Muster") && !text.Contains("außen"), text);
        try { throw new UntisException(-8504, "Falsches Passwort für max bei gym-musterstadt", "Falsche Zugangsdaten."); }
        catch (Exception ex) { text = ErrorLog.Entry(ex, DateTime.Now); }
        Check("Protokoll: UntisException mit festem Text", text.Contains("-8504: Falsche Zugangsdaten.") && !text.Contains("max bei") && !text.Contains("gym-musterstadt"), text);
        Check("Protokoll: ohne Ausnahme", ErrorLog.Entry(null, new DateTime(2026, 12, 8)).Contains("Unbekannter Fehler"), "");

        // Größe begrenzt, derselbe Fehler nur einmal je Lauf (RFB-25)
        string path = Path.Combine(Path.GetTempPath(), "stundenplan-errorlog-" + Guid.NewGuid().ToString("N") + ".log");
        try
        {
            ErrorLog.ForgetLast();
            var first = new InvalidOperationException("x");
            Check("Protokoll: erster Eintrag geschrieben", ErrorLog.Append(path, first, new DateTime(2026, 12, 8, 7, 30, 0)), "");
            Check("Protokoll: derselbe Fehler nicht noch einmal", !ErrorLog.Append(path, first, new DateTime(2026, 12, 8, 7, 30, 15)), "");
            Check("Protokoll: ein Eintrag in der Datei", File.ReadAllText(path).Split(new[] { "InvalidOperationException" }, StringSplitOptions.None).Length == 2, "");
            File.WriteAllText(path, new string('x', (int)ErrorLog.MaxBytes));
            Check("Protokoll: anderer Fehler", ErrorLog.Append(path, new ArgumentException("y"), new DateTime(2026, 12, 8, 7, 31, 0)), "");
            Check("Protokoll: darüber beginnt die Datei neu", new FileInfo(path).Length < ErrorLog.MaxBytes && File.ReadAllText(path).StartsWith("2026-12-08T07:31:00"), new FileInfo(path).Length.ToString());
        }
        finally { try { File.Delete(path); } catch { } }

        // Zahlen aus dem Diagnose-Leser (RawNumber) für IsNumber und Truthy (RFB-25)
        Check("RawNumber: Zahl und Wahrheitswert",
              Json.IsNumber(new RawNumber("0")) && !Json.Truthy(new RawNumber("0")) && !Json.Truthy(new RawNumber("0.0")) && !Json.Truthy(new RawNumber("-0e5"))
              && Json.Truthy(new RawNumber("12345678901234567890123")) && Json.Truthy(new RawNumber("-0.5")) && Json.Truthy(new RawNumber("1e-9")), "");
    }

    /// Verbindungstest: bei genau 1 die Einzahl, sonst die Mehrzahl.
    static void SummaryTests()
    {
        var cd = new ChildData(); cd.Child = new Child(); cd.Child.Name = "Mia Muster"; cd.Child.ClassName = "5a";
        Check("Verbindungstest: Null", Views.ChildSummary(cd) == "Mia Muster (5a): 0 Stunden, 0 Hausübungen, 0 Tests, 0 Klassenbucheinträge, 0 Abwesenheiten", Views.ChildSummary(cd));
        cd.Lessons.Add(new Lesson()); cd.Homework.Add(new Homework()); cd.Exams.Add(new Exam());
        var e = new ClassregItem(); e.Kind = "entry"; var ab = new ClassregItem(); ab.Kind = "absence";
        cd.Classreg.Add(e); cd.Classreg.Add(ab);
        Check("Verbindungstest: Einzahl", Views.ChildSummary(cd) == "Mia Muster (5a): 1 Stunde, 1 Hausübung, 1 Test, 1 Klassenbucheintrag, 1 Abwesenheit", Views.ChildSummary(cd));
        cd.Lessons.Add(new Lesson()); cd.Exams.Add(new Exam());
        Check("Verbindungstest: Mehrzahl", Views.ChildSummary(cd).StartsWith("Mia Muster (5a): 2 Stunden, 1 Hausübung, 2 Tests,"), Views.ChildSummary(cd));
        cd.Child.ClassName = "";
        Check("Verbindungstest: ohne Klasse „Klasse ?“", Views.ChildSummary(cd).StartsWith("Mia Muster (Klasse ?): 2 Stunden"), Views.ChildSummary(cd));
        // vollständiger Text wie linux/test_stundenplan.py test_fenstertext_wie_auf_den_anderen_plattformen: Leerzeilen, 3 Leerzeichen Einzug
        var mia = new ChildData(); mia.Child = new Child(); mia.Child.Name = "Mia Muster"; mia.Child.ClassName = "5a";
        mia.Lessons.Add(new Lesson()); mia.Lessons.Add(new Lesson()); mia.Homework.Add(new Homework()); var eintrag = new ClassregItem(); eintrag.Kind = "entry"; mia.Classreg.Add(eintrag);
        mia.Errors["absences"] = "Keine Berechtigung (von der Schule nicht freigegeben).";
        var acc = new AccountData(); acc.Children.Add(mia); acc.Messages.Add(new MessageItem()); acc.Error = "Dies ist ein Fehler";
        string erwartet = "Verbindung OK.\n\n"
            + "✓ Mia Muster (5a): 2 Stunden, 1 Hausübung, 0 Tests, 1 Klassenbucheintrag, 0 Abwesenheiten\n"
            + "   nicht verfügbar – Abwesenheiten: Keine Berechtigung (von der Schule nicht freigegeben).\n\n"
            + "✓ 1 Mitteilung/Nachricht\n\nWebUntis-Version: unbekannt\n\n⚠ Dies ist ein Fehler";
        Check("Verbindungstest: ganzer Text wie unter Linux", Views.Describe(acc) == erwartet, Views.Describe(acc));
        var keineKinder = new AccountData(); keineKinder.MessagesError = "Keine Berechtigung.";
        Check("Verbindungstest: ohne Kinder und ohne Fehler nicht rot", !Views.IsError(keineKinder), "");
        Check("Verbindungstest: Fehler des Zugangs ist rot", Views.IsError(acc), "");
        Check("Verbindungstest: nur Mitteilungen gesperrt", Views.Describe(keineKinder) == "Verbindung OK.\n\nMitteilungen nicht verfügbar – Keine Berechtigung.\n\nWebUntis-Version: unbekannt", Views.Describe(keineKinder));
        keineKinder.ServerVersion = "2027.5.4";
        Check("Verbindungstest: mit Version", Views.Describe(keineKinder) == "Verbindung OK.\n\nMitteilungen nicht verfügbar – Keine Berechtigung.\n\nWebUntis-Version: 2027.5.4", Views.Describe(keineKinder));
        // gesperrte Bereiche in der Reihenfolge der Bereiche, unabhängig von der Reihenfolge des Eintragens; Unbekanntes danach
        var zwei = new ChildData(); zwei.Child = new Child(); zwei.Child.Name = "Max Muster"; zwei.Child.ClassName = "8b";
        zwei.Errors["absences"] = "A."; zwei.Errors["zeug"] = "Z."; zwei.Errors["homework"] = "H.";
        var acc2 = new AccountData(); acc2.Children.Add(zwei);
        Check("Verbindungstest: Bereiche in der Reihenfolge der Sammel-Liste", Views.Describe(acc2).Contains("\n   nicht verfügbar – Hausübungen: H.; Abwesenheiten: A.; zeug: Z.\n"), Views.Describe(acc2));
        Check("Mitteilungen: Einzahl und Mehrzahl", Views.MessagesSummary(0) == "0 Mitteilungen/Nachrichten" && Views.MessagesSummary(1) == "1 Mitteilung/Nachricht"
              && Views.MessagesSummary(2) == "2 Mitteilungen/Nachrichten", "");
    }

    static void About()
    {
        Check("Version 2.0.0.0 → 2.0.0", AboutInfo.FormatVersion(new Version(2, 0, 0, 0)) == "2.0.0", AboutInfo.FormatVersion(new Version(2, 0, 0, 0)));
        Check("Version 2.0.0.3 → 2.0.0-beta.3", AboutInfo.FormatVersion(new Version(2, 0, 0, 3)) == "2.0.0-beta.3", AboutInfo.FormatVersion(new Version(2, 0, 0, 3)));
        Check("Version 2.1.0.0 → 2.1.0", AboutInfo.FormatVersion(new Version(2, 1, 0, 0)) == "2.1.0", "");
        string own = AboutInfo.Version();
        Check("Version aus der Programmdatei", own.Length > 0 && char.IsDigit(own[0]), own);
        Check(".NET Framework aus der Release-Nummer", AboutInfo.DotNetName(528372) == "4.8" && AboutInfo.DotNetName(533320) == "4.8.1" && AboutInfo.DotNetName(461814) == "4.7.2"
              && AboutInfo.DotNetName(394806) == "4.6.2" && AboutInfo.DotNetName(100) == "", AboutInfo.DotNetName(528372));
        Check("Windows 11 mit Build", AboutInfo.WindowsText("22631", "3007", "23H2", true) == "Windows 11 23H2, Build 22631.3007, 64-Bit", AboutInfo.WindowsText("22631", "3007", "23H2", true));
        Check("Windows 10 ohne Anzeigeversion", AboutInfo.WindowsText("19045", "", "", false) == "Windows 10, Build 19045, 32-Bit", AboutInfo.WindowsText("19045", "", "", false));
        Check("Windows unlesbar", AboutInfo.WindowsText("", "", "", true).StartsWith("Windows"), "");
        string info = AboutInfo.DebugInfo();
        string[] lines = info.Split(new[] { "\r\n" }, StringSplitOptions.None);
        Check("Fehlerbehandlung: Widget, Windows, .NET Framework", lines.Length == 3 && lines[0] == "Stundenplan-Widget " + own && lines[2].StartsWith(".NET Framework "), info.Replace("\r\n", " | "));
        Check("Fehlerbehandlung ohne Rechner- und Benutzernamen",
              !info.Contains(Environment.MachineName) && !info.Contains(Environment.UserName) && !info.Contains(Environment.UserDomainName), "");
        Check("Beschreibung wie unter Linux", AboutInfo.Description.EndsWith("stundenplan-widget ist ein eigenes Projekt und nicht von Untis. Untis und WebUntis sind Marken der Untis GmbH.")
              && AboutInfo.Description.StartsWith("Stundenplan, Hausübungen, Tests und Klassenbuch aus WebUntis"), "");
        Check("Links", AboutInfo.Website == "https://tgd1975.github.io/stundenplan-widget/" && AboutInfo.Guide == AboutInfo.Website + "anleitung/windows/"
              && AboutInfo.Source == "https://github.com/tgd1975/stundenplan-widget" && AboutInfo.Issues == "https://github.com/tgd1975/stundenplan-widget/issues/new/choose", "");
        // dasselbe Beispiel wie in linux/test_stundenplan.py (Info.BEISPIEL), Android und Swift
        Check("Link „Auf meinem Gerät geprüft“: Beispiel", AboutInfo.DeviceLink("Linux (Conky)", "Müller Laptop X1", "Ubuntu 24.04.1 LTS, GNOME (wayland)", "2.0.0-beta.7")
              == "https://github.com/tgd1975/stundenplan-widget/issues/new?template=geraet.yml&plattform=Linux%20%28Conky%29"
               + "&geraet=M%C3%BCller%20Laptop%20X1&system=Ubuntu%2024.04.1%20LTS%2C%20GNOME%20%28wayland%29&version=2.0.0-beta.7", "");
        Check("Link: leere Werte fallen weg", AboutInfo.DeviceLink("Android", "  ", "Android 15", " 2.0.0 ") == AboutInfo.DeviceTemplate + "&plattform=Android&system=Android%2015&version=2.0.0"
              && AboutInfo.DeviceLink("Mac", "", "", "") == AboutInfo.DeviceTemplate + "&plattform=Mac", "");
        Check("Link: Sonderzeichen", AboutInfo.DeviceLink("iPhone oder iPad", "a&b=c+d/e%#'*~_.-", "", "") == AboutInfo.DeviceTemplate + "&plattform=iPhone%20oder%20iPad&geraet=a%26b%3Dc%2Bd%2Fe%25%23%27%2A~_.-", "");
        string hier = AboutInfo.DeviceLinkHere().ToLowerInvariant();
        Check("Link: ohne Rechner- und Benutzernamen (SI-7)",
              (Environment.MachineName.Length < 4 || !hier.Contains(Environment.MachineName.ToLowerInvariant()))
              && (Environment.UserName.Length < 4 || !hier.Contains(Environment.UserName.ToLowerInvariant())), "");
        Check("Link: nur https, Plattform wie in geraet.yml", AboutInfo.DeviceTemplate.StartsWith("https://") && AboutInfo.Platform == "Windows"
              && AboutInfo.DeviceLinkHere().StartsWith(AboutInfo.DeviceTemplate + "&plattform=Windows"), "");
        Check("Gerätename aus Hersteller und Modell", AboutInfo.DeviceModel("samsung", "SM-S918B") == "samsung SM-S918B" && AboutInfo.DeviceModel("LENOVO", "LENOVO 20XW") == "LENOVO 20XW"
              && AboutInfo.DeviceModel("", "Pixel 7") == "Pixel 7" && AboutInfo.DeviceModel("Dell", "") == "Dell" && AboutInfo.DeviceModel(null, null) == "", "");
        Check("Windows kurz für die Vorlage", AboutInfo.SystemShort("22631", "23H2") == "Windows 11 23H2" && AboutInfo.SystemShort("19045", "") == "Windows 10" && AboutInfo.SystemShort("", "x") == "Windows", "");
        Check("Texte der Info nach Entscheidung des Besitzers", AboutInfo.Promise == "Keine Werbung, kein Tracking, keine Server außer WebUntis."
              && AboutInfo.DebugHint == "Für Fehlermeldungen: Versionen, ohne Namen, Schulen oder Zugänge."
              && AboutInfo.DiagnoseHint.StartsWith("Die Diagnose zeichnet auf, wie WebUntis auf deine Zugänge antwortet. Namen und Texte werden durch Platzhalter ersetzt, Kennungen durch fortlaufende Nummern; Passwörter kommen nie hinein.")
              && AboutInfo.NoAccount == "Bitte zuerst einen Zugang hinzufügen." && AboutInfo.DiagnoseRunning == "Diagnose wird erstellt … (kann eine halbe Minute dauern)", "");
        Check("Urheberzeile wie unter Linux", AboutInfo.CopyrightLine == "© 2026 tgd1975 · MIT-Lizenz", AboutInfo.CopyrightLine);
        Check("Fester Fehlertext der Diagnose", AboutInfo.DiagnoseFailed == "Die Diagnose konnte nicht erstellt werden.", AboutInfo.DiagnoseFailed);
        Check("„Kopiert“ springt nach 2 s zurück auf „Kopieren“", AboutInfo.Copy == "Kopieren" && AboutInfo.Copied == "Kopiert" && AboutInfo.CopiedMs == 2000, "");
        string src = FindInRepo(Path.Combine("windows", "src", "About.cs"));
        if (src == null) Check("About.cs gefunden (STUNDENPLAN_REPO setzen)", false, "");
        else
        {
            string code = File.ReadAllText(src, Encoding.UTF8);
            int cd = code.IndexOf("void CreateDiagnose()", StringComparison.Ordinal);
            string body = cd < 0 ? "" : code.Substring(cd, code.IndexOf("static LinkLabel Link", cd, StringComparison.Ordinal) - cd);
            Check("Diagnose-Fehler zeigt nur den festen Text, nie ex.Message", body.Contains("AboutInfo.DiagnoseFailed") && !body.Contains("ex.Message") && !body.Contains("error ="), "");
            Check("„Kopiert“ nutzt den Zeitgeber", code.Contains("copyTimer.Tick") && code.Contains("AboutInfo.CopiedMs"), "");
        }
        string versionen = FindInRepo(Path.Combine("tools", "versionen.py"));
        if (versionen == null) Check("Vorabbezeichnung wie VORAB (tools/versionen.py nicht gefunden – STUNDENPLAN_REPO setzen)", false, "");
        else
        {
            var m = System.Text.RegularExpressions.Regex.Match(File.ReadAllText(versionen, Encoding.UTF8), @"^VORAB\s*=\s*(None|""([a-z]+)"")\s*$", System.Text.RegularExpressions.RegexOptions.Multiline);
            // VORAB = None (stabile Phase): die CI trägt dann nur noch X.Y.Z.0 ein, die Bezeichnung wird nicht mehr gebraucht
            Check("Vorabbezeichnung wie VORAB", m.Success && (m.Groups[2].Value.Length == 0 || m.Groups[2].Value == AboutInfo.PreRelease),
                  m.Success ? (m.Groups[2].Success ? m.Groups[2].Value : "None") + " / " + AboutInfo.PreRelease : "VORAB nicht gefunden");
        }
        string tokens = FindInRepo(Path.Combine("docs", "gestaltung", "tokens.json"));
        if (tokens == null) Check("Links in accent (tokens.json nicht gefunden – STUNDENPLAN_REPO setzen)", false, "");
        else
        {
            string accent = "", cancel = "";
            foreach (object t in Json.Arr(Json.Get(Json.Obj(Json.Get(Json.Obj(Json.Parse(File.ReadAllText(tokens, Encoding.UTF8))), "color")), "tokens")))
            {
                var td = Json.Obj(t);
                if (Json.Str(td, "name") == "accent") accent = Json.Str(Json.Obj(Json.Get(td, "value")), "light");
                if (Json.Str(td, "name") == "cancel") cancel = Json.Str(Json.Obj(Json.Get(td, "value")), "light");
            }
            Check("Fehlerfarbe cancel (hell) aus tokens.json", cancel.Length == 7 && cancel == Brand.CancelLight, cancel + " / " + Brand.CancelLight);
            string srcDir = Path.GetDirectoryName(FindInRepo(Path.Combine("windows", "src", "About.cs")));
            var rot = new List<string>();
            foreach (string f in Directory.GetFiles(srcDir, "*.cs")) if (File.ReadAllText(f, Encoding.UTF8).Contains("Color.Firebrick")) rot.Add(Path.GetFileName(f));
            Check("Fehlerfarbe überall Brand.CancelLight, kein Color.Firebrick", rot.Count == 0, string.Join(", ", rot.ToArray()));
            Check("Links in accent (hell) aus tokens.json", accent.Length == 7 && accent == SettingsFormColors(), accent + " / " + SettingsFormColors());
        }
        string file = FindInRepo("LICENSE");
        if (file == null) Check("Lizenztext wie LICENSE (Datei nicht gefunden – STUNDENPLAN_REPO setzen)", false, "");
        else
        {
            string expected = File.ReadAllText(file, Encoding.UTF8).Replace("\r\n", "\n").Trim();
            Check("Lizenztext wie LICENSE", AboutInfo.License.Replace("\r\n", "\n").Trim() == expected && expected.StartsWith("MIT License"), file);
        }
    }
    // ------------------------------------------------------------ Diagnose
    static string Json2(object v) { return Diagnose.Format(v); }
}
