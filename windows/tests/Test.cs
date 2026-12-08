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

class T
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
        Section("Tageslogik (Mock)", DayLogic);
        Section("Parser", Parsing);
        Section("Übersicht", OverviewOrder);
        Section("Klassenbucheinträge, Abwesenheiten, Mitteilungen", ClassregAndMessages);
        Section("Sammelwidget: Reiter", CombinedTabs);
        Section("Sammelwidget: Liste", CombinedList);
        Section("Mock: Schülerkonto", StudentAccount);
        Section("Mock: Eltern-Konto", ParentAccount);
        Section("Mock: Rückfall Tests", ExamFallback);
        Section("Mock: Klassenbuch nicht freigegeben", ClassregMethodMissing);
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
        Console.WriteLine(fails == 0 ? "ALL OK (" + passes + " Prüfungen)" : fails + " FAILED, " + passes + " OK");
        Environment.Exit(fails == 0 ? 0 : 1);
        return 0;
    }

    // ------------------------------------------------------------ Tageslogik (wie bisher)
    static void DayLogic()
    {
        var c = new UntisClient(Mock, "gym-musterstadt");
        c.Login("max", "geheim");
        var all = c.GetTimetable(c.PersonId, c.PersonType, new DateTime(2026, 11, 30), new DateTime(2026, 12, 13));
        Timetable.ApplyTimegrid(all, c.GetTimegrid());
        c.Logout();
        Func<DateTime, DayView> pick = delegate (DateTime now) { return Timetable.PickDay(all, now); };
        DayView v;
        v = pick(new DateTime(2026, 11, 30, 7, 0, 0)); Check("Mo 07:00 heute", v.IsToday && v.Title == "Heute" && v.Lessons.Count == 5, v.Title + " " + v.DateText + " n=" + v.Lessons.Count);
        v = pick(new DateTime(2026, 11, 30, 15, 29, 0)); Check("Mo 15:29 heute", v.IsToday, v.Title);
        v = pick(new DateTime(2026, 11, 30, 15, 30, 0)); Check("Mo 15:30 morgen", v.Title == "Morgen" && v.Date == new DateTime(2026, 12, 1), v.Title + " " + v.DateText);
        v = pick(new DateTime(2026, 12, 3, 11, 19, 0)); Check("Do 11:19 heute (Sport entfällt)", v.IsToday, v.Title);
        v = pick(new DateTime(2026, 12, 3, 11, 20, 0)); Check("Do 11:20 morgen", v.Title == "Morgen", v.Title + " " + v.DateText);
        v = pick(new DateTime(2026, 12, 4, 12, 25, 0)); Check("Fr 12:25 -> Montag", v.Title == "Montag" && v.Date == new DateTime(2026, 12, 7), v.Title + " " + v.DateText);
        v = pick(new DateTime(2026, 12, 5, 9, 0, 0)); Check("Sa -> Montag", v.Title == "Montag", v.Title);
        v = pick(new DateTime(2026, 12, 13, 9, 0, 0)); Check("ausserhalb -> leer", !v.HasDay, v.HasDay.ToString());
        v = pick(new DateTime(2026, 11, 30, 7, 0, 0));
        var l0 = v.Lessons[0]; Check("Doppelstunde 1-2", l0.PeriodFrom == "1" && l0.PeriodTo == "2" && l0.Start == 800 && l0.End == 930, l0.PeriodFrom + "-" + l0.PeriodTo + " " + l0.Start + "-" + l0.End);
        Check("Klasse aus kl", l0.ClassId == 71 && l0.ClassName == "8b", l0.ClassId + " " + l0.ClassName);
        Check("Entfall", v.Lessons[1].Cancelled && v.Lessons[1].Info.Contains("Fortbildung"), v.Lessons[1].Info);
        Check("Raumänderung", v.Lessons[2].RoomChanged && v.Lessons[2].RoomOrg == "101", v.Lessons[2].RoomOrg);
        v = pick(new DateTime(2026, 12, 1, 7, 0, 0));
        Check("Vertretung", v.Lessons[1].TeacherChanged && v.Lessons[1].TeacherOrg == "WEB" && v.Lessons[1].Irregular, v.Lessons[1].TeacherOrg);
        try { var x = new UntisClient("127.0.0.1:8765", "gym-musterstadt"); Check("Normalize ohne Schema -> https", x.BaseUrl == "https://127.0.0.1:8765", x.BaseUrl); } catch (Exception e) { Check("Normalize", false, e.Message); }
        string school = MockConst("SCHULE_MIT_BINDESTRICH");
        string u1 = "https://" + Server + "/WebUntis/?school=" + school.Replace(" ", "+").Replace("-", "%2D") + "#/basic/login";   // wie ein Browser Leerzeichen und Strich schreibt
        Check("SchoolFromUrl", UntisClient.SchoolFromUrl(u1) == school, UntisClient.SchoolFromUrl(u1));
        Check("NormalizeServer URL", UntisClient.NormalizeServer("https://" + Server + "/WebUntis/?school=x#/a") == "https://" + Server, UntisClient.NormalizeServer("https://" + Server + "/WebUntis/?school=x#/a"));
    }

    // ------------------------------------------------------------ Parser
    static void Parsing()
    {
        object[] dates = { 20261207, 20261207L, "20261207", "2026-12-07", "2026-12-07T08:00", "2026-12-07T08:00:00+01:00", " 2026-12-07 " };
        foreach (object d in dates) Check("parse_date " + d, Parse.Date(d) == 20261207, Parse.Date(d).ToString());
        Check("parse_date null/leer/Unsinn", Parse.Date(null) == 0 && Parse.Date("") == 0 && Parse.Date("morgen") == 0 && Parse.Date(123) == 0, "");
        object[][] times = { new object[] { 745, 745 }, new object[] { "0745", 745 }, new object[] { "07:45", 745 }, new object[] { "7:45", 745 },
                             new object[] { "2026-12-07T07:45", 745 }, new object[] { "2026-12-07T13:05:00Z", 1305 }, new object[] { null, 0 }, new object[] { "x", 0 } };
        foreach (object[] t in times) Check("parse_time " + t[0], Parse.Time(t[0]) == (int)t[1], Parse.Time(t[0]).ToString());
        Check("strip_html", Parse.StripHtml("<p>Wegen der <b>Lehrerkonferenz</b> ist frei.</p>") == "Wegen der Lehrerkonferenz ist frei.", Parse.StripHtml("<p>Wegen der <b>Lehrerkonferenz</b> ist frei.</p>"));
        Check("strip_html Umbruch/Entity", Parse.StripHtml("A<br/>B &amp;  C&nbsp;&uuml;") == "A\nB & C ü", Parse.StripHtml("A<br/>B &amp;  C&nbsp;&uuml;"));
        var x = (IDictionary<string, object>)Json.Parse("{\"reason\":\"Verspätung\",\"isExcused\":false,\"startDate\":20261201,\"startTime\":800,\"endTime\":845}");
        var a = Parse.Absence(x);
        Check("parse_absence Verspätung offen", a.Kind == "late" && a.Status == "offen" && a.Excused == false && a.Date == 20261201, a.Kind + " " + a.Status);
        var h = Parse.Homework((IDictionary<string, object>)Json.Parse("{\"id\":5,\"dueDate\":\"2026-12-08\",\"subject\":{\"name\":\"Mathematik\"},\"homework\":\"<b>S. 4</b>\",\"completed\":true}"));
        Check("parse_homework", h.Subject == "Mathematik" && h.DueDate == 20261208 && h.Text == "S. 4" && h.Completed, h.Subject + " " + h.Text);
        Check("parse_homework ohne Fälligkeit -> null", Parse.Homework((IDictionary<string, object>)Json.Parse("{\"id\":5}")) == null, "");
        Check("DayLabel", Views.DayLabel(20261207, new DateTime(2026, 12, 7)) == "heute" && Views.DayLabel(20261208, new DateTime(2026, 12, 7)) == "morgen"
              && Views.DayLabel(20261206, new DateTime(2026, 12, 7)) == "gestern" && Views.DayLabel(20261210, new DateTime(2026, 12, 7)) == "Do 10.12.",
              Views.DayLabel(20261210, new DateTime(2026, 12, 7)));
        Check("Cut", Views.Cut("abcdefgh", 5) == "abcd…" && Views.Cut("a\nb", 5) == "a b", Views.Cut("abcdefgh", 5));
    }

    // ------------------------------------------------------------ Übersicht
    static Lesson L(int date, int start, int end, string su, string sul, string code, string pf)
    {
        var l = new Lesson(); l.Date = date; l.Start = start; l.End = end; l.Subject = su; l.SubjectLong = sul; l.Code = code;
        l.PeriodFrom = l.PeriodTo = pf; return l;
    }

    static void OverviewOrder()
    {
        var cd = new ChildData(new Child(1, "Max Muster"));
        cd.Lessons.Add(L(20261207, 800, 845, "M", "Mathe", "cancelled", "1"));
        cd.Lessons.Add(L(20261207, 845, 930, "D", "Deutsch", "", ""));
        var e = new Exam(); e.Id = 1; e.Date = 20261209; e.Start = 800; e.End = 930; e.Subject = "Mathe"; e.Kind = "Schularbeit"; cd.Exams.Add(e);
        var h1 = new Homework(); h1.Id = 1; h1.Subject = "Englisch"; h1.DueDate = 20261208; h1.Text = "Vokabeln"; cd.Homework.Add(h1);
        var h2 = new Homework(); h2.Id = 2; h2.Subject = "Bio"; h2.DueDate = 20261208; h2.Completed = true; cd.Homework.Add(h2);
        var c = new ClassregItem(); c.Kind = "entry"; c.Date = 20261204; c.Title = "Hausübung vergessen"; c.Subject = "Deutsch"; cd.Classreg.Add(c);
        var msgs = new List<MessageItem>();
        var m1 = new MessageItem(); m1.Id = 1; m1.Kind = "message"; m1.Date = 20261206; m1.Subject = "Elternabend"; m1.Unread = true; msgs.Add(m1);
        var m2 = new MessageItem(); m2.Id = 2; m2.Kind = "message"; m2.Date = 20261201; m2.Subject = "alt"; msgs.Add(m2);
        var items = Views.Overview(new List<ChildData> { cd }, null, msgs, new DateTime(2026, 12, 7, 7, 0, 0), 12);
        string kinds = Join(items, delegate (OverviewItem i) { return i.Kind; });
        Check("Reihenfolge", kinds == "message,cancel,homework,exam,entry", kinds);
        Check("Eintrag heißt Klassenbucheintrag", items[items.Count - 1].Title == "Klassenbucheintrag", items[items.Count - 1].Title);
        Check("Stundennummer im Titel", items.Count > 1 && items[1].Title.Contains("1. Std"), items.Count > 1 ? items[1].Title : "");
        Check("ein Kind: kein Name", items.Count > 1 && items[1].Child == "", "");
        // nach dem Ende der entfallenen Stunde fällt sie heraus
        items = Views.Overview(new List<ChildData> { cd }, null, msgs, new DateTime(2026, 12, 7, 9, 0, 0), 12);
        Check("vergangene Änderung weg", !Join(items, delegate (OverviewItem i) { return i.Kind; }).Contains("cancel"), Join(items, delegate (OverviewItem i) { return i.Kind; }));
        // zwei Kinder: Vorname (Anzeigename) wird mitgeführt
        var cd2 = new ChildData(new Child(2, "Mia Muster"));
        var h3 = new Homework(); h3.Subject = "Deutsch"; h3.DueDate = 20261207; h3.Text = "Lesen"; cd2.Homework.Add(h3);
        items = Views.Overview(new List<ChildData> { cd, cd2 }, new List<string> { "Max Muster", "Mia Muster" }, new List<MessageItem>(), new DateTime(2026, 12, 7, 7, 0, 0), 12);
        string who = Join(items, delegate (OverviewItem i) { return i.Kind + ":" + i.Child; });
        Check("zwei Kinder mit Vorname", who == "cancel:Max,homework:Mia,homework:Max,exam:Max,entry:Max", who);
        Check("Limit", Views.Overview(new List<ChildData> { cd, cd2 }, null, msgs, new DateTime(2026, 12, 7, 7, 0, 0), 3).Count == 3, "");
    }

    // ------------------------------------------------------------ Klassenbucheinträge, Abwesenheiten, Mitteilungen
    static ClassregItem CR(string kind, int date, int start, int end, string title, string status, bool? excused)
    {
        var c = new ClassregItem(); c.Kind = kind; c.Date = date; c.Start = start; c.End = end; c.Title = title ?? ""; c.Status = status ?? ""; c.Excused = excused;
        return c;
    }

    static MessageItem Msg(int id, string kind, int date, int time, string subject, string sender, string preview, bool unread)
    {
        var m = new MessageItem(); m.Id = id; m.Kind = kind; m.Date = date; m.Time = time; m.Subject = subject; m.Sender = sender; m.Preview = preview; m.Unread = unread;
        return m;
    }

    static void ClassregAndMessages()
    {
        DateTime today = new DateTime(2026, 12, 7);
        var cr = new List<ClassregItem> { CR("entry", 20261201, 0, 0, "", "", null), CR("absence", 20261204, 800, 1310, "", "", null),
                                          CR("late", 20261204, 1000, 1010, "", "", null), CR("entry", 20261001, 0, 0, "", "", null) };
        Check("ClassregView: nur Einträge", Join(Views.ClassregView(cr, today, 30, true), delegate (ClassregItem c) { return c.Date.ToString(); }) == "20261201",
              Join(Views.ClassregView(cr, today, 30, true), delegate (ClassregItem c) { return c.Date.ToString(); }));
        Check("ClassregView: Abwesenheiten neueste zuerst", Join(Views.ClassregView(cr, today, 30, false), delegate (ClassregItem c) { return c.Start.ToString(); }) == "1000,800",
              Join(Views.ClassregView(cr, today, 30, false), delegate (ClassregItem c) { return c.Start.ToString(); }));

        // Klassenbucheinträge und Abwesenheiten getrennt (Daten wie der Mock)
        var max = new List<ClassregItem> { CR("absence", 20261202, 800, 1310, "Krankheit", "offen", false),
                                           CR("late", 20261125, 800, 845, "Verspätung", "entschuldigt", true) };
        var e = CR("entry", 20261205, 0, 0, "Hausübung vergessen", "", null); e.Subject = "Deutsch"; max.Add(e);
        var entries = Views.ClassregRows(max, today, 12);
        Check("Klassenbucheinträge: nur Einträge", Join(entries, delegate (ListRow r) { return r.Title; }) == "Hausübung vergessen" && entries[0].Right == "Deutsch"
              && entries[0].Accent == "", Join(entries, delegate (ListRow r) { return r.Title; }));
        var abs = Views.AbsenceRows(max, today, 12);
        Check("Abwesenheiten: Abwesend, Verspätung", Join(abs, delegate (ListRow r) { return r.Title; }) == "Abwesend: Krankheit,Verspätung", Join(abs, delegate (ListRow r) { return r.Title; }));
        Check("Abwesenheiten: offen in Rot", abs[0].Right == "offen" && abs[0].Accent == "red" && abs[0].RightMarked && abs[0].Detail == "08:00–13:10"
              && abs[1].Accent == "" && abs[1].Right == "entschuldigt", abs[0].Right + " " + abs[0].Accent + " " + abs[0].Detail);
        Check("Abwesenheiten: keine bei nur Einträgen", Views.AbsenceRows(new List<ClassregItem> { e }, today, 12).Count == 0, "");
        Check("Bereichstitel wie in WebUntis", Views.SectionTitle("classreg") == "Klassenbucheinträge" && Views.SectionTitle("absences") == "Abwesenheiten"
              && Views.SectionTitle("messages") == "Mitteilungen", Views.SectionTitle("classreg"));
        Check("Widget-Arten", string.Join(",", Config.Kinds) == "timetable,homework,exams,classreg,absences,messages,all,overview"
              && Config.KindTitle("classreg") == "Klassenbucheinträge" && Config.KindTitle("absences") == "Abwesenheiten" && Config.KindTitle("messages") == "Mitteilungen",
              string.Join(",", Config.Kinds));

        // Mitteilungen: Nachrichten des Tages zuerst, ungelesene immer, gelesene der letzten 30 Tage
        var msgs = new List<MessageItem> { Msg(1, "news", 20261130, 0, "Schulfrei", "", "Lehrerkonferenz", false),
                                           Msg(31, "message", 20261129, 1015, "Elternabend", "Schmidt", "Liebe Eltern", true),
                                           Msg(30, "message", 20261121, 800, "Wandertag", "Direktion", "Schuhe", false),
                                           Msg(20, "message", 20261001, 800, "Alt und gelesen", "Direktion", "", false),
                                           Msg(19, "message", 20260901, 800, "Alt, ungelesen", "Direktion", "", true),
                                           Msg(31, "message", 20261129, 1015, "Elternabend", "Schmidt", "Liebe Eltern", true) };   // doppelt (zweiter Zugang)
        DateTime nov30 = new DateTime(2026, 11, 30);
        var rows = Views.MessageRows(msgs, nov30, 12);
        Check("Mitteilungen: Auswahl und Reihenfolge", Join(rows, delegate (ListRow r) { return r.Title; }) == "Schulfrei,Elternabend,Wandertag,Alt, ungelesen",
              Join(rows, delegate (ListRow r) { return r.Title; }));
        Check("Mitteilungen: Symbole", Join(rows, delegate (ListRow r) { return r.Symbol; }) == "★,✉,✉,✉", Join(rows, delegate (ListRow r) { return r.Symbol; }));
        Check("Mitteilungen: Ungelesenes in Akzentfarbe", Join(rows, delegate (ListRow r) { return r.Accent; }) == "accent,accent,,accent"
              && rows[1].LeftMarked && rows[1].SymbolMarked && !rows[2].SymbolMarked, Join(rows, delegate (ListRow r) { return r.Accent; }));
        Check("Mitteilungen: Absender, Tag, Vorschau", rows[1].Right == "Schmidt" && rows[1].Left == "gestern" && rows[1].Detail == "Liebe Eltern", rows[1].Right + " " + rows[1].Left);
        var noSubject = Views.MessageRows(new List<MessageItem> { Msg(2, "news", 20261130, 0, "", "", "", false), Msg(3, "message", 20261130, 0, "", "", "", true) }, nov30, 12);
        Check("Mitteilungen: ohne Betreff", Join(noSubject, delegate (ListRow r) { return r.Title; }) == "Nachricht des Tages,Mitteilung", Join(noSubject, delegate (ListRow r) { return r.Title; }));

        // Fehler der Mitteilungen je Zugang; Zugänge mit allgemeinem Fehler zählen nicht
        var broken = new AccountData(); broken.MessagesError = "Keine Berechtigung.";
        var down = new AccountData(); down.Error = "Keine Verbindung."; down.MessagesError = "Keine Verbindung.";
        var fine = new AccountData();
        string one = Views.MessagesError(new List<string> { "eltern" }, new List<AccountData> { broken }, false);
        Check("Mitteilungen: Fehler", one == "⚠ Mitteilungen: Keine Berechtigung.", one);
        string multi = Views.MessagesError(new List<string> { "max", "eltern", "mia" }, new List<AccountData> { down, broken, fine }, true);
        Check("Mitteilungen: Fehler mit Zugang", multi == "⚠ Mitteilungen: eltern: Keine Berechtigung.", multi);
    }

    // ------------------------------------------------------------ Sammelwidget: Reiter
    static void CombinedTabs()
    {
        Check("alle Reiter ohne Auswahl", string.Join(",", Views.ShownTabs(new List<string>()).ToArray()) == "timetable,homework,exams,classreg,absences,messages"
              && Views.ShownTabs(null).Count == 6, string.Join(",", Views.ShownTabs(new List<string>()).ToArray()));
        string labels = "";
        foreach (string s in Views.Sections) labels += (labels.Length > 0 ? "|" : "") + Views.TabLabel(s);
        Check("kurze Beschriftungen", labels == "Plan|HÜ|Tests|Einträge|Abwesend|Mitteil.", labels);
        var chosen = new List<string> { "messages", "absences", "classreg", "quatsch" };
        Check("gewählte Reiter in fester Reihenfolge", string.Join(",", Views.ShownTabs(chosen).ToArray()) == "classreg,absences,messages",
              string.Join(",", Views.ShownTabs(chosen).ToArray()));
        Check("aktiver Reiter fällt auf den ersten zurück", Views.ActiveTab("timetable", chosen) == "classreg" && Views.ActiveTab("messages", chosen) == "messages"
              && Views.ActiveTab("quatsch", new List<string>()) == "timetable" && Views.ActiveTab(null, chosen) == "classreg", Views.ActiveTab("timetable", chosen));
        Check("nur Unbekanntes = alle", Views.ShownTabs(new List<string> { "quatsch" }).Count == 6, "");
        var t = Views.ToggleTab(new List<string>(), "timetable");
        Check("Reiter abwählen", string.Join(",", t.ToArray()) == "homework,exams,classreg,absences,messages", string.Join(",", t.ToArray()));
        Check("alle wieder gewählt = leer", Views.ToggleTab(t, "timetable").Count == 0, string.Join(",", Views.ToggleTab(t, "timetable").ToArray()));
        var last = Views.ToggleTab(new List<string> { "messages" }, "messages");
        Check("mindestens ein Reiter bleibt", string.Join(",", last.ToArray()) == "messages", string.Join(",", last.ToArray()));
        Check("Reiter dazu", string.Join(",", Views.ToggleTab(new List<string> { "messages" }, "homework").ToArray()) == "homework,messages", "");
    }

    // ------------------------------------------------------------ Sammelwidget: Liste
    static void CombinedList()
    {
        // dasselbe Beispiel wie list_cut in linux/test_stundenplan.py
        int more;
        Check("Stundenplan ganz", Views.ListCut("timetable", 8, out more) == 8 && more == 0, more.ToString());
        Check("fünf Hausübungen: drei und zwei weitere", Views.ListCut("homework", 5, out more) == 3 && more == 2, more.ToString());
        Check("drei Tests: alle", Views.ListCut("exams", 3, out more) == 3 && more == 0, more.ToString());
        Check("zwei Einträge: beide", Views.ListCut("classreg", 2, out more) == 2 && more == 0, more.ToString());
        Check("vier Mitteilungen: drei und eine weitere", Views.ListCut("messages", 4, out more) == 3 && more == 1, more.ToString());
        Check("keine Abwesenheiten", Views.ListCut("absences", 0, out more) == 0 && more == 0, more.ToString());
        Check("Text „+ N weitere“", Views.ListMoreText(2) == "+ 2 weitere", Views.ListMoreText(2));
        Check("Überschriften wie unter Linux", Views.ListHeading("timetable", "Heute", "Mo, 09.11.") == "Stundenplan – Heute (Mo, 09.11.)"
              && Views.ListHeading("timetable", "", "") == "Stundenplan" && Views.ListHeading("classreg", "", "") == "Klassenbucheinträge"
              && Views.ListHeading("messages", "", "") == "Mitteilungen", Views.ListHeading("timetable", "Heute", "Mo, 09.11."));
        Check("Kopf der Liste: mit Kinderzeile „Heute“, sonst der Vorname", Views.ListTitle(true, "Max") == "Heute" && Views.ListTitle(false, "Max") == "Max", "");
        Check("Darstellung: nur „tabs“ sind Reiter", Views.IsTabs("tabs") && Views.IsTabs(" Tabs ") && !Views.IsTabs("list") && !Views.IsTabs("quatsch")
              && !Views.IsTabs("") && !Views.IsTabs(null), "");
        Check("neues Widget: Liste", new WidgetDef().Presentation == Views.PresentationList, new WidgetDef().Presentation);
    }

    // ------------------------------------------------------------ gegen den Mock
    static void StudentAccount()
    {
        Get(Mock + "/_config?examsRest=200");
        var acc = UntisClient.FetchAccount(Mock, "gym-musterstadt", "max", "geheim", "", DateTime.Today);
        Check("ein Kind", acc.Children.Count == 1, acc.Children.Count.ToString());
        var cd = acc.Children[0];
        Check("Kind Max 8b", cd.Child.Id == 1234 && cd.Child.Name == "Max Muster" && cd.Child.ClassId == 71 && cd.Child.ClassName == "8b",
              cd.Child.Id + " " + cd.Child.Name + " " + cd.Child.ClassId + " " + cd.Child.ClassName);
        Check("keine Bereichsfehler", cd.Errors.Count == 0, string.Join("; ", new List<string>(cd.Errors.Values).ToArray()));
        bool periods = cd.Lessons.Count > 0;
        foreach (var l in cd.Lessons) if (l.PeriodFrom.Length == 0) periods = false;
        Check("Stunden mit Stundennummern", periods, cd.Lessons.Count.ToString());
        int done = 0; foreach (var h in cd.Homework) if (h.Completed) done++;
        Check("4 Hausübungen, 1 erledigt", cd.Homework.Count == 4 && done == 1, cd.Homework.Count + "/" + done);
        Check("2 Tests, zuerst Mathematik", cd.Exams.Count == 2 && cd.Exams[0].Subject == "Mathematik" && cd.Exams[0].Start == 800 && cd.Exams[0].Kind == "Schularbeit",
              cd.Exams.Count > 0 ? cd.Exams[0].Subject + " " + cd.Exams[0].Start : "");
        var kinds = new List<string>();
        foreach (var c in cd.Classreg) if (!kinds.Contains(c.Kind)) kinds.Add(c.Kind);
        kinds.Sort();
        Check("Abwesenheit, Verspätung, Klassenbucheintrag", string.Join(",", kinds.ToArray()) == "absence,entry,late", string.Join(",", kinds.ToArray()));
        var mk = new List<string>();
        foreach (var m in acc.Messages) if (!mk.Contains(m.Kind)) mk.Add(m.Kind);
        mk.Sort();
        Check("Nachricht und Mitteilung", string.Join(",", mk.ToArray()) == "message,news", string.Join(",", mk.ToArray()));
        string news = ""; foreach (var m in acc.Messages) if (m.Kind == "news") news = m.Subject;
        Check("Nachricht des Tages", news == "Schulfrei am Freitag", news);
        bool unread = false; foreach (var m in acc.Messages) if (m.Kind == "message" && m.Unread && m.Subject.StartsWith("Elternabend") && m.Sender == "Schmidt") unread = true;
        Check("ungelesene Mitteilung", unread, "");
        Check("kein Kontofehler", acc.Error == "" && acc.MessagesError == "", acc.Error + acc.MessagesError);

        // Header der REST-Aufrufe: Bearer-Token und Tenant-Id (außer app/data), Sitzungs-Cookie
        var log = (object[])Json.Parse(Get(Mock + "/_log"));
        var rest = new List<IDictionary<string, object>>();
        foreach (object o in log)
        {
            var d = (IDictionary<string, object>)o;
            string path = Json.Str(d, "path");
            if (path.Contains("/api/rest/") && !path.EndsWith("app/data")) rest.Add(d);
        }
        bool ok = rest.Count >= 4;
        for (int i = Math.Max(0, rest.Count - 4); i < rest.Count; i++)
        {
            var d = rest[i];
            if (Json.Str(d, "tenant") != "4711" || !Json.Str(d, "auth").StartsWith("Bearer ") || !Json.Str(d, "cookie").Contains("JSESSIONID=")
                || !Json.Str(d, "cookie").Contains("schoolname=")) ok = false;
        }
        Check("REST mit Bearer, Tenant-Id 4711 und Cookie", ok, rest.Count + " REST-Aufrufe");
        bool appData = false;
        foreach (object o in log)
        {
            var d = (IDictionary<string, object>)o;
            if (Json.Str(d, "path").EndsWith("app/data") && Json.Str(d, "auth").StartsWith("Bearer ") && Json.Get(d, "tenant") == null) appData = true;
        }
        Check("app/data ohne Tenant-Id", appData, "");
        IDictionary<string, object> last = null;   // letzter Aufruf vor GET /_log
        foreach (object o in log) { var d = (IDictionary<string, object>)o; if (Json.Str(d, "path") != "/_log") last = d; }
        Check("zum Schluss abgemeldet", Json.Str(last, "method") == "logout", Json.Str(last, "method"));

        // Abwesenheiten und Klassenbucheinträge sind getrennte Abrufe: einer kann scheitern, der andere nicht
        var c2 = new UntisClient(Mock, "gym-musterstadt");
        c2.Login("max", "geheim");
        try
        {
            Check("Klassenbucheinträge allein", Join(c2.GetClassreg(new Child(1234, "Max Muster"), DateTime.Today), delegate (ClassregItem ci) { return ci.Kind; }) == "entry,entry", "");
            Check("Abwesenheiten allein", c2.GetAbsences(new Child(1234, "Max Muster"), DateTime.Today).Count == 2, "");
            try { c2.GetAbsences(new Child(1235, "Mia Muster"), DateTime.Today); Check("Abwesenheiten fremdes Kind: Fehler", false, "kein Fehler"); }
            catch (UntisException ex) { Check("Abwesenheiten fremdes Kind: Fehler", true, ex.Message); }
        }
        finally { c2.Logout(); }
    }

    static void ParentAccount()
    {
        Get(Mock + "/_config?examsRest=200");
        var acc = UntisClient.FetchAccount(Mock, "gym-musterstadt", "eltern", "geheim", "", DateTime.Today);
        string names = Join(acc.Children, delegate (ChildData c) { return c.Child.Name; });
        Check("zwei Kinder", names == "Max Muster,Mia Muster", names);
        if (acc.Children.Count < 2) return;
        var max = acc.Children[0]; var mia = acc.Children[1];
        Check("Mia: Klasse 5a", mia.Child.Id == 1235 && mia.Child.ClassId == 52 && mia.Child.ClassName == "5a", mia.Child.ClassId + " " + mia.Child.ClassName);
        Check("Mia: 2 Hausübungen (nur ihre Klasse)", mia.Homework.Count == 2, mia.Homework.Count.ToString());
        Check("Mia: Test Deutsch", Join(mia.Exams, delegate (Exam e) { return e.Subject; }) == "Deutsch", Join(mia.Exams, delegate (Exam e) { return e.Subject; }));
        Check("Mia: nur Klassenbucheintrag", Join(mia.Classreg, delegate (ClassregItem c) { return c.Kind; }) == "entry", Join(mia.Classreg, delegate (ClassregItem c) { return c.Kind; }));
        bool all5a = mia.Lessons.Count > 0;
        foreach (var l in mia.Lessons) if (l.ClassName != "5a") all5a = false;
        Check("Mia: Stundenplan 5a", all5a, mia.Lessons.Count.ToString());
        Check("Max: 4 Hausübungen, 2 Tests", max.Homework.Count == 4 && max.Exams.Count == 2 && max.Child.ClassName == "8b", max.Homework.Count + "/" + max.Exams.Count);
        Check("keine Bereichsfehler", max.Errors.Count == 0 && mia.Errors.Count == 0, "");
        // Übersicht über beide Kinder
        var items = Views.Overview(new List<ChildData> { max, mia }, null, acc.Messages, DateTime.Now, 12);
        bool both = false, maxSeen = false;
        foreach (var i in items) { if (i.Child == "Mia") both = true; if (i.Child == "Max") maxSeen = true; }
        Check("Übersicht mit Max und Mia", both && maxSeen && items.Count > 0, items.Count + " Einträge");
    }

    static void ClassregMethodMissing()
    {
        Get(Mock + "/_config?classreg=0");
        AccountData acc;
        try { acc = UntisClient.FetchAccount(Mock, "gym-musterstadt", "eltern", "geheim", "", DateTime.Today); }
        finally { Get(Mock + "/_config?classreg=1"); }
        var max = acc.Children[0];
        Check("-32601: ruhiger Hinweis statt Fehler", max.Error("classreg") == Views.ClassregNotOffered, max.Error("classreg"));
        Check("Abwesenheiten trotzdem da", Views.AbsenceRows(max.Classreg, DateTime.Today, 12).Count > 0 && max.Error("absences") == "", max.Error("absences"));
    }

    static void ExamFallback()
    {
        Get(Mock + "/_config?examsRest=403");
        AccountData acc;
        try { acc = UntisClient.FetchAccount(Mock, "gym-musterstadt", "eltern", "geheim", "", DateTime.Today); }
        finally { Get(Mock + "/_config?examsRest=200"); }
        Check("Mia: Test über alten Endpunkt", Join(acc.Children[1].Exams, delegate (Exam e) { return e.Subject; }) == "Deutsch", Join(acc.Children[1].Exams, delegate (Exam e) { return e.Subject; }));
        Check("Max: 2 Tests über alten Endpunkt", acc.Children[0].Exams.Count == 2 && acc.Children[0].Exams[0].Start == 800, acc.Children[0].Exams.Count.ToString());
        Check("kein Fehler für Tests", acc.Children[0].Error("exams") == "", acc.Children[0].Error("exams"));
    }

    static void Errors()
    {
        try { UntisClient.FetchAccount(Mock, "gym-musterstadt", "eltern", "falsch", "", DateTime.Today); Check("falsches Passwort", false, ""); }
        catch (UntisException e) { Check("falsches Passwort -8504", e.Code == -8504, e.Message); }
        try { var x = new UntisClient(Mock, "gym-musterstadt"); x.Login("max", "falsch"); Check("bad pw", false, ""); } catch (UntisException e) { Check("bad pw", e.Code == -8504, e.Message); }
        try { var x = new UntisClient(Mock, "falsch"); x.Login("max", "geheim"); Check("bad school", false, ""); } catch (UntisException e) { Check("bad school", e.Code == -8500, e.Message); }
        try { var x = new UntisClient("http://127.0.0.1:1", "x"); x.Login("max", "geheim"); Check("no conn", false, ""); } catch (UntisException e) { Check("no conn", e.Code == 0, e.Message); }
        var s = UntisClient.SearchSchools("Muster", Mock + "/schoolquery2"); Check("Schulsuche", s.Count == 1 && s[0].LoginName == "gym-musterstadt", s.Count > 0 ? s[0].ToString() : "");
        try { UntisClient.SearchSchools("ab"); Check("Suche zu kurz", false, ""); } catch (UntisException e) { Check("Suche zu kurz", true, e.Message); }
    }

    // ------------------------------------------------------------ Konfiguration
    static void ConfigAndCache()
    {
        string dir = Path.Combine(Path.GetTempPath(), "spw-test-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(dir);
        Config.DirOverride = dir;
        try
        {
            File.WriteAllText(Path.Combine(dir, "config.txt"),
                "server=127.0.0.1:8765\r\nschool=gym-musterstadt\r\nuser=max\r\npassword=b64:" + Convert.ToBase64String(Encoding.UTF8.GetBytes("geheim"))
                + "\r\nclass=\r\nshortNames=1\r\nshowTeacher=0\r\nrefreshMinutes=20\r\ntheme=light\r\nmode=top\r\nwidth=340\r\nopacity=80\r\nx=100\r\ny=200\r\n",
                new UTF8Encoding(false));
            File.WriteAllText(Path.Combine(dir, "cache.json"), "{}");
            var c = Config.Load();
            Check("v1: übernommen", c.Migrated && c.Accounts.Count == 1 && c.Widgets.Count == 1, c.Accounts.Count + "/" + c.Widgets.Count);
            var a = c.Accounts[0]; var w = c.Widgets[0];
            Check("v1: Zugang", a.Server == "127.0.0.1:8765" && a.School == "gym-musterstadt" && a.User == "max" && a.Password == "geheim" && a.Id.Length == 6, a.Label);
            Check("v1: Widget an alter Position", w.Kind == "timetable" && w.X == 100 && w.Y == 200 && w.Width == 340 && w.TopMost && w.ChildKey == "", w.X + "," + w.Y + " " + w.Width);
            Check("v1: Anzeige", c.ShortNames && !c.ShowTeacher && c.RefreshMinutes == 20 && c.Theme == "light" && c.OpacityPercent == 80, "");
            Check("v1: Sicherung und alter Cache", File.Exists(Path.Combine(dir, "config-v1.txt")) && !File.Exists(Path.Combine(dir, "cache.json")), "");
            Check("v1: Sicherung ohne Passwort", !File.ReadAllText(Path.Combine(dir, "config-v1.txt")).Contains("password"), "");
            string saved = File.ReadAllText(Path.Combine(dir, "config.txt"));
            Check("Passwort nur mit DPAPI gespeichert", saved.Contains(".password=dpapi:") && !saved.Contains("b64:") && !saved.Contains("geheim"), "");
            Check("v1: als Version 2 gespeichert", File.ReadAllText(Path.Combine(dir, "config.txt")).Contains("version=2"), "");

            var c2 = Config.Load();
            Check("v2: neu geladen gleich", !c2.Migrated && c2.Accounts.Count == 1 && c2.Accounts[0].Id == a.Id && c2.Accounts[0].Password == "geheim"
                  && c2.Widgets.Count == 1 && c2.Widgets[0].X == 100 && c2.Widgets[0].TopMost, "");
            // zweiter Zugang, weitere Widgets, Namen, Geburtstag, Design
            var b = new Account(); b.Id = c2.NewAccountId(); b.Server = "127.0.0.1:8765"; b.School = "gym-musterstadt"; b.User = "eltern"; b.Password = "ge=heim;ä";
            c2.Accounts.Add(b);
            var w2 = new WidgetDef(); w2.Id = c2.NewWidgetId(); w2.Kind = "all"; w2.Section = "exams"; w2.ChildKey = b.Id + ":1235"; w2.X = -1200; w2.Y = 5; w2.Width = 900;
            w2.Tabs = new List<string> { "messages", "exams" };
            c2.Widgets.Add(w2);
            c2.Aliases[b.Id + ":1235"] = "Mia";
            c2.Birthdays[b.Id + ":1235"] = "06.12.";
            c2.Design = "saisonal"; c2.Festival = "chanukka"; c2.IslamicOffset = -1;
            c2.Save();
            var c3 = Config.Load();
            Check("v2: zwei Zugänge in Reihenfolge", c3.Accounts.Count == 2 && c3.Accounts[1].User == "eltern" && c3.Accounts[1].Password == "ge=heim;ä", c3.Accounts.Count.ToString());
            var w3 = c3.Widgets.Count == 2 ? c3.Widgets[1] : new WidgetDef();
            Check("v2: Widget Sammel mit Kind", w3.Kind == "all" && w3.Section == "exams" && w3.ChildKey == b.Id + ":1235" && w3.X == -1200 && w3.Width == Config.MaxWidth,
                  w3.Kind + " " + w3.Section + " " + w3.ChildKey + " " + w3.Width);
            Check("v2: gewählte Reiter", string.Join(",", w3.Tabs.ToArray()) == "exams,messages" && c3.Widgets[0].Tabs.Count == 0, string.Join(",", w3.Tabs.ToArray()));
            Check("v2: Darstellung gespeichert", w3.Presentation == Views.PresentationList && c3.Widgets[0].Presentation == Views.PresentationList, w3.Presentation);
            w3.Presentation = Views.PresentationTabs;
            c3.Save();
            Check("v2: Reiter bleiben gespeichert", Config.Load().Widgets[1].Presentation == Views.PresentationTabs, Config.Load().Widgets[1].Presentation);
            Check("v2: Kopie mit eigener Reiterliste", c3.Clone().Widgets[1].Tabs != w3.Tabs, "");
            Check("v2: Anzeigename und Geburtstag", c3.Aliases[b.Id + ":1235"] == "Mia" && c3.Birthdays[b.Id + ":1235"] == "06.12.", "");
            Check("v2: Design", c3.Design == "saisonal" && c3.Festival == "chanukka" && c3.IslamicOffset == -1, c3.Festival);
            // bis 2.0.0-beta: Liste mehrerer Feste → das erste, Zuckerfest zählt als Ramadan und Zuckerfest
            string cfgFile = Path.Combine(dir, "config.txt");
            File.WriteAllText(cfgFile, File.ReadAllText(cfgFile).Replace("festival=chanukka", "festivals=zuckerfest,weihnachten"), new UTF8Encoding(false));
            var c4 = Config.Load();
            Check("v2: alte Festliste übernommen", c4.Festival == "ramadan", c4.Festival);
            // Einstellungen älterer Versionen ohne tabs-Zeile: Sammelwidget zeigt alle Reiter
            File.WriteAllText(cfgFile, "version=2\r\nwidget.w1.kind=all\r\nwidget.w1.section=absences\r\nwidget.w2.kind=messages\r\nwidget.w3.kind=all\r\nwidget.w3.tabs=quatsch\r\n",
                              new UTF8Encoding(false));
            var c5 = Config.Load();
            Check("ohne presentation: Liste", c5.Widgets[0].Presentation == Views.PresentationList && c5.Widgets[2].Presentation == Views.PresentationList, c5.Widgets[0].Presentation);
            Check("ohne tabs: alle Reiter", c5.Widgets.Count == 3 && c5.Widgets[0].Tabs.Count == 0 && Views.ShownTabs(c5.Widgets[0].Tabs).Count == 6
                  && c5.Widgets[0].Section == "absences" && c5.Widgets[1].Kind == "messages" && c5.Widgets[2].Tabs.Count == 0, c5.Widgets.Count.ToString());

            // Zwischenspeicher je Zugang
            var data = UntisClient.FetchAccount(Mock, "gym-musterstadt", "eltern", "geheim", "", DateTime.Today);
            Cache.Save(b, data);
            var back = Cache.Load(b);
            Check("Cache: Kinder und Bereiche", back.Children.Count == 2 && back.Children[1].Child.ClassName == "5a" && back.Children[0].Homework.Count == data.Children[0].Homework.Count
                  && back.Children[0].Classreg.Count == data.Children[0].Classreg.Count && back.Messages.Count == data.Messages.Count
                  && Math.Abs((back.FetchedAt - data.FetchedAt).TotalSeconds) < 1, back.Children.Count.ToString());
            bool excused = false, open = false;
            foreach (var x in back.Children[0].Classreg) { if (x.Excused == true) excused = true; if (x.Excused == false) open = true; }
            bool nullEntry = false;
            foreach (var x in back.Children[0].Classreg) if (x.Kind == "entry" && x.Excused == null) nullEntry = true;
            Check("Cache: Entschuldigt ja/nein/unbekannt", excused && open && nullEntry, "");
            var l0 = back.Children[1].Lessons[0];
            Check("Cache: Stunde vollständig", l0.ClassName == "5a" && l0.PeriodFrom.Length > 0 && l0.Subject.Length > 0, l0.Subject + " " + l0.PeriodFrom);
            var other = b.Clone(); other.User = "jemand";
            Check("Cache: anderer Zugang passt nicht", !Cache.Load(other).HasData, "");
            data.Error = "Benutzername oder Passwort falsch."; data.ErrorCode = -8504;
            Cache.Save(b, data);
            Check("Cache: Fehlercode bleibt (keine Wiederholung nach Neustart)", Cache.Load(b).ErrorCode == -8504, "");
        }
        finally
        {
            Config.DirOverride = null;
            try { Directory.Delete(dir, true); } catch { }
        }
    }

    // ------------------------------------------------------------ Sicherheit (docs/entwicklung/sicherheit.md)
    static void Rejected(string name, Action body, string expected)
    {
        try { body(); Check(name, false, "nicht abgelehnt"); }
        catch (UntisException e) { Check(name, e.Code == 0 && e.Message.Contains(expected), e.Message); }
    }

    static void Security()
    {
        foreach (bool local in new bool[] { false, true })   // auch mit Mock-Schalter nur der eigene Rechner
        {
            UntisClient.AllowLocalHttp = local;
            foreach (string server in new string[] { "http://" + Server, "HTTP://" + Server, "ftp://" + Server,
                                                     "http://127.0.0.1@" + Server, "http://10.0.2.2:8765" })
                Rejected("http abgelehnt (SI-5) " + server, delegate { new UntisClient(server, "gym-musterstadt"); }, "https://");
        }
        UntisClient.AllowLocalHttp = false;
        Rejected("Mock-Adresse ohne Testschalter", delegate { new UntisClient(Mock, "gym-musterstadt"); }, "https://");
        Check("https bleibt", new UntisClient(Server, "gym-musterstadt").BaseUrl == "https://" + Server, "");
        var old = SecurityProtocolType.Ssl3 | SecurityProtocolType.Tls | (SecurityProtocolType)768;
        Check("mindestens TLS 1.2", (ServicePointManager.SecurityProtocol & old) == 0
              && (ServicePointManager.SecurityProtocol & SecurityProtocolType.Tls12) != 0, ServicePointManager.SecurityProtocol.ToString());
        UntisClient.AllowLocalHttp = true;
        Rejected("keine Anmeldung ohne Passwort (SI-2)", delegate { new UntisClient(Mock, "gym-musterstadt").Login("max", ""); }, "Kein Passwort");

        string dir = Path.Combine(Path.GetTempPath(), "spw-test-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(dir);
        Config.DirOverride = dir;
        try
        {
            string cfg = Path.Combine(dir, "config.txt"), backup = Path.Combine(dir, "config-v1.txt");
            string b64 = "b64:" + Convert.ToBase64String(Encoding.UTF8.GetBytes("geheim"));
            string v2 = "version=2\r\naccount.a1.server=" + Server + "\r\naccount.a1.school=gym-musterstadt\r\naccount.a1.user=max\r\naccount.a1.password=" + b64 + "\r\n";
            File.WriteAllText(cfg, v2);
            File.WriteAllText(backup, "server=x\r\npassword=" + b64 + "\r\nclass=\r\n");
            var c = Config.Load();
            Check("Altdaten: Base64 wird DPAPI (SI-11)", c.Accounts[0].Password == "geheim" && File.ReadAllText(cfg).Contains(".password=dpapi:")
                  && !File.ReadAllText(cfg).Contains("b64:"), "");
            Check("Altdaten: Sicherung ohne Passwort", File.ReadAllText(backup).Contains("server=x") && !File.ReadAllText(backup).Contains("password"), "");

            Config.DpapiUnavailable = true;
            Check("ohne DPAPI: Meldung", Config.StorageProblem("geheim").Contains("nichts gespeichert"), Config.StorageProblem("geheim"));
            string before = File.ReadAllText(cfg);
            c.Accounts[0].Password = "neu";
            try { c.Save(); Check("ohne DPAPI: nichts gespeichert (SI-2)", false, "gespeichert"); }
            catch (System.Security.Cryptography.CryptographicException) { Check("ohne DPAPI: nichts gespeichert (SI-2)", File.ReadAllText(cfg) == before, ""); }
            File.WriteAllText(cfg, v2);
            var d = Config.Load();
            Check("ohne DPAPI: Altdaten verworfen", d.Accounts[0].Password == "" && !File.ReadAllText(cfg).Contains("b64:"), "");
        }
        finally
        {
            Config.DpapiUnavailable = false;
            Config.DirOverride = null;
            try { Directory.Delete(dir, true); } catch { }
        }
    }

    // ------------------------------------------------------------ Jahreszeiten & Feste (wie class Festivals)
    static ThemeState At(string s, ThemeSettings settings, List<KeyValuePair<string, string>> bdays)
    {
        return Feste.ThemeFor(DateTime.ParseExact(s, "yyyy-MM-dd HH:mm", null), settings, bdays);
    }

    static void Festivals()
    {
        var xmas = new ThemeSettings("saisonal", "weihnachten");
        var hanu = new ThemeSettings("saisonal", "chanukka");
        var ram = new ThemeSettings("saisonal", "ramadan");
        string[] want = { "2023-12-08", "2024-12-26", "2025-12-15", "2026-12-05", "2027-12-25", "2028-12-13", "2029-12-02", "2030-12-21" };
        for (int y = 2023; y <= 2030; y++)
            Check("Chanukka " + y, Iso(Feste.HanukkahFirstDay(y)) == want[y - 2023], Iso(Feste.HanukkahFirstDay(y)));

        // Ramadan/Zuckerfest: tabellarisch ±1 Tag zur Beobachtung
        string[][] observed = { new[] { "2024", "2024-03-11", "2024-04-10" }, new[] { "2025", "2025-03-01", "2025-03-30" }, new[] { "2026", "2026-02-18", "2026-03-20" } };
        foreach (var o in observed)
        {
            int y = int.Parse(o[0]);
            DateTime start = Feste.RamadanRanges(y, 0)[0][0], eid = Feste.EidAlFitrDays(y, 0)[0];
            Check("Ramadan " + y + " ±1", Math.Abs((start - D(o[1])).TotalDays) <= 1 && Math.Abs((eid - D(o[2])).TotalDays) <= 1, Iso(start) + " / " + Iso(eid));
        }
        Check("Ramadan 2030 zweimal", Feste.RamadanRanges(2030, 0).Count == 2, Feste.RamadanRanges(2030, 0).Count.ToString());
        // exakt wie linux/feste.py (Referenzwerte)
        string[] ref1 = { "2023:2023-03-23..2023-04-21|2023-04-22", "2024:2024-03-11..2024-04-09|2024-04-10", "2025:2025-03-01..2025-03-30|2025-03-31",
                          "2026:2026-02-18..2026-03-19|2026-03-20", "2027:2027-02-08..2027-03-09|2027-03-10", "2028:2028-01-28..2028-02-26|2028-02-27",
                          "2029:2029-01-16..2029-02-14|2029-02-15", "2030:2030-01-06..2030-02-04,2030-12-26..2031-01-24|2030-02-05" };
        foreach (string r in ref1)
        {
            int y = int.Parse(r.Substring(0, 4));
            var ranges = new List<string>();
            foreach (var x in Feste.RamadanRanges(y, 0)) ranges.Add(Iso(x[0]) + ".." + Iso(x[1]));
            var eids = new List<string>();
            foreach (var x in Feste.EidAlFitrDays(y, 0)) eids.Add(Iso(x));
            string got = y + ":" + string.Join(",", ranges.ToArray()) + "|" + string.Join(",", eids.ToArray());
            Check("Ramadan/Zuckerfest wie feste.py " + y, got == r, got);
        }
        Check("Verschiebung +1", Iso(Feste.EidAlFitrDays(2027, 1)[0]) == "2027-03-11", Iso(Feste.EidAlFitrDays(2027, 1)[0]));

        Check("Advent 2026", Feste.AdventSunday(2026, 1) == new DateTime(2026, 11, 29) && Feste.AdventSunday(2026, 4) == new DateTime(2026, 12, 20), Iso(Feste.AdventSunday(2026, 1)));
        Check("Advent 2023 (24.12. ist Sonntag)", Feste.AdventSunday(2023, 4) == new DateTime(2023, 12, 24) && Feste.AdventSunday(2023, 1) == new DateTime(2023, 12, 3), Iso(Feste.AdventSunday(2023, 4)));

        // ein Fest: Geburtstag > gewähltes Fest > Jahreszeit
        Check("Standard", At("2026-12-24 10:00", new ThemeSettings(), null).Key == "standard", "");
        Check("kein Fest gewählt", At("2026-12-24 10:00", new ThemeSettings("saisonal"), null).Key == "winter", At("2026-12-24 10:00", new ThemeSettings("saisonal"), null).Key);
        var t = At("2026-12-06 10:00", hanu, null);
        Check("Chanukka 2. Licht", t.Key == "chanukka" && t.Candles == 2 && t.Ornament == "chanukka2", t.Key + " " + t.Candles);
        Check("Chanukka erst ab dem Abend", At("2026-12-04 15:00", hanu, null).Key == "winter", At("2026-12-04 15:00", hanu, null).Key);
        Check("Chanukka 1. Licht ab 16 Uhr", At("2026-12-04 17:00", hanu, null).Candles == 1, At("2026-12-04 17:00", hanu, null).Candles.ToString());
        Check("Chanukka höchstens 8 Lichter", At("2026-12-12 18:00", hanu, null).Candles == 8 && At("2026-12-13 10:00", hanu, null).Key != "chanukka", At("2026-12-12 18:00", hanu, null).Candles.ToString());
        Check("Chanukka ohne Weihnachten", At("2026-12-24 10:00", hanu, null).Key == "winter" && At("2027-12-25 10:00", hanu, null).Key == "chanukka", At("2027-12-25 10:00", hanu, null).Key);
        Check("Weihnachten ohne Chanukka", At("2026-12-06 10:00", xmas, null).Ornament == "advent2" && At("2027-12-29 10:00", xmas, null).Key == "weihnachten", At("2026-12-06 10:00", xmas, null).Ornament);
        Check("Zuckerfest", At("2027-03-10 10:00", ram, null).Key == "zuckerfest", At("2027-03-10 10:00", ram, null).Key);
        Check("Ramadan", At("2027-02-20 10:00", ram, null).Key == "ramadan" && At("2031-01-03 10:00", ram, null).Key == "ramadan", At("2027-02-20 10:00", ram, null).Key);
        // Ramadan und Zuckerfest: jeden Tag ein anderes Bild, der Reihe nach ab dem 1. Ramadan, nach 15 Tagen von vorn
        {
            string[] r1 = { "2027-02-08", "2027-02-09", "2027-02-22", "2027-02-23", "2027-02-24", "2027-03-09" };   // Tag 1, 2, 15, 16, 17, 30
            string[] w1 = { "ramadan", "ramadan_laterne", "ramadan_lokum", "ramadan", "ramadan_laterne", "ramadan_lokum" };
            bool ok = true; string got = "";
            for (int i = 0; i < r1.Length; i++) { string o = At(r1[i] + " 10:00", ram, null).Ornament; got += o + " "; if (o != w1[i]) ok = false; }
            Check("Ramadan: Tag 1, 2, 15, 16, 17, 30", ok, got);
            bool alle = true;
            for (int i = 0; i < 15; i++) if (At("2027-02-" + (8 + i).ToString("00") + " 10:00", ram, null).Ornament != Feste.RamadanMotive[i]) alle = false;
            Check("Ramadan: 15 Bilder in fester Reihenfolge", alle && Feste.RamadanMotive.Length == 15 && At("2027-02-17 10:00", ram, null).Ornament == "ramadan_tee", "");
            Check("Zuckerfest: drei Bilder", At("2027-03-10 10:00", ram, null).Ornament == "zuckerfest" && At("2027-03-11 10:00", ram, null).Ornament == "zuckerfest_suesses"
                  && At("2027-03-12 10:00", ram, null).Ornament == "zuckerfest_geschenk" && At("2027-03-12 10:00", ram, null).Key == "zuckerfest"
                  && At("2027-03-13 10:00", ram, null).Key == "fruehling", At("2027-03-11 10:00", ram, null).Ornament);
            Check("Ramadan: Tageswechsel um Mitternacht", At("2027-02-07 23:59", ram, null).Key == "winter" && At("2027-02-08 00:00", ram, null).Ornament == "ramadan", "");
            var plus1 = new ThemeSettings("saisonal", "ramadan") { IslamicOffset = 1 };
            var minus2 = new ThemeSettings("saisonal", "ramadan") { IslamicOffset = -2 };
            Check("Ramadan +1: Zählung ab dem verschobenen Beginn", At("2027-02-08 10:00", plus1, null).Key == "winter" && At("2027-02-09 10:00", plus1, null).Ornament == "ramadan"
                  && At("2027-02-10 10:00", plus1, null).Ornament == "ramadan_laterne" && At("2027-02-23 10:00", plus1, null).Ornament == "ramadan_lokum"
                  && At("2027-03-10 10:00", plus1, null).Ornament == "ramadan_lokum"
                  && At("2027-03-11 10:00", plus1, null).Ornament == "zuckerfest" && At("2027-03-12 10:00", plus1, null).Ornament == "zuckerfest_suesses"
                  && At("2027-03-13 10:00", plus1, null).Ornament == "zuckerfest_geschenk" && At("2027-03-14 10:00", plus1, null).Key == "fruehling", At("2027-02-09 10:00", plus1, null).Ornament);
            Check("Ramadan -2: Zählung ab dem verschobenen Beginn", At("2027-02-06 10:00", minus2, null).Ornament == "ramadan" && At("2027-02-07 10:00", minus2, null).Ornament == "ramadan_laterne"
                  && At("2027-02-08 10:00", minus2, null).Ornament == "ramadan_datteln" && At("2027-02-20 10:00", minus2, null).Ornament == "ramadan_lokum"
                  && At("2027-03-07 10:00", minus2, null).Ornament == "ramadan_lokum" && At("2027-03-08 10:00", minus2, null).Ornament == "zuckerfest"
                  && At("2027-03-09 10:00", minus2, null).Ornament == "zuckerfest_suesses" && At("2027-03-10 10:00", minus2, null).Ornament == "zuckerfest_geschenk"
                  && At("2027-03-11 10:00", minus2, null).Key == "fruehling", At("2027-02-08 10:00", minus2, null).Ornament);
            Check("Ramadan über den Jahreswechsel 2030/31", At("2030-12-26 10:00", ram, null).Ornament == "ramadan" && At("2030-12-27 10:00", ram, null).Ornament == "ramadan_laterne"
                  && At("2030-12-30 10:00", ram, null).Ornament == "ramadan_girlande"
                  && At("2030-12-31 10:00", ram, null).Ornament == "neujahr" && At("2031-01-01 10:00", ram, null).Ornament == "neujahr"
                  && At("2031-01-02 10:00", ram, null).Ornament == "ramadan_pide" && At("2031-01-03 10:00", ram, null).Ornament == "ramadan_vollmond"
                  && At("2031-01-24 10:00", ram, null).Ornament == "ramadan_lokum" && At("2031-01-25 10:00", ram, null).Ornament == "zuckerfest"
                  && At("2031-01-27 10:00", ram, null).Ornament == "zuckerfest_geschenk" && At("2031-01-28 10:00", ram, null).Key == "winter", At("2031-01-02 10:00", ram, null).Ornament);
            var gebTag = At("2027-02-20 10:00", ram, new List<KeyValuePair<string, string>> { new KeyValuePair<string, string>("Mia Muster", "20.02.") });
            Check("Ramadan: Geburtstag geht vor", gebTag.Key == "geburtstag" && gebTag.Ornament == "geburtstag", gebTag.Key + " " + gebTag.Ornament);
        }
        Check("Ramadan ohne Weihnachten", At("2030-12-24 10:00", ram, null).Key == "winter", At("2030-12-24 10:00", ram, null).Key);
        Check("ohne Ramadan: Winter", At("2027-02-20 10:00", xmas, null).Key == "winter", "");
        Check("Herbst und Sommer", At("2027-10-01 10:00", xmas, null).Key == "herbst" && At("2027-07-01 10:00", xmas, null).Key == "sommer", "");
        Check("Frühling", At("2027-04-15 10:00", xmas, null).Key == "fruehling" && At("2027-04-15 10:00", xmas, null).Ornament == "fruehling", "");
        Check("Adventsonntage: Kranz, dazwischen Tagesbild", At("2026-12-06 10:00", xmas, null).Ornament == "advent2" && At("2026-12-13 10:00", xmas, null).Ornament == "advent3"
              && At("2026-12-20 10:00", xmas, null).Ornament == "advent4" && At("2026-12-08 10:00", xmas, null).Ornament == "bratapfel"
              && At("2026-12-05 10:00", xmas, null).Ornament == "strohstern" && At("2026-12-07 10:00", xmas, null).Ornament == "schlitten"
              && At("2026-12-15 10:00", xmas, null).Ornament == "vanillekipferl" && At("2026-12-22 10:00", xmas, null).Ornament == "schneemann", At("2026-12-08 10:00", xmas, null).Ornament);
        Check("Nikolaus: Stiefel, am Adventsonntag Kranz", At("2027-12-06 10:00", xmas, null).Ornament == "stiefel" && At("2026-12-06 10:00", xmas, null).Ornament == "advent2"
              && At("2028-12-23 10:00", xmas, null).Ornament == "bratapfel" && At("2028-12-24 10:00", xmas, null).Ornament == "krippe", At("2027-12-06 10:00", xmas, null).Ornament);
        Check("1. Advent im November", At("2026-11-29 10:00", xmas, null).Ornament == "advent1" && At("2026-11-30 10:00", xmas, null).Ornament == "schneemann"
              && At("2026-11-28 10:00", xmas, null).Key == "herbst", At("2026-11-29 10:00", xmas, null).Ornament);
        Check("Adventkranz, dann Krippe, Baum, Engel", At("2026-11-29 10:00", xmas, null).Ornament == "advent1" && At("2026-12-06 10:00", xmas, null).Ornament == "advent2"
              && At("2026-12-23 10:00", xmas, null).Ornament == "geschenk" && At("2026-12-06 10:00", xmas, null).Key == "weihnachten"
              && At("2026-12-24 10:00", xmas, null).Ornament == "krippe" && At("2026-12-25 10:00", xmas, null).Ornament == "weihnachten"
              && At("2026-12-26 10:00", xmas, null).Ornament == "engel" && At("2026-12-28 10:00", xmas, null).Ornament == "weihnachten"
              && At("2028-12-24 10:00", xmas, null).Ornament == "krippe", At("2026-12-06 10:00", xmas, null).Ornament);
        bool neujahr = At("2027-01-01 10:00", new ThemeSettings(), null).Key == "neujahr";   // auch zum Standard
        foreach (var s in new[] { xmas, hanu, ram, new ThemeSettings("saisonal") })   // Silvester und Neujahr immer, vor dem Fest (2031: Ramadan am 1.1.)
        {
            var n = At("2031-01-01 10:00", s, null);
            neujahr = neujahr && n.Key == "neujahr" && n.Ornament == "neujahr" && At("2026-12-31 00:00", s, null).Key == "neujahr" && At("2027-01-01 23:59", s, null).Key == "neujahr" && At("2027-01-02 00:00", s, null).Key != "neujahr";   // am 2. Jänner gilt wieder das gewählte Fest
        }
        Check("Silvester und Neujahr unabhängig vom Fest", neujahr && At("2027-01-03 10:00", hanu, null).Key == "winter" && At("2027-12-30 10:00", hanu, null).Key == "chanukka", At("2031-01-01 10:00", ram, null).Key);
        Check("Weihnachten am 2.1. (kein Feuerwerk), mit und ohne Fest", At("2027-01-02 10:00", xmas, null).Key == "weihnachten" && At("2027-01-02 10:00", xmas, null).Ornament == "weihnachten"
              && At("2027-01-02 10:00", new ThemeSettings(), null).Key != "neujahr" && At("2036-01-01 10:00", hanu, null).Key == "neujahr" && At("2036-01-02 10:00", hanu, null).Key == "chanukka", At("2027-01-02 10:00", xmas, null).Key);
        Check("Weihnachten bis 30.12. und 2.–6.1.", At("2026-12-30 10:00", xmas, null).Ornament == "weihnachten" && At("2027-01-03 10:00", xmas, null).Ornament == "weihnachten"
              && At("2027-01-06 10:00", xmas, null).Key == "weihnachten" && At("2027-01-06 10:00", xmas, null).Ornament == "stern" && At("2027-01-07 10:00", xmas, null).Key == "winter", "");
        Check("alte Festliste", Feste.FestivalFromList(new[] { "chanukka", "weihnachten" }) == "chanukka" && Feste.FestivalFromList(new[] { "zuckerfest" }) == "ramadan"
              && Feste.FestivalFromList(new string[0]) == "" && Feste.FestivalFromList(new[] { "ostern" }) == "", "");
        var bd = new List<KeyValuePair<string, string>> { new KeyValuePair<string, string>("Mia Muster", "06.12.") };
        var b = At("2026-12-06 10:00", hanu, bd);
        Check("Geburtstag vor allem anderen", b.Key == "geburtstag" && b.Ornament == "geburtstag", b.Key + " " + b.Ornament);
        var two = new List<KeyValuePair<string, string>> { new KeyValuePair<string, string>("Max Muster", "6.12."), new KeyValuePair<string, string>("Mia Muster", "06.12.") };
        Check("zwei Geburtstagskinder", At("2026-12-06 10:00", hanu, two).Key == "geburtstag", At("2026-12-06 10:00", hanu, two).Key);
        Check("Geburtstag vor Neujahr", At("2027-01-01 10:00", xmas, new List<KeyValuePair<string, string>> { new KeyValuePair<string, string>("Mia Muster", MockBirth(1235, ".")) }).Key == "geburtstag", "");
        Check("Geburtstag auch im Standard", At("2026-12-06 10:00", new ThemeSettings(), bd).Key == "geburtstag", "");
        Check("Fest zu jedem Design, sonst das Design", At("2026-12-24 10:00", new ThemeSettings("goth", "weihnachten"), null).Key == "weihnachten"
              && At("2026-11-09 10:00", new ThemeSettings("goth", "weihnachten"), null).Key == "goth", "");

        int d, m, yy;
        Check("parse_birthday 6.12", Feste.ParseBirthday("6.12", out d, out m, out yy) && d == 6 && m == 12 && yy == 0, d + "." + m + "." + yy);
        Check("parse_birthday mit Strichen (Max, aus dem Mock)", Feste.ParseBirthday(MockBirth(1234, "-"), out d, out m, out yy) && d == 14 && m == 3 && yy == 2012, d + "." + m + "." + yy);
        Check("parse_birthday 31.02. ungültig", !Feste.ParseBirthday("31.02.", out d, out m, out yy) && !Feste.IsBirthdayValid("abc") && Feste.IsBirthdayValid("29.02."), "");
        string leap = MockLeapBirth();
        var hits = Feste.BirthdayToday(new List<KeyValuePair<string, string>> { new KeyValuePair<string, string>("Mia Muster", leap) }, new DateTime(2027, 2, 28));
        Check("29.02. am 28.02. (kein Schaltjahr)", hits.Count == 1 && hits[0] == "Mia Muster", hits.Count.ToString());
        Check("29.02. im Schaltjahr nicht am 28.02.", Feste.BirthdayToday(new List<KeyValuePair<string, string>> { new KeyValuePair<string, string>("Mia Muster", leap) }, new DateTime(2028, 2, 28)).Count == 0, "");

        // Schmuckbilder sind in die EXE eingebettet
        var names = new List<string>(typeof(Feste).Assembly.GetManifestResourceNames());
        var missing = new List<string>();
        foreach (string o in Feste.Ornaments) if (!names.Contains("decor." + o + ".png")) missing.Add(o);
        Check("alle Schmuckbilder eingebettet", missing.Count == 0, missing.Count == 0 ? Feste.Ornaments.Length + " Bilder" : "fehlt: " + string.Join(", ", missing.ToArray()));
    }
    // ------------------------------------------------------------ Info
    /// Datei im Repository: von STUNDENPLAN_REPO aus, sonst vom Arbeitsordner nach oben suchen.
    /// Fiktiver Geburtstag aus tools/mock_untis.py (GEBURTSTAGE[id]) als TT<sep>MM<sep>JJJJ; "" und ein FAIL, wenn der Mock fehlt.
    static string MockBirth(int id, string sep)
    {
        string file = FindInRepo("tools/mock_untis.py");
        var m = file == null ? null : System.Text.RegularExpressions.Regex.Match(File.ReadAllText(file, Encoding.UTF8), "GEBURTSTAGE\\s*=\\s*\\{[^}]*\\b" + id + ": \"(\\d{4})-(\\d{2})-(\\d{2})\"");
        if (m == null || !m.Success) { Check("Geburtstag " + id + " aus dem Mock gelesen (STUNDENPLAN_REPO setzen)", false, ""); return ""; }
        return m.Groups[3].Value + sep + m.Groups[2].Value + sep + m.Groups[1].Value;
    }

    /// Fiktive Textkonstante aus tools/mock_untis.py (FIKTIVER_SERVER, SCHULE_MIT_BINDESTRICH, ...); "" und ein FAIL, wenn sie fehlt.
    static string MockConst(string name)
    {
        string file = FindInRepo("tools/mock_untis.py");
        var m = file == null ? null : System.Text.RegularExpressions.Regex.Match(File.ReadAllText(file, Encoding.UTF8), "(?m)^" + name + " = \"([^\"]*)\"");
        if (m == null || !m.Success) { Check(name + " aus dem Mock gelesen (STUNDENPLAN_REPO setzen)", false, ""); return ""; }
        return m.Groups[1].Value;
    }

    static string Server { get { return MockConst("FIKTIVER_SERVER"); } }

    /// GEBURTSTAG_SCHALTTAG aus tools/mock_untis.py als TT.MM.JJJJ.
    static string MockLeapBirth()
    {
        string file = FindInRepo("tools/mock_untis.py");
        var m = file == null ? null : System.Text.RegularExpressions.Regex.Match(File.ReadAllText(file, Encoding.UTF8), "GEBURTSTAG_SCHALTTAG\\s*=\\s*\"(\\d{4})-(\\d{2})-(\\d{2})\"");
        if (m == null || !m.Success) { Check("GEBURTSTAG_SCHALTTAG aus dem Mock gelesen (STUNDENPLAN_REPO setzen)", false, ""); return ""; }
        return m.Groups[3].Value + "." + m.Groups[2].Value + "." + m.Groups[1].Value;
    }

    static string FindInRepo(string name)
    {
        var starts = new List<string>();
        string env = Environment.GetEnvironmentVariable("STUNDENPLAN_REPO");
        if (!string.IsNullOrEmpty(env)) starts.Add(env);
        starts.Add(Directory.GetCurrentDirectory());
        foreach (string start in starts)
            for (string d = start; !string.IsNullOrEmpty(d); d = Path.GetDirectoryName(d))
                if (File.Exists(Path.Combine(d, name))) return Path.Combine(d, name);
        return null;
    }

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
            + "✓ 1 Mitteilung/Nachricht\n\n⚠ Dies ist ein Fehler";
        Check("Verbindungstest: ganzer Text wie unter Linux", Views.Describe(acc) == erwartet, Views.Describe(acc));
        var keineKinder = new AccountData(); keineKinder.MessagesError = "Keine Berechtigung.";
        Check("Verbindungstest: ohne Kinder und ohne Fehler nicht rot", !Views.IsError(keineKinder), "");
        Check("Verbindungstest: Fehler des Zugangs ist rot", Views.IsError(acc), "");
        Check("Verbindungstest: nur Mitteilungen gesperrt", Views.Describe(keineKinder) == "Verbindung OK.\n\nMitteilungen nicht verfügbar – Keine Berechtigung.", Views.Describe(keineKinder));
        // gesperrte Bereiche in der Reihenfolge der Reiter, unabhängig von der Reihenfolge des Eintragens; Unbekanntes danach
        var zwei = new ChildData(); zwei.Child = new Child(); zwei.Child.Name = "Max Muster"; zwei.Child.ClassName = "8b";
        zwei.Errors["absences"] = "A."; zwei.Errors["zeug"] = "Z."; zwei.Errors["homework"] = "H.";
        var acc2 = new AccountData(); acc2.Children.Add(zwei);
        Check("Verbindungstest: Bereiche wie die Reiter", Views.Describe(acc2).Contains("\n   nicht verfügbar – Hausübungen: H.; Abwesenheiten: A.; zeug: Z.\n"), Views.Describe(acc2));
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
        Check("Beschreibung wie unter Linux", AboutInfo.Description.EndsWith("Inoffizielles Projekt, nicht mit der Untis GmbH verbunden.")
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
        Check("Copyright", AboutInfo.Copyright == "© 2026 tgd1975", AboutInfo.Copyright);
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

    /// Die Lehrernamen aus tools/mock_untis.py (TE), als Testwerte statt erfundener Namen (SI-7).
    static List<object> MockTeachers()
    {
        var names = new List<object>();
        string file = FindInRepo("tools/mock_untis.py");
        if (file == null) return names;
        var m = System.Text.RegularExpressions.Regex.Match(File.ReadAllText(file, Encoding.UTF8), @"^TE\s*=\s*\{([^}]*)\}", System.Text.RegularExpressions.RegexOptions.Multiline);
        if (m.Success)
            foreach (System.Text.RegularExpressions.Match x in System.Text.RegularExpressions.Regex.Matches(m.Groups[1].Value, "\"[A-Z]+\"\\s*:\\s*\"([^\"]+)\""))
                names.Add(x.Groups[1].Value);
        return names;
    }

    static void DiagnoseRules()
    {
        var kv = new Dictionary<string, object>();
        kv["displayName"] = "Mia Muster"; kv["status"] = "CONFIRMED"; kv["day"] = "2026-12-07"; kv["start"] = "2026-12-07T08:00:00+01:00";
        kv["time"] = "08:15"; kv["empty"] = ""; kv["yes"] = "true"; kv["no"] = "false"; kv["n"] = 7; kv["flag"] = true; kv["none"] = null; kv["ratio"] = 1.5m;
        var r = (IDictionary<string, object>)Diagnose.Anonymize(kv);
        Check("Text → Platzhalter mit Länge", (string)r["displayName"] == "<Text, 10 Zeichen>", (string)r["displayName"]);
        Check("behaltener Schlüssel (status)", (string)r["status"] == "CONFIRMED", (string)r["status"]);
        Check("Datum, Zeitstempel, Uhrzeit bleiben", (string)r["day"] == "2026-12-07" && (string)r["start"] == "2026-12-07T08:00:00+01:00" && (string)r["time"] == "08:15", "");
        Check("leer, true, false bleiben", (string)r["empty"] == "" && (string)r["yes"] == "true" && (string)r["no"] == "false", "");
        Check("Zahlen, Wahrheitswerte, null bleiben", (int)r["n"] == 7 && (bool)r["flag"] && r["none"] == null && (decimal)r["ratio"] == 1.5m, "");
        Check("Zeichen wie in Python gezählt (Umlaut, Emoji)", (string)Diagnose.Anonymize("Größe") == "<Text, 5 Zeichen>" && (string)Diagnose.Anonymize("a\U0001F600b") == "<Text, 3 Zeichen>", (string)Diagnose.Anonymize("a\U0001F600b"));
        Check("Datum nur ganz, nicht als Teil", (string)Diagnose.Anonymize("am 2026-12-07 war es") == "<Text, 20 Zeichen>" && (string)Diagnose.Anonymize("2026-12-07x") == "<Text, 11 Zeichen>", (string)Diagnose.Anonymize("2026-12-07x"));

        var five = MockTeachers();   // die fünf Lehrernamen des Mock-Servers (tools/mock_untis.py)
        var cut = (System.Collections.IList)Diagnose.Anonymize(five);
        Check("Liste auf 3 Einträge plus Hinweis", five.Count == 5 && cut.Count == 4 && (string)cut[0] == "<Text, " + ((string)five[0]).Length + " Zeichen>" && (string)cut[3] == "… 5 Einträge insgesamt", cut.Count + " " + cut[cut.Count - 1]);
        var three = (System.Collections.IList)Diagnose.Anonymize(new List<object> { 1, 2, 3 });
        Check("drei Einträge bleiben, ohne Hinweis", three.Count == 3, three.Count.ToString());
        var roles = new Dictionary<string, object>();
        roles["roles"] = new List<object> { "STUDENT", "PARENT" }; roles["names"] = new List<object> { "Max" };
        var ar = (IDictionary<string, object>)Diagnose.Anonymize(roles);
        Check("Liste unter behaltenem Schlüssel bleibt, sonst Platzhalter", ((System.Collections.IList)ar["roles"])[1].Equals("PARENT") && ((System.Collections.IList)ar["names"])[0].Equals("<Text, 3 Zeichen>"), "");
        object deep = "geheim";
        for (int i = 0; i < 14; i++) { var d = new Dictionary<string, object>(); d["k"] = deep; deep = d; }
        string flat = Json2(Diagnose.Anonymize(deep));
        Check("Tiefe 12, danach „…“", flat.Contains("\"…\"") && !flat.Contains("geheim") && !flat.Contains("<Text"), flat.Length + " Zeichen");
        object d12 = "x";
        for (int i = 0; i < 12; i++) { var d = new Dictionary<string, object>(); d["k"] = d12; d12 = d; }
        Check("Tiefe 12 noch erlaubt", Json2(Diagnose.Anonymize(d12)).Contains("<Text, 1 Zeichen>"), "");
        Check("Schlüssel wie unter Linux", Diagnose.KeepStringKeys.Length == 20 && Array.IndexOf(Diagnose.KeepStringKeys, "messageKey") >= 0 && Array.IndexOf(Diagnose.KeepStringKeys, "layout") >= 0
              && Array.IndexOf(Diagnose.KeepStringKeys, "displayName") < 0 && Array.IndexOf(Diagnose.KeepStringKeys, "sessionId") < 0, Diagnose.KeepStringKeys.Length.ToString());

        // Format wie Python json.dumps(indent=1, ensure_ascii=False)
        var o = new Dictionary<string, object>();
        o["a"] = new List<object> { 1, "x\"y\\z\n", null, true };
        o["b"] = new Dictionary<string, object>(); o["c"] = new List<object>(); o["ü"] = "Größe";
        string expected = "{\n \"a\": [\n  1,\n  \"x\\\"y\\\\z\\n\",\n  null,\n  true\n ],\n \"b\": {},\n \"c\": [],\n \"ü\": \"Größe\"\n}";
        Check("JSON-Format wie Python (Einzug 1, ohne ASCII-Zwang)", Json2(o) == expected, Json2(o).Replace("\n", "|"));
        Check("Hinweis nach dem Speichern wie unter Linux", Diagnose.SavedNote("x.json").Contains("Namen und Texte sind durch Platzhalter ersetzt, Kennungen durch fortlaufende Nummern. Bitte vor dem Weitergeben kurz durchsehen.")
              && Diagnose.SavedNote(Path.Combine(Path.Combine("Users", "max"), "x.json")).StartsWith("Gespeichert: x.json. Enthalten sind") && !Diagnose.SavedNote(Path.Combine(Path.Combine("Users", "max"), "x.json")).Contains("max"), "");
        Check("Dateiname", Diagnose.DefaultFileName == "stundenplan-diagnose.json", "");
    }

    static Account Acc(string user, string pass)
    {
        var a = new Account(); a.Id = "t1"; a.Server = Mock; a.School = "gym-musterstadt"; a.User = user; a.Password = pass;
        return a;
    }

    /// Alle Texte eines Baums, die nicht unter einem behaltenen Schlüssel stehen, kein Datum sind und nicht leer.
    static void CollectTexts(object v, string key, List<string> into)
    {
        var d = v as IDictionary<string, object>;
        if (d != null) { foreach (var kv in d) CollectTexts(kv.Value, kv.Key, into); return; }
        var l = v as System.Collections.IList;
        if (l != null) { foreach (object x in l) CollectTexts(x, key, into); return; }
        string s = v as string;
        if (s != null && s.Length >= 4 && Array.IndexOf(Diagnose.KeepStringKeys, key) < 0 && s != "true" && s != "false"
            && !System.Text.RegularExpressions.Regex.IsMatch(s, @"^[\d\-T :.Z+]+$")) into.Add(s);
    }

    static void DiagnoseMock()
    {
        Get(Mock + "/_config?examsRest=200");
        var accounts = new List<Account> { Acc("max", "geheim"), Acc("eltern", "geheim") };
        accounts[1].Id = "t2";
        var bad = Acc("max", "falsch"); bad.Id = "t3";
        accounts.Add(bad);
        var incomplete = new Account(); incomplete.Id = "t4";
        accounts.Add(incomplete);
        string json = Diagnose.Report(accounts, new DateTime(2026, 12, 7, 21, 45, 0), DateTime.Today);

        var root = Json.Obj(Json.Parse(json));
        Check("Version 2, created", Json.Int(root, "version") == 2 && Json.Str(root, "created") == "2026-12-07T21:45", Json.Str(root, "created"));
        var accs = Json.Arr(Json.Get(root, "accounts"));
        Check("drei Zugänge (der unvollständige fehlt)", accs != null && accs.Count == 3, accs == null ? "null" : accs.Count.ToString());
        if (accs == null || accs.Count < 3) return;
        var a1 = Json.Obj(accs[0]); var a2 = Json.Obj(accs[1]); var a3 = Json.Obj(accs[2]);
        Check("Zugang 1: ein Kind, Format", Json.Int(a1, "account") == 1 && Json.Get(a1, "error") == null && Json.Int(a1, "children") == 1
              && Json.Arr(Json.Get(a1, "sectionErrors")).Count == 1 && Json.Get(a1, "messagesError") is string && Json.Str(a1, "messagesError") == "", json.Substring(0, Math.Min(200, json.Length)).Replace("\n", "|"));
        Check("Zugang 2 (Eltern): zwei Kinder", Json.Int(a2, "account") == 2 && Json.Int(a2, "children") == 2 && Json.Arr(Json.Get(a2, "sectionErrors")).Count == 2, Json.Int(a2, "children").ToString());
        Check("Zugang 3: Anmeldefehler im Eintrag, ohne Kinder", Json.Str(a3, "error") == "-8504: Benutzername oder Passwort falsch." && !a3.ContainsKey("children"), Json.Str(a3, "error"));
        var calls = Json.Arr(Json.Get(a1, "calls"));
        bool shape = calls != null && calls.Count > 5;
        var whats = new List<string>();
        if (shape) foreach (object c in calls)
        {
            var cd = Json.Obj(c);
            if (cd == null || !cd.ContainsKey("what") || !cd.ContainsKey("status") || !cd.ContainsKey("body") || cd.Count != 3) shape = false;
            else whats.Add(Json.Str(cd, "what"));
        }
        Check("calls: what, status, body", shape, calls == null ? "null" : calls.Count + " Aufrufe");
        Check("Aufrufe der Sitzung aufgezeichnet", whats.Contains("rpc:authenticate") && whats.Contains("api/rest/view/v1/app/data") && whats.Contains("rpc:logout")
              && whats.Exists(delegate (string w) { return w.EndsWith("/exams"); }), string.Join(",", whats.ToArray()));
        Check("Reihenfolge der Schlüssel wie unter Linux", json.IndexOf("\"account\"") < json.IndexOf("\"error\"") && json.IndexOf("\"error\"") < json.IndexOf("\"children\"")
              && json.IndexOf("\"children\"") < json.IndexOf("\"sectionErrors\"") && json.IndexOf("\"sectionErrors\"") < json.IndexOf("\"messagesError\"")
              && json.IndexOf("\"messagesError\"") < json.IndexOf("\"calls\""), "");

        // SI-7: kein Name, kein Text, kein Passwort, kein Token, kein Sitzungsschlüssel
        var log = (object[])Json.Parse(Get(Mock + "/_log"));
        var secrets = new List<string>();
        foreach (object o in log)
        {
            var d = (IDictionary<string, object>)o;
            string auth = Json.Str(d, "auth"), cookie = Json.Str(d, "cookie");
            if (auth.StartsWith("Bearer ") && auth.Length > 20) secrets.Add(auth.Substring(7));
            int at = cookie.IndexOf("JSESSIONID=");
            if (at >= 0) { string sid = cookie.Substring(at + 11).Split(';')[0]; if (sid.Length > 8) secrets.Add(sid); }
        }
        Check("Token und Sitzungsschlüssel im Mitschnitt des Mock gefunden", secrets.Count > 4, secrets.Count.ToString());
        bool leak = false; string leaked = "";
        foreach (string sec in secrets) if (json.Contains(sec)) { leak = true; leaked = sec.Substring(0, 6) + "…"; }
        Check("kein Token und kein Sitzungsschlüssel in der Datei", !leak, leaked);
        string[] mockTexts = { "geheim", "\"falsch\"", "Max Muster", "Mia Muster", "Eltern Muster", "MusMax", "MusMia", "Gymnasium Musterstadt", "gym-musterstadt", "Musterstr", "Musterstadt",
                               "Schulfrei am Freitag", "Elternabend", "Schmidt", "Mathematik", "Deutsch", "Schularbeit", "Fortbildung", "Hausübung", "4711" };
        var found = new List<string>();
        foreach (string t in mockTexts) if (json.Contains(t)) found.Add(t);
        Check("keine Namen und Texte aus dem Mock-Server", found.Count == 0, string.Join(", ", found.ToArray()));
        Check("kein Benutzername als Wert", !json.Contains("\"max\"") && !json.Contains("\"eltern\""), "");

        // jeder Text der echten Antworten, der nicht zu den behaltenen Werten zählt, fehlt in der Datei
        var texts = new List<string>();
        foreach (var acct in new[] { Acc("max", "geheim"), Acc("eltern", "geheim") })
        {
            var trace = new List<TraceEntry>();
            UntisClient.FetchAccount(acct.Server, acct.School, acct.User, acct.Password, "", DateTime.Today, trace);
            foreach (var t in trace) CollectTexts(t.Body, "", texts);
        }
        var missed = new List<string>();
        foreach (string t in texts) if (json.Contains(t)) missed.Add(t);
        Check("alle Texte der Antworten ersetzt (" + texts.Count + " geprüft)", texts.Count > 40 && missed.Count == 0, string.Join(" | ", missed.ToArray()));

        // Fehlertexte ohne Server
        var down = Acc("max", "geheim"); down.Server = "http://127.0.0.1:1";
        var entry = Diagnose.AccountEntry(1, down, DateTime.Today, new Dictionary<string, int>());
        string err = (string)entry["error"];
        Check("Verbindungsfehler: fester Text mit Typname, ohne Servername", System.Text.RegularExpressions.Regex.IsMatch(err, @"^0: Keine Verbindung \([A-Za-z0-9_]+\)$"), err);
        Check("kein Passwort im Fehlerbericht", !Json2(entry).Contains("geheim"), "");
        string path = Path.Combine(Path.GetTempPath(), "stundenplan-diagnose-test-" + Guid.NewGuid().ToString("N") + ".json");
        try
        {
            Diagnose.Write(path, json);
            byte[] bytes = File.ReadAllBytes(path);
            Check("Datei ohne BOM, wieder lesbar", bytes.Length > 3 && bytes[0] == (byte)'{' && Json.Obj(Json.Parse(File.ReadAllText(path, Encoding.UTF8))) != null, bytes.Length + " Bytes");
        }
        finally { try { File.Delete(path); } catch { } }
    }
    // ------------------------------------------------------------ Diagnose: gemeinsame Fälle und feste Fehlertexte (SI-7)
    const string DiagnoseFile = "android/app/src/test/resources/diagnose/anonymisieren.json";

    static bool IsNum(object o) { return Diagnose.NumberKey(o) != null; }

    /// Mathematisch gleich, ohne Rundung (Vergleichsschlüssel der Diagnose: 1.5 = 1.50, 0.0 = 0, 1234 = 1.234e3).
    static bool NumEq(object a, object b) { return Diagnose.NumberKey(a) == Diagnose.NumberKey(b); }

    /// Gleich als JSON: Zahlen numerisch (1.5 = 1.5, 0.0 = 0), Objekte ohne Rücksicht auf die Reihenfolge.
    static bool JsonEq(object a, object b, string path, out string diff)
    {
        diff = "";
        if (a == null || b == null) { if (a == b) return true; diff = path + ": " + (a ?? "null") + " / " + (b ?? "null"); return false; }
        if (a is bool || b is bool) { if (a is bool && b is bool && (bool)a == (bool)b) return true; diff = path + ": bool"; return false; }
        if (IsNum(a) && IsNum(b)) { if (NumEq(a, b)) return true; diff = path + ": " + a + " / " + b; return false; }
        string sa = a as string, sb = b as string;
        if (sa != null || sb != null) { if (sa == sb) return true; diff = path + ": " + sa + " / " + sb; return false; }
        var da = a as IDictionary<string, object>; var db = b as IDictionary<string, object>;
        if (da != null || db != null)
        {
            if (da == null || db == null || da.Count != db.Count) { diff = path + ": Objekt, " + (da == null ? "-" : da.Count.ToString()) + " / " + (db == null ? "-" : db.Count.ToString()); return false; }
            foreach (var kv in da)
            {
                if (!db.ContainsKey(kv.Key)) { diff = path + "/" + kv.Key + ": fehlt in erwartet"; return false; }
                if (!JsonEq(kv.Value, db[kv.Key], path + "/" + kv.Key, out diff)) return false;
            }
            return true;
        }
        var la = a as System.Collections.IList; var lb = b as System.Collections.IList;
        if (la == null || lb == null || la.Count != lb.Count) { diff = path + ": Liste"; return false; }
        for (int i = 0; i < la.Count; i++) if (!JsonEq(la[i], lb[i], path + "[" + i + "]", out diff)) return false;
        return true;
    }

    static IDictionary<string, object> LoadDiagnoseFile()
    {
        string file = FindInRepo(DiagnoseFile);
        if (file == null) return null;
        // Zahlen als Rohtext (RawJson): die Fälle enthalten Zahlen außerhalb von double, decimal und Int64. Der Leser kürzt
        // keine Schlüssel und nimmt den leeren Schlüssel (anders als JavaScriptSerializer unter Mono).
        return Json.Obj(RawJson.Parse(File.ReadAllText(file, Encoding.UTF8)));
    }

    static void DiagnoseCases()
    {
        var root = LoadDiagnoseFile();
        if (root == null) { Check("Testfälle der Diagnose gefunden (" + DiagnoseFile + "; STUNDENPLAN_REPO setzen)", false, ""); return; }
        var cases = Json.Arr(Json.Get(root, "faelle"));
        Check("Testfälle gelesen", Json.Int(root, "version") == 1 && cases != null && cases.Count >= 54, cases == null ? "null" : cases.Count.ToString());
        if (cases == null) return;
        foreach (object co in cases)
        {
            var c = Json.Obj(co);
            var input = Json.Arr(Json.Get(c, "eingabe")); var expected = Json.Arr(Json.Get(c, "erwartet"));
            var ids = new Dictionary<string, int>();   // je Fall eine leere Tabelle, alle Antworten des Falls teilen sie
            string diff = "";
            bool ok = input != null && expected != null && input.Count == expected.Count;
            for (int i = 0; ok && i < input.Count; i++)
                ok = JsonEq(Diagnose.Anonymize(input[i], ids), expected[i], "[" + i + "]", out diff);
            Check("Fall " + Json.Str(c, "name"), ok, diff);
        }
    }

    /// Anonymisiert JSON-Text (Zahlen als Rohtext) mit einer Tabelle und gibt das JSON zurück.
    static string AnonText(string json, Dictionary<string, int> ids)
    {
        return Json2(Diagnose.Anonymize(RawJson.Parse(json), ids));
    }

    /// Kennungen in jeder Schreibweise und Größe (Regel des Besitzers, SI-7): jede Zahl > 0 unter einem Kennungsschlüssel
    /// wird zur Ersatznummer, gleiche Nummer genau bei mathematisch gleichem Wert, nie der Rohtext.
    static void DiagnoseNumbers()
    {
        string big = "1" + new string('0', 399), big2 = "9" + new string('8', 399);
        var ids = new Dictionary<string, int>();
        // 1234 in allen Schreibweisen: eine Nummer
        string json = AnonText("{\"a\":1234,\"b\":1234.0,\"c\":1234e0,\"d\":1.234e3,\"e\":12340e-1,\"f\":1234e0000000,\"g\":0.1234e4,\"h\":1234E+0,\"i\":1234.000e000,\"j\":123400e-2}", ids);
        var r = Json.Obj(RawJson.Parse(json));
        Check("ohne Kennungsschlüssel bleiben Zahlen unverändert stehen", json.Contains("\"f\": 1234e0000000") && r.Count == 10, json.Replace("\n", "|"));
        ids = new Dictionary<string, int>();
        json = AnonText("{\"aId\":1234,\"bId\":1234.0,\"cId\":1234e0,\"dId\":1.234e3,\"eId\":12340e-1,\"fId\":1234e0000000,\"gId\":0.1234e4,\"hId\":1234E+0,\"iId\":1234.000e000,\"jId\":123400e-2,\"kId\":1234e-0,\"lId\":[1234, 1.234e3]}", ids);
        r = Json.Obj(RawJson.Parse(json));
        bool all1 = true;
        foreach (var kv in r) if (!(kv.Key == "lId" ? Is(((System.Collections.IList)kv.Value)[0], 1) && Is(((System.Collections.IList)kv.Value)[1], 1) : Is(kv.Value, 1))) all1 = false;
        Check("1234 in jeder Schreibweise = eine Nummer", all1 && ids.Count == 1, json.Replace("\n", "|"));
        Check("Ziffern-Schlüssel \"01234\" teilt die Nummer", Json2(Diagnose.Anonymize(RawJson.Parse("{\"01234\":{\"x\":1},\"qId\":1.234e3}"), ids)).Replace("\n", "").Replace(" ", "") == "{\"1\":{\"x\":1},\"qId\":1}", "");

        // verschiedene Werte: verschiedene Nummern, auch wenn sie als double oder decimal gleich wären
        ids = new Dictionary<string, int>();
        json = AnonText("{\"aId\":1.5,\"bId\":1.50000000000000000001,\"cId\":1.50,\"dId\":1500e-3,\"eId\":0.15e1,\"fId\":12345678901234567890,\"gId\":12345678901234567891,\"hId\":123456789e400,\"iId\":1.23456789e408,"
                        + "\"jId\":1e-400,\"kId\":0.1e-399,\"lId\":" + big + ",\"mId\":1e399,\"nId\":" + big2 + ",\"oId\":1e99999999999999999999,\"pId\":10e99999999999999999998,\"qId\":1e99999999999999999998,\"rId\":1e-99999999999999999999,\"sId\":0.1e-99999999999999999998}", ids);
        r = Json.Obj(RawJson.Parse(json));
        var expect = new Dictionary<string, int> { { "aId", 1 }, { "bId", 2 }, { "cId", 1 }, { "dId", 1 }, { "eId", 1 }, { "fId", 3 }, { "gId", 4 }, { "hId", 5 }, { "iId", 5 },
            { "jId", 6 }, { "kId", 6 }, { "lId", 7 }, { "mId", 7 }, { "nId", 8 }, { "oId", 9 }, { "pId", 9 }, { "qId", 10 }, { "rId", 11 }, { "sId", 11 } };
        var wrong = new List<string>();
        foreach (var kv in expect) if (!r.ContainsKey(kv.Key) || !Is(r[kv.Key], kv.Value)) wrong.Add(kv.Key + "=" + (r.ContainsKey(kv.Key) ? r[kv.Key] : "fehlt") + " statt " + kv.Value);
        Check("verschiedene Werte, gleiche Werte (ohne Rundung, beliebig groß)", wrong.Count == 0, string.Join(", ", wrong.ToArray()));
        Check("nie der Rohtext", !json.Contains("e400") && !json.Contains("e-400") && !json.Contains("e408") && !json.Contains("0000000000") && !json.Contains("12345678901234567890"), json.Length + " Zeichen");

        // Ziffern-Schlüssel in beliebiger Länge teilen die Nummer mit der Zahl
        ids = new Dictionary<string, int>();
        json = AnonText("{\"" + big + "\":{\"x\":1},\"personId\":" + big + ",\"" + big2 + "\":2,\"studentId\":1e399,\"000" + big2 + "\":3,\"1000\":4,\"kId\":1e3}", ids);
        r = Json.Obj(RawJson.Parse(json));
        Check("400-stellige Ziffern-Schlüssel und Zahlen teilen die Nummer", r.ContainsKey("1") && Is(r["personId"], 1) && r.ContainsKey("2") && Is(r["studentId"], 1) && Is(r["kId"], 3) && r.ContainsKey("3") && !json.Contains(big), json.Length + " Zeichen, " + r.Count + " Schlüssel");

        // null, negativ und Null bleiben (in der Schreibweise der Antwort), keine Nummer verbraucht
        ids = new Dictionary<string, int>();
        json = AnonText("{\"aId\":0,\"bId\":0.0,\"cId\":-1,\"dId\":-1234e0,\"eId\":0e5,\"fId\":-0,\"gId\":[0,-1],\"hId\":1e-400}", ids);
        r = Json.Obj(RawJson.Parse(json));
        Check("0, negative und 0e5 bleiben; die nächste Kennung ist 1", json.Contains("\"dId\": -1234e0") && json.Contains("\"eId\": 0e5") && Is(r["hId"], 1) && ids.Count == 1, json.Replace("\n", "|"));
        Check("Zahlenvergleich: 1.5 ≠ 1.50000000000000000001, 0.0 = 0, -0 = 0",
              !NumEq(new RawNumber("1.5"), new RawNumber("1.50000000000000000001")) && NumEq(new RawNumber("0.0"), new RawNumber("0")) && NumEq(new RawNumber("-0"), new RawNumber("0")) && NumEq(1234, new RawNumber("1.234e3"))
              && NumEq(1234.0, 1234m) && NumEq(new RawNumber("1e0"), 1), "");
        // der Mitschnitt einer echten Antwort (UntisClient): Zahlen als Rohtext, nicht über double oder decimal (was der Leser der App
        // selbst nicht mehr liest, etwa 123456789e400, kommt gar nicht erst in den Mitschnitt: dann „Unerwartete Antwort – kein JSON.“)
        using (var fake = new FakeServer())
        {
            fake.Handler = delegate (string path, string body)
            {
                return new Reply(200, "{\"jsonrpc\":\"2.0\",\"id\":\"x\",\"result\":{\"personId\":1.234e3,\"klasseId\":1234,\"studentIds\":[12340e-1,1234567890123456789012345678901234567890],\"n\":1e300}}");
            };
            var cl = new UntisClient(fake.Url, "gym-musterstadt");
            cl.Trace = new List<TraceEntry>();
            cl.Rpc("getPerson", null);
            string tj = Json2(Diagnose.Anonymize(cl.Trace[0].Body, new Dictionary<string, int>()));
            Check("Antwort mit Zahlen in jeder Form: Kennungen zu Nummern", tj.Replace("\n", "").Replace(" ", "") == "{\"personId\":1,\"klasseId\":1,\"studentIds\":[1,2],\"n\":1e300}", tj.Replace("\n", "|"));
        }
        Check("Leser: ungültiges JSON wird abgelehnt", Thrown2("{\"a\":01}") && Thrown2("{\"a\":1.}") && Thrown2("{\"a\":1e}") && Thrown2("[1,]") && Thrown2("{\"a\":1} x") && !Thrown2("[1e400,-0,\"\\u00e4\\ud83d\\ude00\"]"), "");
    }

    static bool Is(object v, int n) { return NumEq(v, n); }

    static bool Thrown2(string json)
    {
        try { RawJson.Parse(json); return false; } catch (FormatException) { return true; }
    }

    /// Ein kleiner Server auf dem eigenen Rechner, der je Anfrage eine feste Antwort gibt (für Fehlerfälle, die der Mock nicht kennt).
    class Reply
    {
        public int Status; public string Body;
        public Reply(int status, string body) { Status = status; Body = body; }
    }

    class FakeServer : IDisposable
    {
        readonly System.Net.Sockets.TcpListener listener;
        readonly System.Threading.Thread thread;
        public Func<string, string, Reply> Handler;   // (Pfad mit Query, Inhalt) → Antwort
        public string Url { get { return "http://127.0.0.1:" + ((IPEndPoint)listener.LocalEndpoint).Port; } }

        public FakeServer()
        {
            listener = new System.Net.Sockets.TcpListener(IPAddress.Loopback, 0);
            listener.Start();
            thread = new System.Threading.Thread(Loop);
            thread.IsBackground = true;
            thread.Start();
        }

        void Loop()
        {
            while (true)
            {
                System.Net.Sockets.TcpClient cl;
                try { cl = listener.AcceptTcpClient(); } catch { return; }
                try { Serve(cl); } catch { }
                finally { try { cl.Close(); } catch { } }
            }
        }

        void Serve(System.Net.Sockets.TcpClient cl)
        {
            var st = cl.GetStream();
            var buf = new List<byte>();
            var one = new byte[4096];
            int head = -1;
            while (head < 0)
            {
                int n = st.Read(one, 0, one.Length);
                if (n <= 0) return;
                for (int i = 0; i < n; i++) buf.Add(one[i]);
                string t = Encoding.ASCII.GetString(buf.ToArray());
                head = t.IndexOf("\r\n\r\n", StringComparison.Ordinal);
            }
            string header = Encoding.ASCII.GetString(buf.ToArray(), 0, head);
            int length = 0;
            foreach (string line in header.Split('\n'))
                if (line.StartsWith("Content-Length:", StringComparison.OrdinalIgnoreCase)) int.TryParse(line.Substring(15).Trim(), out length);
            while (buf.Count - (head + 4) < length)
            {
                int n = st.Read(one, 0, one.Length);
                if (n <= 0) break;
                for (int i = 0; i < n; i++) buf.Add(one[i]);
            }
            string body = Encoding.UTF8.GetString(buf.ToArray(), head + 4, Math.Max(0, buf.Count - (head + 4)));
            string[] first = header.Split('\r')[0].Split(' ');
            Reply r = Handler(first.Length > 1 ? first[1] : "", body);
            byte[] data = Encoding.UTF8.GetBytes(r.Body);
            byte[] h = Encoding.ASCII.GetBytes("HTTP/1.1 " + r.Status + " X\r\nContent-Type: application/json; charset=utf-8\r\nContent-Length: " + data.Length + "\r\nConnection: close\r\n\r\n");
            st.Write(h, 0, h.Length);
            st.Write(data, 0, data.Length);
            st.Flush();
        }

        public void Dispose() { try { listener.Stop(); } catch { } }
    }

    /// Der feste Text der Diagnose zu dem, was die Aktion wirft.
    static string Thrown(Action a)
    {
        try { a(); }
        catch (Exception e) { return UntisException.ReportOf(e); }
        return "(kein Fehler)";
    }

    static System.Text.RegularExpressions.Regex TemplateRe(string vorlage)
    {
        string r = System.Text.RegularExpressions.Regex.Escape(vorlage);
        r = r.Replace("<Typname>", "[A-Za-z0-9_]+").Replace("<Status>", "-?[0-9]+").Replace("<Code>", "-?[0-9]+")
             .Replace("<errorCode>", "[A-Za-z0-9_-]{1,40}").Replace("<messageKey>", "[A-Za-z0-9_-]{1,40}");
        return new System.Text.RegularExpressions.Regex("^" + r + "\\z", System.Text.RegularExpressions.RegexOptions.CultureInvariant);
    }

    static void DiagnoseErrorTexts()
    {
        var root = LoadDiagnoseFile();
        if (root == null) { Check("Fehlertexte gefunden (" + DiagnoseFile + "; STUNDENPLAN_REPO setzen)", false, ""); return; }
        var texts = Json.Arr(Json.Get(root, "fehlertexte"));
        Check("Fehlertexte gelesen", texts != null && texts.Count >= 28, texts == null ? "null" : texts.Count.ToString());
        if (texts == null) return;

        // Was Windows je Art erzeugt. Die Diagnose zeigt nur diese festen Texte: nichts vom Server, Zugang oder System.
        var made = new Dictionary<string, string>();
        const string Leak = "Max Muster";   // Text, der nirgends im Bericht stehen darf (kommt vom „Server“ oder aus der Ausnahme)
        using (var fake = new FakeServer())
        {
            string mode = "";
            fake.Handler = delegate (string path, string body)
            {
                if (mode == "kein_token") return new Reply(200, "<html>" + Leak + "</html>");
                if (path.Contains("api/token/new")) return new Reply(200, "tok");
                switch (mode)
                {
                    case "http_status": return new Reply(500, "{}");
                    case "http_status_mit_errorcode": return new Reply(500, "{\"errorCode\":\"ERR_X\"}");
                    case "http_status_errorcode_ungueltig": return new Reply(500, "{\"errorCode\":\"" + Leak + "\"}");
                    case "http_status_errorcode_zahl": return new Reply(500, "{\"errorCode\":123}");
                    case "http_403": return new Reply(403, "{\"errorCode\":\"FORBIDDEN\"}");
                    case "http_404": return new Reply(404, "");
                    case "http_umleitung": return new Reply(302, "");
                    case "rpc_code_bekannt": return new Reply(200, "{\"jsonrpc\":\"2.0\",\"id\":\"x\",\"error\":{\"code\":-8504,\"message\":\"" + Leak + "\"}}");
                    case "rpc_code_unbekannt": return new Reply(200, "{\"jsonrpc\":\"2.0\",\"id\":\"x\",\"error\":{\"code\":-9999,\"message\":\"" + Leak + "\"}}");
                    case "kein_json": return new Reply(200, "<html>" + Leak + "</html>");
                    case "unerwartete_antwort": return new Reply(200, "[\"" + Leak + "\"]");
                    case "keine_sitzung": return new Reply(200, "{\"jsonrpc\":\"2.0\",\"id\":\"x\",\"result\":{}}");
                    case "klasse_nicht_gefunden": return new Reply(200, "{\"jsonrpc\":\"2.0\",\"id\":\"x\",\"result\":[{\"id\":1,\"name\":\"5a\"}]}");
                    case "messagekey_gueltig": return new Reply(200, "{\"data\":{\"error\":{\"message\":\"" + Leak + "\",\"data\":{\"messageKey\":\"not_allowed\"}}}}");
                    case "messagekey_ungueltig": return new Reply(200, "{\"data\":{\"error\":{\"message\":\"" + Leak + "\",\"data\":{\"messageKey\":\"Fehler: " + Leak + "\"}}}}");
                    case "messagekey_zahl": return new Reply(200, "{\"data\":{\"error\":{\"data\":{\"messageKey\":123}}}}");
                    case "fehler_kein_objekt": return new Reply(200, "{\"data\":{\"error\":\"" + Leak + "\"}}");
                    case "legacy_ohne_data": return new Reply(200, "{\"x\":\"" + Leak + "\"}");
                }
                return new Reply(200, "{}");
            };
            Func<string, UntisClient> client = delegate (string m) { mode = m; return new UntisClient(fake.Url, "gym-musterstadt"); };
            Action<string> rest = delegate (string m) { client(m).Rest("GET", "api/rest/view/v1/exams", null, null, false); };
            Action<string> rpc = delegate (string m) { client(m).Rpc("getKlassen", null); };
            Action<string> legacy = delegate (string m) { client(m).Legacy("api/exams", "startDate", 20261207); };
            foreach (string m in new[] { "http_status", "http_status_mit_errorcode", "http_status_errorcode_ungueltig", "http_status_errorcode_zahl", "http_403", "http_404", "http_umleitung" })
                made[m] = Thrown(delegate { rest(m); });
            foreach (string m in new[] { "rpc_code_bekannt", "rpc_code_unbekannt", "kein_json", "unerwartete_antwort" })
                made[m] = Thrown(delegate { rpc(m); });
            foreach (string m in new[] { "messagekey_gueltig", "messagekey_ungueltig", "messagekey_zahl", "fehler_kein_objekt", "legacy_ohne_data" })
                made[m] = Thrown(delegate { legacy(m); });
            made["kein_token"] = Thrown(delegate { rest("kein_token"); });
            made["keine_sitzung"] = Thrown(delegate { client("keine_sitzung").Login("max", "geheim"); });
            made["klasse_nicht_gefunden"] = Thrown(delegate { client("klasse_nicht_gefunden").FindClassId("9z"); });
            made["kein_passwort"] = Thrown(delegate { client("").Login("max", ""); });
        }
        made["https_erforderlich"] = Thrown(delegate { new UntisClient("http://" + Server, "gym-musterstadt"); });
        made["fremde_ausnahme"] = UntisException.ReportOf(new InvalidOperationException(Leak + " in C:\\Users\\max\\geheim.txt"));
        var down = Acc("max", "geheim"); down.Server = "http://127.0.0.1:1";   // nichts hört dort: Verbindung abgelehnt
        made["verbindung"] = (string)Diagnose.AccountEntry(1, down, DateTime.Today, new Dictionary<string, int>())["error"];
        Get(Mock + "/_config?classreg=0");
        try
        {
            var entry = Diagnose.AccountEntry(1, Acc("max", "geheim"), DateTime.Today, new Dictionary<string, int>());
            var secs = (List<object>)entry["sectionErrors"];
            string c = ((Dictionary<string, object>)secs[0]).ContainsKey("classreg") ? (string)((Dictionary<string, object>)secs[0])["classreg"] : "(kein Fehler)";
            made["klassenbuch_nicht_freigegeben"] = c;
        }
        finally { Get(Mock + "/_config?classreg=1"); }

        // Art → was gilt. Verbindungsfehler: Windows kennt eine Art („Keine Verbindung (<Typname der inneren Ausnahme>)“),
        // Zertifikat und Zeitüberschreitung haben dort keinen eigenen Text. Schlüsselbund: gibt es unter Windows nicht
        // (siehe DPAPI unten); „kein_passwort“ heißt hier wie in der Oberfläche „Kein Passwort gespeichert“.
        var alias = new Dictionary<string, string> { { "zertifikat", "verbindung" }, { "zeitueberschreitung", "verbindung" } };
        var noCounterpart = new List<string> { "schluesselbund_nicht_erreichbar", "schluesselbund_lesen", "schluesselbund_speichern", "schluesselbund_zugriff", "schluesselbund_werkzeug_fehlt" };
        var ownWording = new Dictionary<string, string> { { "kein_passwort", "0: Kein Passwort gespeichert – beim Zugang neu eingeben." } };
        var seen = new List<string>();
        foreach (object o in texts)
        {
            var t = Json.Obj(o);
            string art = Json.Str(t, "art"), vorlage = Json.Str(t, "vorlage");
            seen.Add(art);
            if (noCounterpart.Contains(art)) { Check("Fehlertext " + art + ": unter Windows nicht vorhanden", true, ""); continue; }
            string key = alias.ContainsKey(art) ? alias[art] : art;
            string text;
            if (!made.TryGetValue(key, out text)) { Check("Fehlertext " + art + ": hat einen Test", false, "Art fehlt in den Windows-Tests"); continue; }
            if (ownWording.ContainsKey(art)) { Check("Fehlertext " + art + ": eigener Wortlaut der Oberfläche", text == ownWording[art], text); continue; }
            Check("Fehlertext " + art + ": " + text, TemplateRe(vorlage).IsMatch(text), "Vorlage " + vorlage);
            string shown = art == "messagekey_gueltig" ? text.Replace("not_allowed", "") : text;   // der gültige Aufzählungswert darf stehen
            Check("Fehlertext " + art + ": nichts vom Server oder aus der Ausnahme", !shown.Contains(Leak) && !shown.Contains("9z") && !shown.Contains("127.0.0.1")
                  && !shown.Contains("gym-musterstadt") && !shown.Contains("geheim") && !shown.Contains("not_allowed"), text);
        }
        Check("Zahl als errorCode/messageKey wird nicht übernommen", made["http_status_errorcode_zahl"] == "500: HTTP-Fehler 500" && made["messagekey_zahl"] == "-1: WebUntis meldet einen Fehler",
              made["http_status_errorcode_zahl"] + " | " + made["messagekey_zahl"]);
        Check("Legacy ohne Feld data: feste Antwort", made["legacy_ohne_data"] == "0: Unerwartete Antwort.", made["legacy_ohne_data"]);

        // RPC mit HTTP 500 und Antwort ohne JSON: wie unter Linux „kein JSON“; Fehlerantwort im Mitschnitt auf 500 Codepunkte gekürzt
        using (var fake = new FakeServer())
        {
            string emoji = "\U0001F600";
            string longBody = new string('x', 499) + emoji + "Rest";   // das Ersatzpaar beginnt bei Zeichen 500 (Codepunkt 500)
            fake.Handler = delegate (string path, string body)
            {
                if (path.Contains("api/token/new")) return new Reply(200, "tok");
                return path.Contains("jsonrpc") ? new Reply(500, "<html>" + Leak + "</html>") : new Reply(500, longBody);
            };
            var cl = new UntisClient(fake.Url, "gym-musterstadt");
            cl.Trace = new List<TraceEntry>();
            Check("RPC mit HTTP 500 ohne JSON: HTTP-Fehler (Seite des Servers)", Thrown(delegate { cl.Rpc("getKlassen", null); }) == "500: HTTP-Fehler 500", "");
            Thrown(delegate { cl.Rest("GET", "api/rest/view/v1/exams", null, null, false); });
            string head = cl.Trace.Count > 0 ? cl.Trace[cl.Trace.Count - 1].Body as string : null;
            Check("Fehlerantwort im Mitschnitt: 500 Codepunkte, Ersatzpaar ganz", head != null && Diagnose.CodePoints(head) == 500 && head.EndsWith(emoji), head == null ? "null" : head.Length + " Einheiten");
        }

        // Wortlaut der Anzeige bleibt ausführlich (nur die Diagnose ist fest)
        var ex = new UntisException(0, "Klasse \"9z\" nicht gefunden.", "Klasse nicht gefunden.");
        Check("Anzeige und Diagnose getrennt", ex.Message.Contains("9z") && ex.Report() == "0: Klasse nicht gefunden.", ex.Report());
        Check("ohne eigenen Text gilt die Meldung", new UntisException(0, "Fest.").Report() == "0: Fest.", "");

        // Windows-Verschlüsselung (DPAPI): fester Text ohne Meldung von Windows
        var unreadable = Acc("max", ""); unreadable.PasswordUnreadable = true;
        var de = Diagnose.AccountEntry(1, unreadable, DateTime.Today, new Dictionary<string, int>());
        Check("Passwort nicht lesbar (DPAPI): fester Text, keine Anfrage", (string)de["error"] == "0: Windows-Verschlüsselung (DPAPI): Lesen fehlgeschlagen" && ((List<object>)de["calls"]).Count == 0, (string)de["error"]);
        string dir = Path.Combine(Path.GetTempPath(), "spw-test-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(dir);
        Config.DirOverride = dir;
        try
        {
            File.WriteAllText(Path.Combine(dir, "config.txt"), "version=2\r\naccount.a1.server=" + MockConst("FIKTIVER_SERVER_2") + "\r\naccount.a1.school=s\r\naccount.a1.user=u\r\naccount.a1.password=dpapi:AAAA\r\n"
                              + "account.a2.server=" + MockConst("FIKTIVER_SERVER_2") + "\r\naccount.a2.school=s\r\naccount.a2.user=u\r\naccount.a2.password=\r\n", new UTF8Encoding(false));
            var cfg = Config.Load();
            Check("Passwort nicht entschlüsselbar: vermerkt, leer", cfg.Accounts.Count == 2 && cfg.Accounts[0].PasswordUnreadable && cfg.Accounts[0].Password == ""
                  && !cfg.Accounts[1].PasswordUnreadable && cfg.Accounts[0].Clone().PasswordUnreadable, cfg.Accounts.Count.ToString());
        }
        finally { Config.DirOverride = null; try { Directory.Delete(dir, true); } catch { } }
    }

    /// Werte aus tools/mock_untis.py (keine eigenen erfundenen): fiktive Geburtstage und die unbekannte Klasse.
    static void DiagnoseMockValues()
    {
        string file = FindInRepo("tools/mock_untis.py");
        if (file == null) { Check("tools/mock_untis.py gefunden (STUNDENPLAN_REPO setzen)", false, ""); return; }
        string py = File.ReadAllText(file, Encoding.UTF8);
        var gm = System.Text.RegularExpressions.Regex.Match(py, @"GEBURTSTAGE\s*=\s*\{([^}]*)\}");
        var births = new List<string>();
        if (gm.Success) foreach (System.Text.RegularExpressions.Match m in System.Text.RegularExpressions.Regex.Matches(gm.Groups[1].Value, "\"(\\d{4}-\\d{2}-\\d{2})\"")) births.Add(m.Groups[1].Value);
        var km = System.Text.RegularExpressions.Regex.Match(py, "KLASSE_UNBEKANNT\\s*=\\s*\"([^\"]+)\"");
        Check("Geburtstage und unbekannte Klasse aus dem Mock gelesen", births.Count >= 3 && km.Success, births.Count + " / " + km.Success);
        if (births.Count < 3 || !km.Success) return;
        string unknown = km.Groups[1].Value;
        string birth = births[0];
        string number = birth.Replace("-", ""), dotted = birth.Substring(8, 2) + "." + birth.Substring(5, 2) + "." + birth.Substring(0, 4);

        // Geburtstag in einer Serverantwort: weder Text noch Zahl noch Punktform bleibt stehen
        using (var fake = new FakeServer())
        {
            fake.Handler = delegate (string path, string body)
            {
                return new Reply(200, "{\"jsonrpc\":\"2.0\",\"id\":\"x\",\"result\":{\"birthDate\":\"" + birth + "\",\"Birth\":" + number + ",\"geburtstag\":\"" + dotted
                                      + "\",\"dateOfBirth\":null,\"person\":{\"id\":1234,\"birthdate\":\"" + birth + "T00:00:00\"}}}");
            };
            var c = new UntisClient(fake.Url, "gym-musterstadt");
            c.Trace = new List<TraceEntry>();
            c.Rpc("getPerson", null);
            string json = Json2(Diagnose.Anonymize(c.Trace[0].Body));
            Check("Geburtstag als Text und als Zahl: <Datum>", json.Contains("\"birthDate\": \"<Datum>\"") && json.Contains("\"Birth\": \"<Datum>\"") && json.Contains("\"birthdate\": \"<Datum>\"")
                  && json.Contains("\"dateOfBirth\": null"), json.Replace("\n", "|"));
            Check("Geburtstag steht nirgends", !json.Contains(birth) && !json.Contains(number) && !json.Contains(MockBirth(1234, ".").Substring(6)), json.Replace("\n", "|"));
        }

        // eine unbekannte Klasse: im Widget ausführlich, in der Diagnose nur „Klasse nicht gefunden.“
        UntisClient s = new UntisClient(Mock, "gym-musterstadt");
        s.Login("max", "geheim");
        UntisException e = null;
        try { s.FindClassId(unknown); } catch (UntisException x) { e = x; }
        s.Logout();
        Check("Klasse nicht gefunden: Anzeige nennt die Klasse, Diagnose nicht", e != null && e.Message.Contains(unknown) && e.Report() == "0: Klasse nicht gefunden.", e == null ? "kein Fehler" : e.Message + " | " + e.Report());
        var acc = Acc("max", "geheim"); acc.ClassName = unknown;
        string report = Diagnose.Report(new List<Account> { acc }, new DateTime(2026, 12, 7, 21, 45, 0), DateTime.Today);
        Check("unbekannte Klasse steht nicht im Bericht", !report.Contains(unknown), "");
    }

    static bool IsIdKeyT(string key)
    {
        return key == "id" || key.EndsWith("Id") || key.EndsWith("id") || key.EndsWith("ID") || key.EndsWith("Ids") || key.EndsWith("ids") || key.EndsWith("IDs");
    }

    static void WalkIds(object v, string key, List<long> numbers, List<string> keys)
    {
        var d = v as IDictionary<string, object>;
        if (d != null) { foreach (var kv in d) { keys.Add(kv.Key); WalkIds(kv.Value, kv.Key, numbers, keys); } return; }
        var l = v as System.Collections.IList;
        if (l != null) { foreach (object x in l) WalkIds(x, key, numbers, keys); return; }
        if (IsNum(v) && IsIdKeyT(key) && Convert.ToDecimal(v) > 0) numbers.Add(Convert.ToInt64(v));
    }

    /// Kennungen im Bericht des Mock: lückenlos ab 1, gleiche Kennung = gleiche Nummer in beiden Zugängen.
    // ------------------------------------------------------------ RF-3: eine Sitzung, sicher speichern
    static void Session()
    {
        // Schlüssel: derselbe WebUntis-Zugang, auch noch nicht gespeichert und in anderer Schreibweise
        var acc = Acc("Max", "geheim");
        Check("Sperre: Schlüssel gleich für denselben Zugang", SessionLock.Key(acc) == SessionLock.Key(Mock + "/", " Gym-Musterstadt", "max ")
              && SessionLock.Key(acc) == SessionLock.Key(Acc("max", "anderes")), SessionLock.Key(acc));
        Check("Sperre: anderer Benutzer, andere Schule = anderer Schlüssel", SessionLock.Key(acc) != SessionLock.Key(Acc("eltern", "x"))
              && SessionLock.Key(acc) != SessionLock.Key(acc.Server, "andere-schule", "max"), "");

        // vier gleichzeitige Aufrufe (Abruf, Verbindungstest, Diagnose …) laufen nacheinander
        int running = 0, peak = 0; object gate = new object();
        var threads = new List<Thread>();
        for (int i = 0; i < 4; i++)
        {
            var t = new Thread(delegate ()
            {
                SessionLock.Run(acc, delegate ()
                {
                    lock (gate) { running++; if (running > peak) peak = running; }
                    Thread.Sleep(40);
                    lock (gate) running--;
                    return 0;
                });
            });
            threads.Add(t); t.Start();
        }
        foreach (var t in threads) t.Join(10000);
        Check("Sperre: höchstens ein Aufruf je Zugang zugleich", peak == 1, peak.ToString());

        // ein anderer Zugang wartet nicht
        var holding = new ManualResetEvent(false); var release = new ManualResetEvent(false);
        var holder = new Thread(delegate () { SessionLock.Run(acc, delegate () { holding.Set(); release.WaitOne(10000); return 0; }); });
        holder.Start(); holding.WaitOne(5000);
        int other = SessionLock.Run(Acc("eltern", "x"), delegate () { return 7; });
        Check("Sperre: ein anderer Zugang läuft sofort", other == 7, "");

        // Verbindungstest und Diagnose warten auf den laufenden Abruf (RFB-7)
        bool testDone = false, diagDone = false;
        var test = new Thread(delegate () { SessionLock.Run(acc, delegate () { testDone = true; return 0; }); });
        var diag = new Thread(delegate ()
        {
            var ids = new Dictionary<string, int>();
            Diagnose.AccountEntry(1, acc, DateTime.Today, ids);
            diagDone = true;
        });
        test.Start(); diag.Start();
        Thread.Sleep(300);
        Check("Sperre: Test und Diagnose warten auf den Abruf", !testDone && !diagDone, testDone + "/" + diagDone);
        release.Set();
        holder.Join(5000); test.Join(5000); diag.Join(20000);
        Check("Sperre: danach laufen beide", testDone && diagDone, testDone + "/" + diagDone);
        try { SessionLock.Run<int>(acc, delegate () { throw new InvalidOperationException("Abruf scheitert"); }); } catch (InvalidOperationException) { }
        Check("Sperre: nach einem Fehler wieder frei", SessionLock.Run(acc, delegate () { return 1; }) == 1, "");
    }

    static void SavingSafely()
    {
        string dir = Path.Combine(Path.GetTempPath(), "spw-test-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(dir);
        Config.DirOverride = dir;
        try
        {
            string cfg = Path.Combine(dir, "config.txt"), tmp = cfg + ".tmp";
            var c = new Config();
            var a = new Account(); a.Id = "a1"; a.Server = Server; a.School = "gym-musterstadt"; a.User = "max"; a.Password = "geheim";
            c.Accounts.Add(a);
            c.Save();
            Check("Speichern: Datei da, keine Zwischendatei", File.Exists(cfg) && !File.Exists(tmp), "");
            c.Accounts[0].User = "moritz";
            c.Save();
            Check("Speichern über eine vorhandene Datei (File.Replace)", File.Exists(cfg) && !File.Exists(tmp) && Config.Load().Accounts[0].User == "moritz", "");
            Check("Speichern: Passwort nur mit DPAPI", File.ReadAllText(cfg).Contains(".password=dpapi:") && !File.ReadAllText(cfg).Contains("geheim"), "");

            // Absturz älterer Versionen: nur die Zwischendatei ist übrig
            string whole = File.ReadAllText(cfg);
            File.Delete(cfg);
            File.WriteAllText(tmp, whole, new UTF8Encoding(false));
            var adopted = Config.Load();
            Check("liegengebliebene .tmp wird übernommen", adopted.Accounts.Count == 1 && adopted.Accounts[0].User == "moritz" && File.Exists(cfg) && !File.Exists(tmp), adopted.Accounts.Count.ToString());

            // halb geschriebene Zwischendatei (kein Zeilenende am Schluss): nicht übernehmen
            File.Delete(cfg);
            File.WriteAllText(tmp, whole.Substring(0, whole.Length - 4), new UTF8Encoding(false));
            var half = Config.Load();
            Check("halb geschriebene .tmp wird nicht übernommen", half.Accounts.Count == 0 && !File.Exists(cfg), half.Accounts.Count.ToString());
            File.Delete(tmp);

            // eine vorhandene Datei gilt; die Zwischendatei daneben ist ein unfertiger Versuch
            c.Save();
            File.WriteAllText(tmp, "version=2\r\naccount.zz.user=fremd\r\n", new UTF8Encoding(false));
            var keep = Config.Load();
            Check("Zwischendatei neben config.txt wird verworfen", keep.Accounts.Count == 1 && keep.Accounts[0].Id == "a1" && !File.Exists(tmp), "");

            // Zwischenspeicher je Zugang: ebenso
            var data = new AccountData();
            Cache.Save(a, data);
            Cache.Save(a, data);
            Check("Zwischenspeicher: kein .tmp zurück", Directory.GetFiles(dir, "cache-*.tmp").Length == 0 && Directory.GetFiles(dir, "cache-*.json").Length == 1, "");

            // Laden abfangen (RFB-11): gesperrte Datei -> Meldung statt Absturz, nie eine leere Konfiguration
            using (var held = new FileStream(cfg, FileMode.Open, FileAccess.Read, FileShare.None))
            {
                string error;
                var started = DateTime.Now;
                var failed = Config.TryLoad(out error);
                Check("gesperrte Einstellungen: Meldung, keine leere Konfiguration", failed == null && error == Config.LoadFailed && error.Length > 0, error);
            }
            string ok;
            Check("entsperrt: lädt wieder", Config.TryLoad(out ok) != null && ok == "", ok);
        }
        finally
        {
            Config.DirOverride = null;
            try { Directory.Delete(dir, true); } catch { }
        }

        // Speichern ohne Passwort ablehnen (RFB-16, SI-2)
        var none = Acc("max", ""); none.Server = Server;
        Check("Zugang ohne Passwort wird abgelehnt", Config.Refusal(none) == Config.NoPassword, Config.Refusal(none));
        var good = Acc("max", "geheim"); good.Server = Server;
        Check("Zugang mit Passwort wird nicht abgelehnt", Config.Refusal(good) == "", Config.Refusal(good));
        var plain = Acc("max", "geheim"); plain.Server = "http://" + Server;
        Check("http:// wird weiter abgelehnt", Config.Refusal(plain) == UntisClient.HttpsOnly, Config.Refusal(plain));
    }

    static void TestBuildOnly()
    {
        // Dieses Programm ist der Test-Build (MOCK): nur hier gibt es die Ausnahme für den Mock-Server (RFB-15).
        Check("Test-Build hat den Schalter für den Mock", typeof(UntisClient).GetField("AllowLocalHttp") != null, "");
        UntisClient.AllowLocalHttp = false;
        Check("ohne Schalter nur https://", !UntisClient.UrlAllowed("http://127.0.0.1:8765") && !UntisClient.UrlAllowed("http://localhost:8765")
              && UntisClient.UrlAllowed("https://" + Server), "");
        UntisClient.AllowLocalHttp = true;
        Check("mit Schalter nur der eigene Rechner", UntisClient.UrlAllowed("http://127.0.0.1:8765") && UntisClient.UrlAllowed("http://localhost:1")
              && !UntisClient.UrlAllowed("http://" + Server) && !UntisClient.UrlAllowed("http://127.0.0.1@" + Server), "");
        var p = ServicePointManager.SecurityProtocol;
        Check("TLS: Untergrenze 1.2 (ohne SSL 3, 1.0, 1.1)", (p & (SecurityProtocolType.Ssl3 | SecurityProtocolType.Tls | (SecurityProtocolType)768)) == 0
              && (p & SecurityProtocolType.Tls12) != 0, p.ToString());
    }

    static void DiagnoseIds()
    {
        var accounts = new List<Account> { Acc("max", "geheim"), Acc("eltern", "geheim") };
        accounts[1].Id = "t2";
        string json = Diagnose.Report(accounts, new DateTime(2026, 12, 7, 21, 45, 0), DateTime.Today);
        var accs = Json.Arr(Json.Get(Json.Obj(Json.Parse(json)), "accounts"));
        var numbers = new List<long>(); var keys = new List<string>();
        foreach (object a in accs) foreach (object c in Json.Arr(Json.Get(Json.Obj(a), "calls"))) WalkIds(Json.Get(Json.Obj(c), "body"), "", numbers, keys);
        Check("Kennungen unter id-Schlüsseln gefunden", numbers.Count > 10, numbers.Count.ToString());
        long max = 0; var distinct = new List<long>();
        foreach (long n in numbers) { if (n > max) max = n; if (!distinct.Contains(n)) distinct.Add(n); }
        bool gapless = distinct.Count == max;
        Check("Ersatznummern lückenlos ab 1", gapless, distinct.Count + " verschieden, größte " + max);
        bool raw = false;
        foreach (long n in numbers) if (n == 1234 || n == 1235 || n == 900 || n == 4711) raw = true;
        Check("keine echte Kennung als Nummer", !raw, "");
        bool rawKey = false;
        foreach (string k in keys) if (k == "1234" || k == "1235" || k == "900" || k == "71" || k == "52" || k == "4711") rawKey = true;
        Check("keine echte Kennung als Schlüssel", !rawKey, "");
        // das erste Kind des Elternkontos ist im Schülerkonto die eigene personId: dieselbe Nummer
        long child = 0, own = 0;
        foreach (object c in Json.Arr(Json.Get(Json.Obj(accs[0]), "calls")))
        {
            var cd = Json.Obj(c);
            if (Json.Str(cd, "what") == "rpc:authenticate") own = Json.Int(Json.Obj(Json.Get(cd, "body")), "personId");
        }
        foreach (object c in Json.Arr(Json.Get(Json.Obj(accs[1]), "calls")))
        {
            var cd = Json.Obj(c);
            if (Json.Str(cd, "what") != "api/rest/view/v1/timetable/menu") continue;
            var deps = Json.Arr(Json.Get(Json.Obj(Json.Get(cd, "body")), "dependents"));
            if (deps != null && deps.Count > 0) child = Json.Int(Json.Obj(Json.Get(Json.Obj(deps[0]), "resource")), "id");
        }
        Check("gleiche Kennung = gleiche Nummer über beide Zugänge", own > 0 && own == child, own + " / " + child);
    }
    // ------------------------------------------------------------ Anordnung (Layout.cs, wie arrange() unter Linux)
    static string Pts(List<Box> p)
    {
        if (p == null) return "null";
        var parts = new List<string>();
        foreach (var x in p) parts.Add(x.X + "," + x.Y);
        return string.Join(" ", parts.ToArray());
    }

    static void Arranging()
    {
        var wa = new Box(0, 0, 3000, 2000);
        var sizes = new List<Box> { new Box(352, 300), new Box(352, 500), new Box(352, 200) };
        Check("Abstand und Rand 24", Arranger.Gap == 24 && Arranger.Edge == 24, "");
        Check("frei: nichts setzen", Arranger.Arrange("frei", "rechts", 2, sizes, wa, 24, 40) == null && Arranger.Arrange("quatsch", "rechts", 2, sizes, wa, 24, 40) == null, "");
        Check("ohne Widgets: leer", Arranger.Arrange("zeile", "rechts", 2, new List<Box>(), wa, 24, 40).Count == 0, "");
        // wie test_layouts in linux/test_stundenplan.py: Zellen 352 breit, Höhen 300/500/200, Abstand 24
        string r = Pts(Arranger.Arrange("zeile", "rechts", 2, sizes, wa, 24, 40));
        Check("Zeile rechts: nebeneinander von rechts nach links", r == "2608,40 2232,40 1856,40", r);
        r = Pts(Arranger.Arrange("zeile", "links", 2, sizes, wa, 24, 40));
        Check("Zeile links", r == "40,40 416,40 792,40", r);
        r = Pts(Arranger.Arrange("spalte", "links", 2, sizes, wa, 24, 40));
        Check("Spalte links: untereinander mit 24 px", r == "40,40 40,364 40,888", r);
        r = Pts(Arranger.Arrange("block", "rechts", 2, sizes, wa, 24, 40));
        Check("Block 2 Spalten: zweite Zeile unter der höheren", r == "2608,40 2232,40 2608,564", r);
        r = Pts(Arranger.Arrange("block", "links", 1, sizes, wa, 24, 40));
        Check("Block 1 Spalte = Spalte", r == "40,40 40,364 40,888", r);
        r = Pts(Arranger.Arrange("zeile", "mitte", 2, sizes, wa, 24, 40));
        Check("Zeile mittig: Gruppe in der Mitte", r == "948,40 1324,40 1700,40", r);
        r = Pts(Arranger.Arrange("spalte", "rechts", 2, sizes, new Box(0, 0, 3000, 1000), 24, 40));
        Check("Spalte bricht um, wenn sie nicht in die Höhe passt", r == "2608,40 2608,364 2232,40", r);
        r = Pts(Arranger.Arrange("zeile", "rechts", 2, sizes, new Box(0, 0, 900, 2000), 24, 40));
        Check("Zeile bricht um, wenn sie nicht in die Breite passt (zwei nebeneinander)", r == "508,40 132,40 508,564", r);
        r = Pts(Arranger.Arrange("block", "rechts", 3, sizes, new Box(0, 0, 900, 2000), 24, 40));
        Check("Block bricht um, wenn er zu breit wird (3 gewählt, 2 passen)", r == "508,40 132,40 508,564", r);
        r = Pts(Arranger.Arrange("block", "rechts", 3, sizes, new Box(0, 0, 3000, 2000), 24, 40));
        Check("Block mit Platz: gewählte Spaltenzahl", r == "2608,40 2232,40 1856,40", r);
        r = Pts(Arranger.Arrange("zeile", "rechts", 2, sizes, new Box(0, 0, 300, 2000), 24, 40));
        Check("Zeile: mindestens eine Spalte", r == "-92,40 -92,364 -92,888", r);
        // Arbeitsbereich mit Versatz (Taskleiste links/oben)
        r = Pts(Arranger.Arrange("spalte", "links", 2, sizes, new Box(60, 30, 1000, 1000), 24, 16));
        Check("Arbeitsbereich mit Versatz (die dritte bricht um)", r == "76,46 76,370 452,46", r);
        // Höhe ändert sich: der Rest rückt nach
        var taller = new List<Box> { sizes[0], new Box(352, 700), sizes[2] };
        r = Pts(Arranger.Arrange("spalte", "links", 2, taller, wa, 24, 40));
        Check("zweites Widget höher: das dritte rückt nach unten", r == "40,40 40,364 40,1088", r);
        // nichts überlappt, in jeder Anordnung
        bool overlap = false;
        foreach (string lay in Arranger.Layouts)
            foreach (string side in Arranger.Sides)
                foreach (int cols in new[] { 1, 2, 3 })
                {
                    var pos = Arranger.Arrange(lay, side, cols, taller, new Box(0, 0, 1500, 1100), 24, 16);
                    if (pos == null) continue;
                    for (int i = 0; i < pos.Count; i++)
                        for (int j = i + 1; j < pos.Count; j++)
                        {
                            Box a = pos[i], b = pos[j];
                            if (a.Grow(23).Overlaps(b)) overlap = true;   // mindestens 24 px dazwischen
                        }
                }
        Check("keine Überlappung, immer 24 px Abstand", !overlap, "");

        // neues Widget: erster freier Platz mit seiner echten Höhe
        var area = new Box(0, 0, 1000, 800);
        var size = new Box(300, 200);
        var taken = new List<Box>();
        var p0 = Arranger.FreeSpot(area, 16, 24, 20, size, taken);
        Check("erster Platz oben rechts", p0.X == 684 && p0.Y == 16, p0.X + "," + p0.Y);
        taken.Add(p0);
        var p1 = Arranger.FreeSpot(area, 16, 24, 20, size, taken);
        Check("zweiter Platz bündig links daneben, 24 px Abstand", p1.X == 360 && p1.Y == 16, p1.X + "," + p1.Y);
        taken.Add(p1);
        var p2 = Arranger.FreeSpot(area, 16, 24, 20, size, taken);
        Check("dritter Platz: nach links, solange er passt", p2.Y == 16 && p2.X >= 0 && p2.X + 300 + 24 <= 360, p2.X + "," + p2.Y);
        taken.Add(p2);
        var p3 = Arranger.FreeSpot(area, 16, 24, 20, size, taken);
        Check("danach unter dem ersten, rechts beginnend", p3.X == 684 && p3.Y == 240, p3.X + "," + p3.Y);
        var tall = Arranger.FreeSpot(area, 16, 24, 20, new Box(300, 700), new List<Box> { new Box(684, 16, 300, 200) });
        Check("echte Höhe zählt: ein hohes Widget passt nicht unter das erste, daneben schon", tall.Y == 16 && tall.X == 360, tall.X + "," + tall.Y);
        bool clear = true;
        var q = Arranger.FreeSpot(area, 16, 24, 20, size, new List<Box> { new Box(0, 0, 1000, 800) });
        Check("kein Platz: versetzt im Arbeitsbereich", clear && q.X >= 0 && q.Y >= 0, q.X + "," + q.Y);
    }

    // ------------------------------------------------------------ Feste Höhe: ganze Einträge, „+ N weitere“
    static void FixedHeight()
    {
        int[] e = { 50, 50, 50, 50 };
        Check("passt alles: alle Einträge, kein Hinweis", Fit.KeepCount(e, 100, 20, 300) == 4 && Fit.KeepCount(e, 100, 20, 400) == 4, "");
        Check("ein Pixel zu wenig: der Hinweis braucht Platz", Fit.KeepCount(e, 100, 20, 299) == 3 && Fit.KeepCount(e, 100, 20, 270) == 3, Fit.KeepCount(e, 100, 20, 270).ToString());
        Check("Hinweis passt nicht mehr daneben: einer weniger", Fit.KeepCount(e, 100, 20, 269) == 2 && Fit.KeepCount(e, 100, 20, 220) == 2, Fit.KeepCount(e, 100, 20, 269).ToString());
        Check("nur ganze Einträge", Fit.KeepCount(e, 100, 20, 239) == 2, "");
        Check("nichts passt: null Einträge", Fit.KeepCount(e, 100, 20, 150) == 0 && Fit.KeepCount(e, 100, 20, 0) == 0, "");
        Check("keine Einträge", Fit.KeepCount(new int[0], 100, 20, 50) == 0, "");
        Check("unterschiedlich hohe Einträge von vorn", Fit.KeepCount(new[] { 30, 80, 20, 20 }, 40, 15, 170) == 2 && Fit.KeepCount(new[] { 30, 80, 20, 20 }, 40, 15, 185) == 3, "");
        Check("Hinweis „+ N weitere“", Fit.MoreText(3) == "+ 3 weitere" && Fit.MoreText(1) == "+ 1 weitere", Fit.MoreText(3));
        int shown = Fit.KeepCount(e, 100, 20, 270);
        Check("gezeigt + weggelassen = alle", shown + (e.Length - shown) == 4 && Fit.MoreText(e.Length - shown) == "+ 1 weitere", "");
    }

    // ------------------------------------------------------------ Einstellungen: Anordnung, Reihenfolge, Höhe
    static void LayoutConfig()
    {
        string dir = Path.Combine(Path.GetTempPath(), "spw-test-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(dir);
        Config.DirOverride = dir;
        try
        {
            string file = Path.Combine(dir, "config.txt");
            // Einstellungen älterer Versionen ohne Anordnung und Höhe: frei, Positionen und Reihenfolge bleiben
            File.WriteAllText(file, "version=2\r\nwidget.b.kind=exams\r\nwidget.b.x=300\r\nwidget.b.y=40\r\nwidget.a.kind=timetable\r\nwidget.a.x=10\r\nwidget.a.y=20\r\nwidget.a.width=320\r\n", new UTF8Encoding(false));
            var c = Config.Load();
            Check("alt: Anordnung frei", c.Layout == "frei" && c.LayoutSide == "rechts" && c.LayoutColumns == 2, c.Layout);
            Check("alt: Positionen und Reihenfolge bleiben", c.Widgets.Count == 2 && c.Widgets[0].Id == "b" && c.Widgets[0].X == 300 && c.Widgets[0].Y == 40
                  && c.Widgets[1].Id == "a" && c.Widgets[1].X == 10 && c.Widgets[1].Y == 20, "");
            Check("alt: Höhe nach Inhalt", c.Widgets[0].Height == 0 && c.Widgets[1].Height == 0, "");
            // speichern und wieder laden
            c.Layout = "block"; c.LayoutSide = "mitte"; c.LayoutColumns = 3;
            c.Widgets[0].Height = 400; c.Widgets.Reverse();
            c.Save();
            var d = Config.Load();
            Check("Anordnung gespeichert", d.Layout == "block" && d.LayoutSide == "mitte" && d.LayoutColumns == 3, d.Layout + " " + d.LayoutSide + " " + d.LayoutColumns);
            Check("Reihenfolge der Liste gespeichert", d.Widgets.Count == 2 && d.Widgets[0].Id == "a" && d.Widgets[1].Id == "b", d.Widgets[0].Id + d.Widgets[1].Id);
            Check("Höhe je Widget gespeichert", d.Widgets[1].Height == 400 && d.Widgets[0].Height == 0, "");
            Check("Kopie behält Anordnung und Höhe", d.Clone().Layout == "block" && d.Clone().Widgets[1].Height == 400, "");
            string text = File.ReadAllText(file);
            Check("Schlüssel in der Datei", text.Contains("layout=block") && text.Contains("layoutSide=mitte") && text.Contains("layoutColumns=3") && text.Contains("widget.b.height=400"), "");
            // ungültige Werte
            File.WriteAllText(file, "version=2\r\nlayout=diagonal\r\nlayoutSide=oben\r\nlayoutColumns=99\r\nwidget.a.kind=exams\r\nwidget.a.height=5\r\nwidget.b.kind=exams\r\nwidget.b.height=99999\r\nwidget.c.kind=exams\r\nwidget.c.height=-3\r\n", new UTF8Encoding(false));
            var e = Config.Load();
            Check("ungültig: frei, rechts, höchstens 6 Spalten", e.Layout == "frei" && e.LayoutSide == "rechts" && e.LayoutColumns == 6, e.Layout + " " + e.LayoutSide + " " + e.LayoutColumns);
            Check("Höhe begrenzt, negativ = nach Inhalt", e.Widgets[0].Height == Config.MinHeight && e.Widgets[1].Height == Config.MaxHeight && e.Widgets[2].Height == 0,
                  e.Widgets[0].Height + " " + e.Widgets[1].Height + " " + e.Widgets[2].Height);
        }
        finally
        {
            Config.DirOverride = null;
            try { Directory.Delete(dir, true); } catch { }
        }
    }

    // ------------------------------------------------------------ Abruf robust (Konzept review.md, Inhalt 2, RF-2)
    // Dieselben Fälle prüfen Linux (AbrufRobust), Android (AbrufTest) und iPhone/Mac (AbrufTests); die Fälle schaltet
    // /_config?fehler=… am Mock ein (Kopf von tools/mock_untis.py).
    const string RestPath = "rest/view/v1/";
    static List<IDictionary<string, object>> trail;

    static List<IDictionary<string, object>> MockLog()
    {
        var list = new List<IDictionary<string, object>>();
        foreach (object o in Json.Arr(Json.Parse(Get(Mock + "/_log")))) list.Add(Json.Obj(o));
        return list;
    }

    static void MockConfig(string query) { Get(Mock + "/_config?" + query); }

    /// Ein Abruf mit festem „heute“ (ein Montag vor den Ferien des Mocks); trail ist danach der Verlauf dieses Abrufs.
    static AccountData Abruf(string user, AccountData previous)
    {
        MockConfig("heute=20261207");
        int n = MockLog().Count;
        try { return UntisClient.FetchAccount(Mock, "gym-musterstadt", user, "geheim", "", new DateTime(2026, 12, 7), null, previous); }
        finally { var all = MockLog(); trail = all.GetRange(Math.Min(n, all.Count), all.Count - Math.Min(n, all.Count)); }
    }

    static List<IDictionary<string, object>> Calls(string method)
    {
        var list = new List<IDictionary<string, object>>();
        foreach (var e in trail) if (Json.Str(e, "method") == method) list.Add(e);
        return list;
    }

    static int PathCount(string ending)
    {
        int n = 0;
        foreach (var e in trail) if (Json.Str(e, "path").EndsWith(ending, StringComparison.Ordinal)) n++;
        return n;
    }

    static string Logins()
    {
        var parts = new List<string>();
        foreach (var e in trail) { string m = Json.Str(e, "method"); if (m == "authenticate" || m == "logout") parts.Add(m); }
        return string.Join(",", parts.ToArray());
    }

    static string Keys(IDictionary<string, string> d) { return string.Join(",", new List<string>(d.Keys).ToArray()); }

    static string Snapshot<X>(List<X> list)
    {
        var parts = new List<string>();
        foreach (X x in list) parts.Add(Json.Write(Json.Fields(x)));
        return string.Join("|", parts.ToArray());
    }

    static UntisException Fault(Action a)
    {
        try { a(); }
        catch (UntisException e) { return e; }
        return null;
    }

    static string Kinds(List<ClassregItem> list)
    {
        var kinds = new List<string>();
        foreach (var c in list) kinds.Add(c.Kind);
        kinds.Sort(StringComparer.Ordinal);
        return string.Join(",", kinds.ToArray());
    }

    static void AbrufRobust()
    {
        MockConfig("reset=1");
        try
        {
            // 401: einmal je Sitzung abmelden und neu anmelden
            MockConfig("fehler=" + RestPath + "exams:401:1");
            var acc = Abruf("eltern", null);
            Check("401 einmal: abmelden und neu anmelden", Logins() == "authenticate,logout,authenticate,logout", Logins());
            Check("401 einmal: Tests da, keine Fehler", acc.Children.Count == 2 && acc.Children[0].Exams.Count == 2 && acc.Children[0].Errors.Count == 0 && acc.Children[1].Errors.Count == 0, "");
            MockConfig("reset=1"); MockConfig("fehler=" + RestPath + "exams:401");
            acc = Abruf("eltern", null);
            int anmeldungen = 0; foreach (var e in trail) if (Json.Str(e, "method") == "authenticate") anmeldungen++;
            Check("401 danach: nur eine weitere Anmeldung", anmeldungen == 2, anmeldungen.ToString());
            bool ok = acc.Children.Count == 2 && acc.Error == "";
            foreach (var cd in acc.Children)
                ok = ok && cd.Errors.ContainsKey("exams") && cd.Errors["exams"].StartsWith("HTTP-Fehler 401") && Keys(cd.Errors) == "exams" && cd.Homework.Count > 0;
            Check("401 danach: Fehler des Bereichs, Rest bleibt", ok, "");
            MockConfig("reset=1"); MockConfig("fehler=" + RestPath + "exams:401:1,authenticate:rpc-8504:-1:1");
            var fail = Fault(delegate { Abruf("eltern", null); });
            Check("Neuanmeldung gescheitert: Fehler des Zugangs", fail != null && fail.Code == -8504 && fail.Account && !fail.Connection, fail == null ? "kein Fehler" : fail.Report());
            Check("Neuanmeldung gescheitert: nur eine Wiederholung", Logins() == "authenticate,logout,authenticate", Logins());

            // Kinderliste ohne Antwort: Fehler des Zugangs, die alten Daten bleiben
            foreach (string art in new[] { "abbruch", "503" })
            {
                MockConfig("reset=1"); MockConfig("fehler=" + RestPath + "timetable/menu:" + art);
                fail = Fault(delegate { Abruf("eltern", null); });
                Check("Kinderliste " + art + ": Fehler des Zugangs", fail != null && fail.Connection && !fail.Account && Logins() == "authenticate,logout", fail == null ? "kein Fehler" : fail.Report() + " " + Logins());
            }
            // 401 bleibt auch nach der einen Neuanmeldung: Fehler des Zugangs, nicht eine leere Kinderliste
            foreach (string fehler in new[] { RestPath + "timetable/menu:401", RestPath + "timetable/menu:401," + RestPath + "app/data:401" })
            {
                MockConfig("reset=1"); MockConfig("fehler=" + fehler);
                fail = Fault(delegate { Abruf("eltern", null); });
                Check("Kinderliste 401 danach: Fehler des Zugangs", fail != null && fail.Code == 401 && fail.Account && Logins() == "authenticate,logout,authenticate,logout",
                      fail == null ? "kein Fehler" : fail.Report() + " " + Logins());
            }
            MockConfig("reset=1"); MockConfig("fehler=" + RestPath + "timetable/menu:403");
            acc = Abruf("eltern", null);
            Check("Kinderliste 403: nächste Quelle", Join(acc.Children, delegate (ChildData c) { return c.Child.Name; }) == "Max Muster,Mia Muster", "");

            // unerwartete Antworten: fester Text, nur dieser Bereich
            MockConfig("reset=1"); MockConfig("fehler=rest/view/v1/classreg/homework/list:kaputt");
            acc = Abruf("eltern", null);
            ok = acc.Error == "";
            foreach (var cd in acc.Children)
                ok = ok && Keys(cd.Errors) == "homework" && cd.Errors["homework"] == "Unerwartete Antwort." && cd.ErrorsReport["homework"] == "0: Unerwartete Antwort."
                     && cd.Lessons.Count > 0 && cd.Exams.Count > 0;
            Check("kaputte Antwort: „Unerwartete Antwort.“ nur im Bereich", ok, "");
            MockConfig("reset=1"); MockConfig("fehler=" + RestPath + "exams:keinjson");
            var cd0 = Abruf("eltern", null).Children[0];
            Check("HTML statt JSON: Fehler des Bereichs", Keys(cd0.Errors) == "exams" && cd0.Errors["exams"].StartsWith("Unerwartete Antwort") && cd0.Homework.Count > 0, Keys(cd0.Errors));
            MockConfig("reset=1"); MockConfig("fehler=getClassregEvents:kaputt");
            cd0 = Abruf("eltern", null).Children[0];
            Check("Text statt Liste im RPC: Fehler des Bereichs", Keys(cd0.Errors) == "classreg" && cd0.Lessons.Count > 0, Keys(cd0.Errors));
            UntisException err;
            int nichts = UntisClient.Guarded<int>(delegate { throw new InvalidOperationException("x"); }, out err);
            Check("Ausnahme beim Auslesen: fester Text", nichts == 0 && err != null && err.Message == "Unerwartete Antwort." && err.Report() == "0: Unerwartete Antwort.", "");
            var account = new UntisException(-8504, "x"); account.Account = true;
            Check("Guarded: Fehler des Zugangs geht weiter", Fault(delegate { UntisClient.Guarded<int>(delegate { throw account; }, out err); }) == account, "");

            // Tage, die es nicht gibt
            MockConfig("reset=1"); MockConfig("ungueltigesDatum=1");
            cd0 = Abruf("max", null).Children[0];
            bool bad = false; foreach (var l in cd0.Lessons) if (l.Date == 20261345) bad = true;
            Check("unmögliche Tage zählen nicht", cd0.Errors.Count == 0 && cd0.Homework.Count == 4 && !bad, Keys(cd0.Errors) + " " + cd0.Homework.Count);
            Check("Parse.Date: Kalender, Schalttag, Überlauf", Parse.Date("2026-02-30") == 0 && Parse.Date(20261345) == 0 && Parse.Date("20261301") == 0
                  && Parse.Date(double.NaN) == 0 && Parse.Date(1e19) == 0 && Parse.Date("2024-02-29") == 20240229, "");
            Check("Parse.Time: Überlauf", Parse.Time(double.NaN) == 0 && Parse.Time(1e19) == 0, "");

            // Verbindungsfehler im Bereich: die letzten Daten bleiben
            MockConfig("reset=1");
            var gut = Abruf("eltern", null);
            string[][] faelle = {
                new[] { RestPath + "exams", "abbruch", "exams" },
                new[] { "rest/view/v1/classreg/homework/list", "503", "homework" },
                new[] { "getTimetable", "503", "timetable" },
                new[] { "rest/view/v1/classreg/homework/list", "502", "homework" } };
            foreach (string[] f in faelle)
            {
                MockConfig("reset=1"); MockConfig("fehler=" + f[0] + ":" + f[1]);
                acc = Abruf("eltern", gut);
                ok = acc.Children.Count == gut.Children.Count && acc.Error == "";
                for (int i = 0; ok && i < acc.Children.Count; i++)
                {
                    ChildData neu = acc.Children[i], alt = gut.Children[i];
                    string a = f[2] == "exams" ? Snapshot(alt.Exams) : f[2] == "homework" ? Snapshot(alt.Homework) : Snapshot(alt.Lessons);
                    string b = f[2] == "exams" ? Snapshot(neu.Exams) : f[2] == "homework" ? Snapshot(neu.Homework) : Snapshot(neu.Lessons);
                    ok = a == b && a.Length > 0 && Keys(neu.Errors) == f[2] && neu.Child.ClassId == alt.Child.ClassId && neu.Child.ClassName == alt.Child.ClassName;
                }
                string text = acc.Children[0].Errors.ContainsKey(f[2]) ? acc.Children[0].Errors[f[2]] : "";
                Check("Verbindungsfehler " + f[1] + " bei " + f[2] + ": letzte Daten bleiben, Fehler dabei", ok && (text.StartsWith("Keine Verbindung") || text.StartsWith("HTTP-Fehler 50")), text);
                var leer = Abruf("eltern", null).Children[0];
                int n = f[2] == "exams" ? leer.Exams.Count : f[2] == "homework" ? leer.Homework.Count : leer.Lessons.Count;
                Check("  ohne letzte Daten: leer, dazu der Fehler", n == 0 && leer.Errors.ContainsKey(f[2]), f[2] + " " + n);
            }
            MockConfig("reset=1"); MockConfig("fehler=classreg/absences:abbruch");
            acc = Abruf("eltern", gut);
            Check("Abwesenheiten ohne Antwort: Klassenbuch und Abwesenheiten bleiben", Kinds(acc.Children[0].Classreg) == Kinds(gut.Children[0].Classreg) && Keys(acc.Children[0].Errors) == "absences", Keys(acc.Children[0].Errors));
            MockConfig("reset=1"); MockConfig("fehler=getClassregEvents:abbruch");
            acc = Abruf("eltern", gut);
            Check("Klassenbuch ohne Antwort: beide Arten bleiben", Kinds(acc.Children[0].Classreg) == Kinds(gut.Children[0].Classreg) && Keys(acc.Children[0].Errors) == "classreg", Keys(acc.Children[0].Errors));
            MockConfig("reset=1"); MockConfig("fehler=classreg/absences:403");
            cd0 = Abruf("eltern", gut).Children[0];
            Check("Absage des Servers leert den Bereich wie bisher", Keys(cd0.Errors) == "absences" && Kinds(cd0.Classreg) == "entry,entry", Keys(cd0.Errors) + " " + Kinds(cd0.Classreg));

            // Mitteilungen
            MockConfig("reset=1"); MockConfig("messagesRest=403");
            acc = Abruf("max", null);
            Check("Mitteilungen gescheitert: Nachrichten des Tages kommen", acc.MessagesError == "Keine Berechtigung (von der Schule nicht freigegeben)." && Join(acc.Messages, delegate (MessageItem m) { return m.Kind; }) == "news", acc.MessagesError);
            MockConfig("reset=1"); MockConfig("news=404");
            acc = Abruf("max", null);
            Check("Nachrichten des Tages fehlen: kein Fehler", acc.MessagesError == "" && Join(acc.Messages, delegate (MessageItem m) { return m.Kind; }) == "message,message", acc.MessagesError);
            MockConfig("reset=1"); MockConfig("messagesRest=403&news=403");
            acc = Abruf("max", null);
            Check("beide Quellen gescheitert: Fehler, keine Einträge", acc.MessagesError.Length > 0 && acc.Messages.Count == 0, acc.MessagesError);
            MockConfig("reset=1");
            var gutMax = Abruf("max", null);
            MockConfig("fehler=" + RestPath + "messages:abbruch");
            acc = Abruf("max", gutMax);
            var kept = new List<string>(); foreach (var m in acc.Messages) if (m.Kind == "message") kept.Add(m.Subject);
            var before = new List<string>(); foreach (var m in gutMax.Messages) if (m.Kind == "message") before.Add(m.Subject);
            Check("Mitteilungen ohne Antwort: letzte bleiben, Nachrichten des Tages frisch",
                  acc.MessagesError.StartsWith("Keine Verbindung") && kept.Count > 0 && string.Join("|", kept.ToArray()) == string.Join("|", before.ToArray())
                  && Join(acc.Messages, delegate (MessageItem m) { return m.Kind; }).StartsWith("news"), acc.MessagesError);

            // leere Namen
            MockConfig("reset=1"); MockConfig("namenLeer=1");
            acc = Abruf("eltern", null);
            Check("leerer Name: „Kind“ mit Nummer", Join(acc.Children, delegate (ChildData c) { return c.Child.Name; }) == "Kind 1234,Kind 1235", "");
            Check("Vorname: leer, ein Wort, Leerzeichen am Rand", Views.FirstName("") == "" && Views.FirstName("Max Muster") == "Max" && Views.FirstName("  Max  ") == "Max", "");
            Views.Overview(new List<ChildData> { new ChildData(new Child(1, "")), new ChildData(new Child(2, "  ")) }, null, new List<MessageItem>(), new DateTime(2026, 12, 7, 8, 0, 0), 12);
            Check("Übersicht mit leerem Namen stürzt nicht ab", true, "");

            // Rückfälle
            foreach (int status in new[] { 400, 403, 404, 405 })
            {
                MockConfig("reset=1"); MockConfig("homeworkRest=" + status);
                cd0 = Abruf("max", null).Children[0];
                Check("Hausübungen: Rückfall bei " + status, cd0.Errors.Count == 0 && cd0.Homework.Count == 4 && PathCount("api/homeworks/lessons") > 0, Keys(cd0.Errors));
            }
            MockConfig("reset=1"); MockConfig("homeworkRest=500");
            cd0 = Abruf("max", null).Children[0];
            Check("Hausübungen: kein Rückfall bei 500", cd0.Errors.ContainsKey("homework") && cd0.Errors["homework"].StartsWith("HTTP-Fehler 500") && PathCount("api/homeworks/lessons") == 0, "");

            // Zeitraum bei -7004 und -8507
            MockConfig("reset=1"); MockConfig("fehler=getTimetable:rpc-7004:1");
            cd0 = Abruf("max", null).Children[0];
            Check("-7004: Zeitraum 13, dann 6", cd0.Lessons.Count > 0 && Spans() == "13,6", Spans());
            MockConfig("reset=1"); MockConfig("fehler=getTimetable:rpc-8507:2");
            cd0 = Abruf("max", null).Children[0];
            Check("-8507: Zeitraum 13, 6, dann 2", cd0.Lessons.Count > 0 && Spans() == "13,6,2", Spans());
            MockConfig("reset=1"); MockConfig("fehler=getTimetable:rpc-7004");
            cd0 = Abruf("max", null).Children[0];
            Check("-7004 immer: 13, 6, 2, 0, dann Ferien ohne Fehler", cd0.Lessons.Count == 0 && cd0.Errors.Count == 0 && Spans() == "13,6,2,0", Spans());

            // Klassenbuch ohne Element bei -32602, gelöschte Tests, Reihenfolge
            MockConfig("reset=1"); MockConfig("classregElement=0");
            cd0 = Abruf("max", null).Children[0];
            var elements = new List<string>(); foreach (var e in Calls("getClassregEvents")) elements.Add(Json.Bool(e, "element") ? "mit" : "ohne");
            int entries = 0; foreach (var c in cd0.Classreg) if (c.Kind == "entry") entries++;
            Check("getClassregEvents: -32602 mit Element, dann ohne", string.Join(",", elements.ToArray()) == "mit,ohne" && entries == 2 && cd0.Errors.Count == 0, string.Join(",", elements.ToArray()));
            MockConfig("reset=1"); MockConfig("examsDeleted=1");
            cd0 = Abruf("max", null).Children[0];
            bool geloescht = false; foreach (var x in cd0.Exams) if (x.Name == "Gelöscht") geloescht = true;
            Check("gelöschte Tests bleiben weg", cd0.Exams.Count == 2 && !geloescht, cd0.Exams.Count.ToString());
            MockConfig("reset=1");
            Abruf("max", null);
            int ixClass = -1, ixAbs = -1;
            for (int i = 0; i < trail.Count; i++)
            {
                if (ixClass < 0 && Json.Str(trail[i], "method") == "getClassregEvents") ixClass = i;
                if (ixAbs < 0 && Json.Str(trail[i], "path").EndsWith("absences/students", StringComparison.Ordinal)) ixAbs = i;
            }
            Check("Klassenbucheinträge vor den Abwesenheiten", ixClass >= 0 && ixAbs > ixClass, ixClass + " " + ixAbs);
        }
        finally { MockConfig("reset=1"); }
    }

    static string Spans()
    {
        var parts = new List<string>();
        foreach (var e in Calls("getTimetable")) parts.Add(Json.Int(e, "span").ToString());
        return string.Join(",", parts.ToArray());
    }
}
