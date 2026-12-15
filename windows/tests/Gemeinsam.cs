// Die gemeinsamen Testfälle in gemeinsam/faelle/ gegen die Windows-Umsetzung (wie linux/test_gemeinsam.py).
// Die Dateien erzeugt tools/gemeinsam.py aus der Python-Referenz; dieser Teil liest sie und rechnet nach. Ein leerer
// Abschnitt gilt als Fehler (sonst bliebe ein Test grün, der nichts prüft). Liest nur aus dem Repo, schreibt nirgends hin.
using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Reflection;
using System.Text;
using StundenplanWidget;

partial class T
{
    // ------------------------------------------------------------ Laden
    static object Faelle(string name)
    {
        string file = FindInRepo("gemeinsam/faelle/" + name);
        if (file == null) { Check("gemeinsam/faelle/" + name + " gefunden (STUNDENPLAN_REPO setzen)", false, ""); return null; }
        return Json.Parse(File.ReadAllText(file, Encoding.UTF8));
    }

    static IList Cases(object doc, string section, int atLeast)
    {
        var list = Json.Arr(Json.Get(Json.Obj(doc), section));
        Check("Abschnitt " + section + ": mindestens " + atLeast + " Fälle", list != null && list.Count >= atLeast, list == null ? "fehlt" : list.Count.ToString());
        return list ?? new ArrayList();
    }

    static DateTime IsoDay(string s) { return DateTime.ParseExact(s, "yyyy-MM-dd", CultureInfo.InvariantCulture); }
    static DateTime IsoTime(string s) { return DateTime.ParseExact(s, "yyyy-MM-dd'T'HH:mm", CultureInfo.InvariantCulture); }
    /// Zeitpunkt mit oder ohne Sekunden (die Fälle von next_change prüfen, dass Sekunden nicht zählen).
    static DateTime IsoTimeSec(string s)
    {
        return DateTime.ParseExact(s, new string[] { "yyyy-MM-dd'T'HH:mm", "yyyy-MM-dd'T'HH:mm:ss" }, CultureInfo.InvariantCulture, DateTimeStyles.None);
    }

    // ------------------------------------------------------------ JSON → Modell (fehlende Felder haben den Standardwert)
    static string CamelCase(string field) { return char.ToLowerInvariant(field[0]) + field.Substring(1); }

    static X Model<X>(object json) where X : new()
    {
        var d = Json.Obj(json);
        var o = new X();
        foreach (FieldInfo f in typeof(X).GetFields(BindingFlags.Public | BindingFlags.Instance))
        {
            object v = Json.Get(d, CamelCase(f.Name));
            if (v == null) continue;
            if (f.FieldType == typeof(int)) f.SetValue(o, Json.ToInt(v));
            else if (f.FieldType == typeof(string)) f.SetValue(o, Convert.ToString(v, CultureInfo.InvariantCulture));
            else if (f.FieldType == typeof(bool)) f.SetValue(o, v is bool && (bool)v);
            else if (f.FieldType == typeof(bool?)) f.SetValue(o, v is bool ? (object)(bool)v : null);
        }
        return o;
    }

    static List<X> Models<X>(object json) where X : new()
    {
        var list = new List<X>();
        var a = Json.Arr(json);
        if (a != null) foreach (object o in a) list.Add(Model<X>(o));
        return list;
    }

    static ChildData KidFrom(object json)
    {
        var d = Json.Obj(json);
        var cd = new ChildData(Model<Child>(Json.Get(d, "child")));
        cd.Lessons = Models<Lesson>(Json.Get(d, "lessons"));
        cd.Homework = Models<Homework>(Json.Get(d, "homework"));
        cd.Exams = Models<Exam>(Json.Get(d, "exams"));
        cd.Classreg = Models<ClassregItem>(Json.Get(d, "classreg"));
        return cd;
    }

    /// Ein Modell als Text, alle öffentlichen Felder in fester Reihenfolge – zum Vergleichen.
    static string Dump(object o)
    {
        if (o == null) return "null";
        var sb = new StringBuilder("{");
        foreach (FieldInfo f in o.GetType().GetFields(BindingFlags.Public | BindingFlags.Instance))
            sb.Append(f.Name).Append('=').Append(f.GetValue(o) ?? "null").Append(';');
        return sb.Append('}').ToString();
    }

    static string DumpAll<X>(IEnumerable<X> list)
    {
        var parts = new List<string>();
        foreach (X x in list) parts.Add(Dump(x));
        return string.Join("\n", parts.ToArray());
    }

    static bool SameList<X>(List<X> want, List<X> got, string name)
    {
        string a = DumpAll(want), b = DumpAll(got);
        if (a == b) return true;
        Console.WriteLine("  erwartet: " + a.Replace("\n", "\n            "));
        Console.WriteLine("  erhalten: " + b.Replace("\n", "\n            "));
        return false;
    }

    static Tone TokenTone(string token)
    {
        switch (token)
        {
            case "cancel": return Tone.Cancel;
            case "change": return Tone.Change;
            case "exam": return Tone.Exam;
            case "accent": return Tone.Accent;
        }
        return Tone.None;
    }

    // ------------------------------------------------------------ Regeln
    static void CommonRules()
    {
        var doc = Faelle("regeln.json");
        if (doc == null) return;
        foreach (object co in Cases(doc, "list_cut", 10))
        {
            var c = Json.Obj(co); var want = Json.Arr(Json.Get(c, "ergebnis"));
            int more; int shown = Views.ListCut(Json.Str(c, "bereich"), Json.Int(c, "anzahl"), out more);
            Check("list_cut " + Json.Str(c, "bereich") + " " + Json.Int(c, "anzahl"), shown == Json.ToInt(want[0]) && more == Json.ToInt(want[1]), shown + "," + more);
        }
        foreach (object co in Cases(doc, "more_text", 3))
        {
            var c = Json.Obj(co);
            Check("more_text " + Json.Int(c, "weitere"), Views.ListMoreText(Json.Int(c, "weitere")) == Json.Str(c, "ergebnis"), Views.ListMoreText(Json.Int(c, "weitere")));
        }
        foreach (object co in Cases(doc, "day_label", 10))
        {
            var c = Json.Obj(co);
            string got = Views.DayLabel(Json.Int(c, "datum"), IsoDay(Json.Str(c, "heute")));
            Check("day_label " + Json.Int(c, "datum") + " an " + Json.Str(c, "heute"), got == Json.Str(c, "ergebnis"), got);
        }
        foreach (object co in Cases(doc, "merge", 10))
        {
            var c = Json.Obj(co);
            var got = Timetable.Merge(Models<Lesson>(Json.Get(c, "eingabe")));
            Check("merge " + Json.Str(c, "name"), SameList(Models<Lesson>(Json.Get(c, "ergebnis")), got, ""), got.Count.ToString());
        }
        List<Lesson> webuntis = null;
        foreach (object co in Cases(doc, "pick_day", 15))
        {
            var c = Json.Obj(co);
            List<Lesson> lessons;
            if (Json.Str(c, "quelle") == "webuntis") { if (webuntis == null) webuntis = WebuntisLessons(); lessons = webuntis; }
            else lessons = Models<Lesson>(Json.Get(c, "stunden"));
            DayView v = Timetable.PickDay(lessons, IsoTime(Json.Str(c, "jetzt")));
            var want = Json.Obj(Json.Get(c, "ergebnis"));
            string name = "pick_day " + Json.Str(c, "name");
            if (want == null) { Check(name, !v.HasDay, v.Title); continue; }
            bool ok = v.HasDay && v.Date == IsoDay(Json.Str(want, "datum")) && v.IsToday == Json.Bool(want, "ist_heute")
                      && v.Title == Json.Str(want, "titel") && v.DateText == Json.Str(want, "datum_text");
            ok = ok && SameList(Models<Lesson>(Json.Get(want, "stunden")), v.Lessons, "");
            Check(name, ok, v.Title + " " + v.DateText + " n=" + v.Lessons.Count);
        }
        foreach (object co in Cases(doc, "homework_view", 3))
        {
            var c = Json.Obj(co);
            var got = Views.HomeworkView(Models<Homework>(Json.Get(c, "eingabe")), IsoDay(Json.Str(c, "heute")), Json.Bool(c, "ueberfaellig"));
            Check("homework_view " + Json.Str(c, "name"), SameList(Models<Homework>(Json.Get(c, "ergebnis")), got, ""), got.Count.ToString());
        }
        foreach (object co in Cases(doc, "homework_accent", 5))
        {
            var c = Json.Obj(co);
            string got = Views.HomeworkAccent(Model<Homework>(Json.Get(c, "hausuebung")), IsoDay(Json.Str(c, "heute")));
            string want = Json.Str(c, "ergebnis") == "cancel" ? "red" : Json.Str(c, "ergebnis") == "change" ? "orange" : "";
            Check("homework_accent " + Json.Str(c, "name"), got == want, got);
        }
        foreach (object co in Cases(doc, "compact_line", 20))
        {
            var c = Json.Obj(co);
            var o = Json.Obj(Json.Get(c, "ergebnis"));
            var want = new CompactLine();
            want.Period = Json.Str(o, "period"); want.Time = Json.Str(o, "time"); want.Subject = Json.Str(o, "subject");
            want.SubjectTone = TokenTone(Json.Str(o, "subject_accent")); want.Strike = Json.Bool(o, "strike");
            want.Room = Json.Str(o, "room"); want.RoomTone = TokenTone(Json.Str(o, "room_accent"));
            want.Pill = Json.Str(o, "pill"); want.PillTone = TokenTone(Json.Str(o, "pill_accent")); want.Bar = TokenTone(Json.Str(o, "bar"));
            want.Current = Json.Bool(o, "current"); want.Faded = Json.Bool(o, "faded");
            var got = Timetable.Compact(Model<Lesson>(Json.Get(c, "stunde")), IsoTime(Json.Str(c, "jetzt")), Json.Bool(c, "kurznamen"),
                                        !Json.Obj(c).ContainsKey("raster") || Json.Bool(c, "raster"));
            Check("compact_line " + Json.Str(c, "name"), want.Equals(got), want + " <> " + got);
        }
        foreach (object co in Cases(doc, "first_visible", 15))
        {
            var c = Json.Obj(co);
            var want = Json.Obj(Json.Get(c, "ergebnis"));
            var lessons = Models<Lesson>(Json.Get(c, "stunden"));
            DateTime at = IsoTime(Json.Str(c, "jetzt"));
            int focus = Timetable.LessonFocus(lessons, at), first = Timetable.FirstVisible(lessons, at, Json.Int(c, "kapazitaet"));
            Check("first_visible " + Json.Str(c, "name"), focus == Json.Int(want, "fokus") && first == Json.Int(want, "erste"), focus + "/" + first);
        }
        foreach (object co in Cases(doc, "kid_choice", 8))
        {
            var c = Json.Obj(co);
            var keys = new List<string>();
            foreach (object k in Json.Arr(Json.Get(c, "kinder"))) keys.Add(Convert.ToString(k, CultureInfo.InvariantCulture));
            var want = Json.Obj(Json.Get(c, "ergebnis"));
            string stored = Json.Obj(c).ContainsKey("gespeichert") ? Json.Str(c, "gespeichert") : null;
            if (stored == "alle") stored = "";   // „alle“ heißt hier ChildKey ""
            string wantKid = Json.Str(want, "kind") == "alle" ? "" : Json.Str(want, "kind");
            string got = Views.KidForWidget(keys, stored);
            Check("kid_choice " + Json.Str(c, "name"), Views.KidChoiceShown(keys) == Json.Bool(want, "auswahl") && got == wantKid, got);
        }
        foreach (object co in Cases(doc, "exams_view", 2))
        {
            var c = Json.Obj(co);
            var got = Views.ExamsView(Models<Exam>(Json.Get(c, "eingabe")), IsoDay(Json.Str(c, "heute")));
            Check("exams_view " + Json.Str(c, "name"), SameList(Models<Exam>(Json.Get(c, "ergebnis")), got, ""), got.Count.ToString());
        }
        foreach (object co in Cases(doc, "exams_week", 8))
        {
            var c = Json.Obj(co);
            int count;
            var next = Views.ExamsWeek(Models<Exam>(Json.Get(c, "eingabe")), IsoDay(Json.Str(c, "heute")), out count);
            var wantNext = Json.Get(c, "naechster");
            bool ok = count == Json.Int(c, "anzahl") && (wantNext == null ? next == null : next != null && Dump(Model<Exam>(wantNext)) == Dump(next));
            Check("exams_week " + Json.Str(c, "name"), ok, count.ToString());
        }
        foreach (object co in Cases(doc, "homework_soon", 10))
        {
            var c = Json.Obj(co);
            int untilFriday;
            var got = Views.HomeworkSoon(Models<Homework>(Json.Get(c, "eingabe")), IsoDay(Json.Str(c, "heute")), Json.Bool(c, "ueberfaellig"), out untilFriday);
            Check("homework_soon " + Json.Str(c, "name"), untilFriday == Json.Int(c, "bis_freitag") && SameList(Models<Homework>(Json.Get(c, "bis_morgen")), got, ""), got.Count + "/" + untilFriday);
        }
        foreach (object co in Cases(doc, "classreg_view", 4))
        {
            var c = Json.Obj(co);
            var got = Views.ClassregView(Models<ClassregItem>(Json.Get(c, "eingabe")), IsoDay(Json.Str(c, "heute")), Json.Int(c, "tage"), Json.Bool(c, "eintraege"));
            Check("classreg_view " + Json.Str(c, "name"), SameList(Models<ClassregItem>(Json.Get(c, "ergebnis")), got, ""), got.Count.ToString());
        }
        foreach (object co in Cases(doc, "messages_view", 3))
        {
            var c = Json.Obj(co);
            var got = Views.MessagesView(Models<MessageItem>(Json.Get(c, "eingabe")), IsoDay(Json.Str(c, "heute")), Json.Int(c, "tage"));
            Check("messages_view " + Json.Str(c, "name"), SameList(Models<MessageItem>(Json.Get(c, "ergebnis")), got, ""), got.Count.ToString());
        }
        foreach (object co in Cases(doc, "classreg_ausblenden", 5))
        {
            var c = Json.Obj(co);
            var got = Views.ClassregView(Models<ClassregItem>(Json.Get(c, "eingabe")), IsoDay(Json.Str(c, "heute")), Json.Int(c, "tage"), Json.Bool(c, "eintraege"), Json.Int(c, "ausblenden"));
            Check("classreg_ausblenden " + Json.Str(c, "name"), SameList(Models<ClassregItem>(Json.Get(c, "ergebnis")), got, ""), got.Count.ToString());
        }
        foreach (object co in Cases(doc, "messages_ausblenden", 4))
        {
            var c = Json.Obj(co);
            var got = Views.MessagesView(Models<MessageItem>(Json.Get(c, "eingabe")), IsoDay(Json.Str(c, "heute")), Json.Int(c, "tage"), Json.Int(c, "ausblenden"));
            Check("messages_ausblenden " + Json.Str(c, "name"), SameList(Models<MessageItem>(Json.Get(c, "ergebnis")), got, ""), got.Count.ToString());
        }
        foreach (object co in Cases(doc, "overview", 8))
        {
            var c = Json.Obj(co);
            var kids = new List<ChildData>();
            foreach (object k in Json.Arr(Json.Get(c, "kinder"))) kids.Add(KidFrom(k));
            int limit = Json.Obj(c).ContainsKey("limit") ? Json.Int(c, "limit") : 12;
            var got = Views.Overview(kids, null, Models<MessageItem>(Json.Get(c, "nachrichten")), IsoTime(Json.Str(c, "jetzt")), limit);
            var want = new List<OverviewItem>();
            foreach (object o in Json.Arr(Json.Get(c, "ergebnis")))
            {
                var x = Json.Obj(o);
                want.Add(new OverviewItem(Json.Int(x, "date"), Json.Int(x, "time"), Json.Int(x, "prio"), Json.Str(x, "kind"), Json.Str(x, "title"), Json.Str(x, "detail"), Json.Str(x, "child")));
            }
            Check("overview " + Json.Str(c, "name"), SameList(want, got, ""), got.Count.ToString());
        }
        NextRules(doc);
    }

    // ------------------------------------------------------------ Nächste Stunde und Stand
    static NextRow NextRowFrom(object json)
    {
        var d = Json.Obj(json);
        var r = new NextRow();
        r.Key = Json.Str(d, "key"); r.Label = Json.Str(d, "label"); r.Subject = Json.Str(d, "subject"); r.Teacher = Json.Str(d, "teacher");
        r.Room = Json.Str(d, "room"); r.RoomAccent = Json.Str(d, "room_accent"); r.Strike = Json.Bool(d, "strike");
        r.Sign = Json.Str(d, "sign"); r.Change = Json.Str(d, "change"); r.When = Json.Str(d, "when");
        r.Date = Json.Int(d, "date"); r.Start = Json.Int(d, "start"); r.End = Json.Int(d, "end");
        return r;
    }

    static string NextDump(NextView v)
    {
        var parts = new List<string>();
        foreach (var r in v.Rows) parts.Add(r.ToString());
        return v.State + "|" + v.Head + "|" + v.Stand + "|" + v.StandOld + "\n" + string.Join("\n", parts.ToArray());
    }

    /// next_lesson, next_change und stand_text: alle Fälle aus regeln.json (die Stunden stehen einmal in next_lesson_plaene).
    static void NextRules(object doc)
    {
        var plaene = new Dictionary<string, List<Lesson>>();
        foreach (object po in Cases(doc, "next_lesson_plaene", 10))
        {
            var p = Json.Obj(po);
            plaene[Json.Str(p, "name")] = Models<Lesson>(Json.Get(p, "stunden"));
        }
        foreach (object co in Cases(doc, "next_lesson", 40))
        {
            var c = Json.Obj(co);
            var want = Json.Obj(Json.Get(c, "ergebnis"));
            var wantView = new NextView();
            wantView.State = Json.Str(want, "state"); wantView.Head = Json.Str(want, "head"); wantView.Stand = Json.Str(want, "stand");
            wantView.StandOld = Json.Bool(want, "stand_old");
            var rows = Json.Arr(Json.Get(want, "rows"));
            if (rows != null) foreach (object r in rows) wantView.Rows.Add(NextRowFrom(r));
            DateTime? fetched = c.ContainsKey("abruf") ? (DateTime?)IsoTime(Json.Str(c, "abruf")) : null;
            var got = Views.NextLesson(plaene[Json.Str(c, "plan")], IsoTime(Json.Str(c, "jetzt")), Json.Bool(c, "kurznamen"), fetched);
            bool ok = NextDump(wantView) == NextDump(got);
            if (!ok) { Console.WriteLine("  erwartet: " + NextDump(wantView).Replace("\n", "\n            ")); Console.WriteLine("  erhalten: " + NextDump(got).Replace("\n", "\n            ")); }
            Check("next_lesson " + Json.Str(c, "name"), ok, got.State + " " + got.Head);
        }
        foreach (object co in Cases(doc, "next_change", 10))
        {
            var c = Json.Obj(co);
            DateTime got = Views.NextChange(plaene[Json.Str(c, "plan")], IsoTimeSec(Json.Str(c, "jetzt")));
            Check("next_change " + Json.Str(c, "name"), got.ToString("yyyy-MM-dd'T'HH:mm", CultureInfo.InvariantCulture) == Json.Str(c, "ergebnis"),
                  got.ToString("yyyy-MM-dd'T'HH:mm", CultureInfo.InvariantCulture));
        }
        foreach (object co in Cases(doc, "stand_text", 10))
        {
            var c = Json.Obj(co);
            var want = Json.Obj(Json.Get(c, "ergebnis"));
            DateTime? fetched = Json.Get(c, "abruf") == null ? null : (DateTime?)IsoTime(Json.Str(c, "abruf"));
            bool old;
            string text = Views.StandText(fetched, IsoTime(Json.Str(c, "jetzt")), out old);
            Check("stand_text " + Json.Str(c, "name"), text == Json.Str(want, "text") && old == Json.Bool(want, "ab_dem_vortag"), text + " " + old);
        }
    }

    /// Die Stunden aus den Rohantworten von WebUntis (Stundenplan und Zeitraster), wie sie der Abruf liest.
    static List<Lesson> WebuntisLessons()
    {
        var tt = Json.Arr(Json.Get(Json.Obj(Faelle("webuntis/timetable.json")), "result"));
        var tg = Json.Arr(Json.Get(Json.Obj(Faelle("webuntis/timegrid.json")), "result"));
        var lessons = new List<Lesson>();
        foreach (object o in tt) lessons.Add(Parse.Lesson(Json.Obj(o)));
        var grid = new List<TimeUnit>();
        foreach (object dObj in tg)
        {
            var d = Json.Obj(dObj);
            foreach (object uObj in Json.Arr(Json.Get(d, "timeUnits")))
            {
                var u = Json.Obj(uObj);
                var t = new TimeUnit();
                t.Day = Json.Int(d, "day"); t.Name = Json.Str(u, "name"); t.Start = Json.Int(u, "startTime"); t.End = Json.Int(u, "endTime");
                grid.Add(t);
            }
        }
        Timetable.ApplyTimegrid(lessons, grid);
        return lessons;
    }

    // ------------------------------------------------------------ Auslesen
    static void CommonParsing()
    {
        var doc = Faelle("auslesen.json");
        if (doc == null) return;
        foreach (object co in Cases(doc, "parse_date", 30))
        {
            var c = Json.Obj(co); object input = Json.Get(c, "eingabe");
            Check("parse_date " + Describe(input), Parse.Date(input) == Json.Int(c, "ergebnis"), Parse.Date(input).ToString());
        }
        foreach (object co in Cases(doc, "parse_time", 20))
        {
            var c = Json.Obj(co); object input = Json.Get(c, "eingabe");
            Check("parse_time " + Describe(input), Parse.Time(input) == Json.Int(c, "ergebnis"), Parse.Time(input).ToString());
        }
        foreach (object co in Cases(doc, "strip_html", 10))
        {
            var c = Json.Obj(co); string input = Json.Str(c, "eingabe"), got = Parse.StripHtml(input);
            Check("strip_html " + Describe(input), got == Json.Str(c, "ergebnis"), got);
        }
        foreach (object co in Cases(doc, "parse_lesson", 15))
        {
            var c = Json.Obj(co);
            var got = Parse.Lesson(Json.Obj(Json.Get(c, "eingabe")));
            var want = Json.Get(c, "ergebnis") == null ? null : Model<Lesson>(Json.Get(c, "ergebnis"));
            Check("parse_lesson " + Json.Str(c, "name"), Dump(want) == Dump(got), Dump(got) + " / " + Dump(want));
        }
        foreach (object co in Cases(doc, "parse_homework", 10))
        {
            var c = Json.Obj(co);
            var got = Parse.Homework(Json.Obj(Json.Get(c, "eingabe")));
            var want = Json.Get(c, "ergebnis") == null ? null : Model<Homework>(Json.Get(c, "ergebnis"));
            Check("parse_homework " + Json.Str(c, "name"), Dump(want) == Dump(got), Dump(got) + " / " + Dump(want));
        }
        foreach (object co in Cases(doc, "parse_exam_rest", 5))
        {
            var c = Json.Obj(co);
            var got = Parse.ExamRest(Json.Obj(Json.Get(c, "eingabe")));
            var want = Json.Get(c, "ergebnis") == null ? null : Model<Exam>(Json.Get(c, "ergebnis"));
            Check("parse_exam_rest " + Json.Str(c, "name"), Dump(want) == Dump(got), Dump(got) + " / " + Dump(want));
        }
        foreach (object co in Cases(doc, "parse_exam_legacy", 4))
        {
            var c = Json.Obj(co);
            var got = Parse.ExamLegacy(Json.Obj(Json.Get(c, "eingabe")));
            var want = Json.Get(c, "ergebnis") == null ? null : Model<Exam>(Json.Get(c, "ergebnis"));
            Check("parse_exam_legacy " + Json.Str(c, "name"), Dump(want) == Dump(got), Dump(got) + " / " + Dump(want));
        }
        foreach (object co in Cases(doc, "parse_absence", 8))
        {
            var c = Json.Obj(co);
            var got = Parse.Absence(Json.Obj(Json.Get(c, "eingabe")));
            var want = Json.Get(c, "ergebnis") == null ? null : Model<ClassregItem>(Json.Get(c, "ergebnis"));
            Check("parse_absence " + Json.Str(c, "name"), Dump(want) == Dump(got), Dump(got) + " / " + Dump(want));
        }
        var cases = Cases(doc, "webuntis_stunden", 1);
        if (cases.Count > 0)
        {
            var want = Models<Lesson>(Json.Get(Json.Obj(cases[0]), "ergebnis"));
            var got = WebuntisLessons();
            Check("Stunden aus den Rohantworten von WebUntis", want.Count > 10 && SameList(want, got, ""), got.Count + " Stunden");
        }
    }

    static string Describe(object v)
    {
        if (v == null) return "null";
        string s = Convert.ToString(v, CultureInfo.InvariantCulture);
        return (v is string ? "\"" + s + "\"" : v.GetType().Name + " " + s);
    }

    // ------------------------------------------------------------ Feste
    static void CommonFestivals()
    {
        var doc = Faelle("feste.json");
        if (doc == null) return;
        var years = Cases(doc, "kalender", 13);
        for (int i = 0; i < years.Count; i++)
        {
            var k = Json.Obj(years[i]); int y = Json.Int(k, "jahr");
            Check("kalender: Jahr " + (2023 + i), y == 2023 + i, y.ToString());
            var advent = new List<string>();
            for (int n = 1; n <= 4; n++) advent.Add(Iso(Feste.AdventSunday(y, n)));
            Check("Advent " + y, string.Join(",", advent.ToArray()) == JoinJson(Json.Get(k, "advent")), string.Join(",", advent.ToArray()));
            Check("Chanukka " + y, Iso(Feste.HanukkahFirstDay(y)) == Json.Str(k, "chanukka_erster_tag"), Iso(Feste.HanukkahFirstDay(y)));
            var ram = new List<string>();
            foreach (var r in Feste.RamadanRanges(y, 0)) ram.Add(Iso(r[0]) + ".." + Iso(r[1]));
            var wantRam = new List<string>();
            foreach (object r in Json.Arr(Json.Get(k, "ramadan"))) wantRam.Add(Json.Arr(r)[0] + ".." + Json.Arr(r)[1]);
            Check("Ramadan " + y, string.Join(",", ram.ToArray()) == string.Join(",", wantRam.ToArray()), string.Join(",", ram.ToArray()));
            var eid = new List<string>();
            foreach (var d in Feste.EidAlFitrDays(y, 0)) eid.Add(Iso(d));
            Check("Zuckerfest " + y, string.Join(",", eid.ToArray()) == JoinJson(Json.Get(k, "zuckerfest_erster_tag")), string.Join(",", eid.ToArray()));
        }
        foreach (object co in Cases(doc, "geburtstage", 10))
        {
            var c = Json.Obj(co); DateTime day = IsoDay(Json.Str(c, "tag"));
            var kids = Birthdays(Json.Get(c, "kinder"));
            var got = new List<string>();
            foreach (string name in Feste.BirthdayToday(kids, day))
            {
                string date = null;
                foreach (var kv in kids) if (kv.Key == name) date = kv.Value;
                int dd, mm, yy; Feste.ParseBirthday(date, out dd, out mm, out yy);
                got.Add(name + ":" + (yy > 0 ? day.Year - yy : 0));
            }
            var want = new List<string>();
            foreach (object r in Json.Arr(Json.Get(c, "ergebnis"))) want.Add(Json.Arr(r)[0] + ":" + Json.ToInt(Json.Arr(r)[1]));
            Check("Geburtstage " + Json.Str(c, "tag") + " " + Describe(JoinJson(Json.Get(c, "kinder"))), string.Join(",", got.ToArray()) == string.Join(",", want.ToArray()), string.Join(",", got.ToArray()));
        }
        foreach (object co in Cases(doc, "design_am_geburtstag", 6))
        {
            var c = Json.Obj(co);
            var t = Feste.ThemeFor(IsoDay(Json.Str(c, "tag")).AddHours(12), new ThemeSettings("saisonal", Json.Str(c, "fest")), Birthdays(Json.Get(c, "kinder")));
            var want = Json.Arr(Json.Get(c, "ergebnis"));
            Check("Design am Geburtstag " + Json.Str(c, "tag") + " " + Json.Str(c, "fest"), t.Key == (string)want[0] && t.Ornament == (string)want[1], t.Key + " " + t.Ornament);
        }
        var runs = Cases(doc, "verlaeufe", 9);
        foreach (object vo in runs)
        {
            var v = Json.Obj(vo);
            var settings = new ThemeSettings(Json.Str(v, "design"), Json.Str(v, "fest"));
            settings.IslamicOffset = Json.Int(v, "versatz");
            int hour = int.Parse(Json.Str(v, "uhrzeit").Substring(0, 2), CultureInfo.InvariantCulture);
            DateTime expected = new DateTime(2023, 1, 1);
            string bad = "";
            foreach (object zo in Json.Arr(Json.Get(v, "zeitraeume")))
            {
                var z = Json.Arr(zo);
                DateTime from = IsoDay((string)z[0]), to = IsoDay((string)z[1]);
                if (from != expected) { bad = "Lücke oder Überlappung bei " + Iso(from); break; }
                for (DateTime d = from; d <= to && bad.Length == 0; d = d.AddDays(1))
                {
                    var t = Feste.ThemeFor(d.AddHours(hour), settings, null);
                    if (t.Key != (string)z[2] || t.Ornament != (string)z[3]) bad = Iso(d) + ": " + t.Key + "/" + t.Ornament + " statt " + z[2] + "/" + z[3];
                }
                expected = to.AddDays(1);
                if (bad.Length > 0) break;
            }
            if (bad.Length == 0 && expected != new DateTime(2036, 1, 1)) bad = "die Zeiträume enden nicht am 31.12.2035";
            Check("Verlauf " + Json.Str(v, "name") + " (2023 bis 2035 Tag für Tag)", bad.Length == 0, bad);
        }
    }

    static string JoinJson(object list)
    {
        var parts = new List<string>();
        var a = Json.Arr(list);
        if (a != null) foreach (object o in a) parts.Add(o is IList ? JoinJson(o) : Convert.ToString(o, CultureInfo.InvariantCulture));
        return string.Join(",", parts.ToArray());
    }

    static List<KeyValuePair<string, string>> Birthdays(object kids)
    {
        var list = new List<KeyValuePair<string, string>>();
        foreach (object k in Json.Arr(kids)) list.Add(new KeyValuePair<string, string>((string)Json.Arr(k)[0], (string)Json.Arr(k)[1]));
        return list;
    }

    // ------------------------------------------------------------ fiktive Daten
    static IDictionary<string, object> fiktivDoc;

    /// gemeinsam/fiktiv.json (Namen, Server und Geburtstage des Mocks; nur fiktive Werte, SI-7).
    static IDictionary<string, object> Fiktiv()
    {
        if (fiktivDoc != null) return fiktivDoc;
        string file = FindInRepo("gemeinsam/fiktiv.json");
        if (file == null) { Check("gemeinsam/fiktiv.json gefunden (STUNDENPLAN_REPO setzen)", false, ""); return new Dictionary<string, object>(); }
        fiktivDoc = Json.Obj(Json.Parse(File.ReadAllText(file, Encoding.UTF8)));
        return fiktivDoc;
    }

    /// Geburtstag eines Schülers oder Elternkontos aus fiktiv.json als TT<sep>MM<sep>JJJJ.
    static string FiktivBirth(int id, string sep)
    {
        var f = Fiktiv();
        foreach (string group in new string[] { "schueler", "eltern" })
        {
            var entry = Json.Obj(Json.Get(Json.Obj(Json.Get(f, group)), id.ToString(CultureInfo.InvariantCulture)));
            if (entry == null) continue;
            string[] p = Json.Str(entry, "geburtstag").Split('-');
            if (p.Length == 3) return p[2] + sep + p[1] + sep + p[0];
        }
        Check("Geburtstag " + id + " aus fiktiv.json gelesen", false, "");
        return "";
    }

    static string FiktivLeapBirth()
    {
        string[] p = Json.Str(Fiktiv(), "geburtstag_schalttag").Split('-');
        return p.Length == 3 ? p[2] + "." + p[1] + "." + p[0] : "";
    }

    static string FiktivText(string key) { return Json.Str(Fiktiv(), key); }

    static string Server { get { return FiktivText("server"); } }

    /// Die Lehrernamen aus fiktiv.json, als Testwerte statt erfundener Namen (SI-7).
    static List<object> FiktivTeachers()
    {
        var names = new List<object>();
        var teachers = Json.Obj(Json.Get(Fiktiv(), "lehrer"));
        if (teachers != null) foreach (var kv in teachers) names.Add(kv.Value);
        return names;
    }
}
