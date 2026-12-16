// Tageslogik, Listen und Sammelwidget (gegen den Mock und mit festen Daten)
using System;
using System.Collections.Generic;
using System.IO;
using System.Net;
using System.Text;
using System.Threading;
using StundenplanWidget;

partial class T
{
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
        string school = FiktivText("schule_mit_bindestrich");
        string u1 = "https://" + Server + "/WebUntis/?school=" + school.Replace(" ", "+").Replace("-", "%2D") + "#/basic/login";   // wie ein Browser Leerzeichen und Strich schreibt
        Check("SchoolFromUrl", UntisClient.SchoolFromUrl(u1) == school, UntisClient.SchoolFromUrl(u1));
        Check("NormalizeServer URL", UntisClient.NormalizeServer("https://" + Server + "/WebUntis/?school=x#/a") == "https://" + Server, UntisClient.NormalizeServer("https://" + Server + "/WebUntis/?school=x#/a"));
    }

    // ------------------------------------------------------------ Parser: Windows-eigene Hilfen (alles andere: Gemeinsame Fälle)
    /// Json.Parse und Json.Write: die Formen, auf die sich die Aufrufer verlassen (Zahlen, Listen, Objekte, Rundlauf).
    static void JsonForms()
    {
        var o = Json.Obj(Json.Parse("{\"a\":1,\"b\":-0,\"c\":9999999999,\"d\":1.50,\"e\":1e5,\"f\":[1,\"x\",null,true],\"g\":{\"h\":\"\\/Date(1)\\/\"},\"a\":2}"));
        Check("Json: ganze Zahl ist int (letzter doppelter Schlüssel gewinnt)", o["a"] is int && (int)o["a"] == 2, "" + o["a"]);
        Check("Json: -0 ist int 0", o["b"] is int && (int)o["b"] == 0, o["b"].GetType().Name);
        Check("Json: größer als int ist long", o["c"] is long && (long)o["c"] == 9999999999L, o["c"].GetType().Name);
        Check("Json: Dezimalzahl ist decimal", o["d"] is decimal && (decimal)o["d"] == 1.5m, o["d"].GetType().Name);
        Check("Json: Exponent ist double", o["e"] is double && (double)o["e"] == 100000d, o["e"].GetType().Name);
        var l = o["f"] as object[];
        Check("Json: Liste ist object[]", l != null && l.Length == 4 && (int)l[0] == 1 && (string)l[1] == "x" && l[2] == null && (bool)l[3], "");
        Check("Json: Text bleibt Text (kein Datum)", (string)Json.Obj(o["g"])["h"] == "/Date(1)/", "" + Json.Obj(o["g"])["h"]);
        string tief = new string('[', 300) + new string(']', 300);
        bool abgelehnt = false;
        try { Json.Parse(tief); } catch (FormatException) { abgelehnt = true; }
        Check("Json: zu tiefe Schachtelung wird abgelehnt", abgelehnt, "");
        abgelehnt = false;
        try { Json.Parse("{\"a\":"); } catch (FormatException) { abgelehnt = true; }
        Check("Json: ungültig wirft FormatException", abgelehnt, "");
        string s = Json.Write(Json.Parse("{\"t\":\"a\\\"b\\n\\u00e4\",\"n\":[1,2.5,null,false]}"));
        var r = Json.Obj(Json.Parse(s));
        Check("Json: schreiben und wieder lesen", (string)r["t"] == "a\"b\n\u00e4" && ((object[])r["n"]).Length == 4, s);
    }

    static void Parsing()
    {
        Check("Cut", Views.Cut("abcdefgh", 5) == "abcd…" && Views.Cut("a\nb", 5) == "a b", Views.Cut("abcdefgh", 5));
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
        // Klassenbucheinträge und Abwesenheiten getrennt (Daten wie der Mock)
        var max = new List<ClassregItem> { CR("absence", 20261202, 800, 1310, "Krankheit", "offen", false),
                                           CR("late", 20261125, 800, 845, "Verspätung", "entschuldigt", true) };
        var e = CR("entry", 20261205, 0, 0, "Hausübung vergessen", "", null); e.Subject = "Deutsch"; max.Add(e);
        var entries = Views.ClassregRows(max, today, 12);
        Check("Klassenbucheinträge: nur Einträge", Join(entries, delegate (ListRow r) { return r.Title; }) == "Hausübung vergessen" && entries[0].Right == "Deutsch"
              && entries[0].Accent == "", Join(entries, delegate (ListRow r) { return r.Title; }));
        var abs = Views.AbsenceRows(max, today, 12, 0);   // 0 = nie ausblenden
        var recent = Views.AbsenceRows(max, today, 12);
        Check("Abwesenheiten: entschuldigte nach 7 Tagen ausgeblendet (Vorgabe), offene bleiben",
              Join(recent, delegate (ListRow r) { return r.Title; }) == "Abwesend: Krankheit"
              && Views.AbsenceRows(max, today, 12, 14).Count == 2, Join(recent, delegate (ListRow r) { return r.Title; }));
        Check("Abwesenheiten: Abwesend, Verspätung", Join(abs, delegate (ListRow r) { return r.Title; }) == "Abwesend: Krankheit,Verspätung", Join(abs, delegate (ListRow r) { return r.Title; }));
        Check("Abwesenheiten: offen in Rot", abs[0].Right == "offen" && abs[0].Accent == "red" && abs[0].RightMarked && abs[0].Detail == "08:00–13:10"
              && abs[1].Accent == "" && abs[1].Right == "entschuldigt", abs[0].Right + " " + abs[0].Accent + " " + abs[0].Detail);
        Check("Abwesenheiten: keine bei nur Einträgen", Views.AbsenceRows(new List<ClassregItem> { e }, today, 12).Count == 0, "");
        Check("Bereichstitel wie in WebUntis", Views.SectionTitle("classreg") == "Klassenbucheinträge" && Views.SectionTitle("absences") == "Abwesenheiten"
              && Views.SectionTitle("messages") == "Mitteilungen", Views.SectionTitle("classreg"));
        Check("Widget-Arten", string.Join(",", Config.Kinds) == "timetable,next,homework,exams,classreg,absences,messages,all,overview"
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
        var after7 = Views.MessageRows(msgs, nov30, 12, 7);
        Check("Mitteilungen: gelesene nach 7 Tagen ausgeblendet, ungelesene bleiben",
              Join(after7, delegate (ListRow r) { return r.Title; }) == "Schulfrei,Elternabend,Alt, ungelesen", Join(after7, delegate (ListRow r) { return r.Title; }));
        Check("Mitteilungen: Vorgabe 14 Tage, 0 = nie wie bisher", Views.HideReadDays == 14 && Views.MessageRows(msgs, nov30, 12, 0).Count == 4, "");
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

    // ------------------------------------------------------------ Sammelwidget: Bereiche
    static void CombinedSections()
    {
        Check("alle Bereiche ohne Auswahl", string.Join(",", Views.ShownSections(new List<string>()).ToArray()) == "timetable,homework,exams,classreg,absences,messages"
              && Views.ShownSections(null).Count == 6, string.Join(",", Views.ShownSections(new List<string>()).ToArray()));
        var chosen = new List<string> { "messages", "absences", "classreg", "quatsch" };
        Check("gewählte Bereiche in fester Reihenfolge", string.Join(",", Views.ShownSections(chosen).ToArray()) == "classreg,absences,messages",
              string.Join(",", Views.ShownSections(chosen).ToArray()));
        Check("nur Unbekanntes = alle", Views.ShownSections(new List<string> { "quatsch" }).Count == 6, "");
        var t = Views.ToggleSection(new List<string>(), "timetable");
        Check("Bereich abwählen", string.Join(",", t.ToArray()) == "homework,exams,classreg,absences,messages", string.Join(",", t.ToArray()));
        Check("alle wieder gewählt = leer", Views.ToggleSection(t, "timetable").Count == 0, string.Join(",", Views.ToggleSection(t, "timetable").ToArray()));
        var last = Views.ToggleSection(new List<string> { "messages" }, "messages");
        Check("mindestens ein Bereich bleibt", string.Join(",", last.ToArray()) == "messages", string.Join(",", last.ToArray()));
        Check("Bereich dazu", string.Join(",", Views.ToggleSection(new List<string> { "messages" }, "homework").ToArray()) == "homework,messages", "");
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
    }
}
