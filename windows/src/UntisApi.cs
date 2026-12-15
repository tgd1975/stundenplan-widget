// Stundenplan-Widget für Windows – WebUntis-Aufrufe der Bereiche (Kinder, Stundenplan, Hausübungen, Tests, Klassenbuch,
// Abwesenheiten, Mitteilungen, Schulsuche). Dieselbe Klasse wie in UntisSession.cs; Regeln und Rückfälle: docs/DESIGN.md.
using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Net;
using System.Text;
using System.Text.RegularExpressions;

namespace StundenplanWidget
{
    public partial class UntisClient
    {
        // ------------------------------------------------------------ Kinder
        /// Schülerkonto: das Kind selbst. Eltern-Konto: alle verknüpften Kinder. Kein Weg ist Pflicht: fehlt einer (403,
        /// 404, unerwartete Antwort), gilt der nächste. Kein Netz, 5xx und ein Fehler der Anmeldung dagegen sind ein
        /// Fehler des Zugangs – sonst wäre die Kinderliste leer und der Zwischenspeicher überschrieben (RFB-2).
        public List<Child> Children()
        {
            var kids = new List<Child>();
            try
            {
                var menu = Json.Obj(Rest("GET", "api/rest/view/v1/timetable/menu", null, null));
                var deps = Json.Arr(Json.Get(menu, "dependents"));
                if (deps != null)
                    foreach (object o in deps)
                    {
                        var dep = Json.Obj(o);
                        var r = Json.Obj(Json.Get(dep, "resource"));
                        if (Json.Str(dep, "type").ToUpperInvariant() == "STUDENT" && Json.Truthy(Json.Get(r, "id")))
                            kids.Add(new Child(Json.Int(r, "id"), KidName(Json.NameOf(r, "displayName", "longName", "shortName"), Json.Int(r, "id"))));
                    }
                var mine = Json.Obj(Json.Get(menu, "myTimetable"));
                var mr = Json.Obj(Json.Get(mine, "resource"));
                if (kids.Count == 0 && Json.Str(mine, "type").ToUpperInvariant() == "STUDENT" && Json.Truthy(Json.Get(mr, "id")))
                    kids.Add(new Child(Json.Int(mr, "id"), KidName(Json.NameOf(mr, "displayName", "longName", "shortName"), Json.Int(mr, "id"))));
            }
            catch (UntisException ex) { if (ex.Code == 401) ex.Account = true; if (ex.Connection || ex.Account) throw; }
            catch (Exception) { kids.Clear(); }   // unerwartete Antwort: der nächste Weg
            if (kids.Count == 0)
            {
                try
                {
                    var students = Json.Arr(Json.Get(Json.Obj(Json.Get(App(), "user")), "students"));
                    if (students != null)
                        foreach (object o in students)
                        {
                            var s = Json.Obj(o);
                            object sid = Json.Get(s, "id");
                            if (!Json.Truthy(sid)) sid = Json.Get(s, "personId");
                            if (!Json.Truthy(sid)) sid = Json.Get(s, "studentId");
                            if (!Json.Truthy(sid)) continue;
                            string name = Json.NameOf(s, "displayName", "name", "longName");
                            kids.Add(new Child(Json.ToInt(sid), KidName(name, Json.ToInt(sid))));
                        }
                }
                catch (UntisException ex) { if (ex.Code == 401) ex.Account = true; if (ex.Connection || ex.Account) throw; }
                catch (Exception) { kids.Clear(); }
            }
            if (kids.Count == 0 && PersonType == 5)
            {
                string name = "";
                try { name = Json.NameOf(Json.Get(Json.Obj(Json.Get(App(), "user")), "person"), "displayName"); }
                catch (UntisException ex) { if (ex.Code == 401) ex.Account = true; if (ex.Connection || ex.Account) throw; }
                catch (Exception) { name = ""; }
                kids.Add(new Child(PersonId, name.Length > 0 ? name : user));
            }
            return kids;
        }

        /// Hat WebUntis keinen Namen geliefert: „Kind“ und die Nummer (RFB-5).
        static string KidName(string name, int id) { return name.Length > 0 ? name : Texte.KindNameVorgabe(id.ToString()); }

        // ------------------------------------------------------------ Stundenplan
        public List<TimeUnit> GetTimegrid()
        {
            var list = new List<TimeUnit>();
            var days = Json.Arr(Rpc("getTimegridUnits", null));
            if (days == null) return list;
            foreach (object dObj in days)
            {
                var d = Json.Obj(dObj);
                var units = Json.Arr(Json.Get(d, "timeUnits"));
                if (units == null) continue;
                foreach (object uObj in units)
                {
                    var u = Json.Obj(uObj);
                    var t = new TimeUnit();
                    t.Day = Json.Int(d, "day"); t.Name = Json.Str(u, "name");
                    t.Start = Json.Int(u, "startTime"); t.End = Json.Int(u, "endTime");
                    list.Add(t);
                }
            }
            return list;
        }

        /// Sucht eine Klasse über ihren Kurznamen (z. B. "8b"). Liefert die ID.
        public int FindClassId(string name)
        {
            var arr = Json.Arr(Rpc("getKlassen", null));
            if (arr != null)
                foreach (object o in arr)
                {
                    var k = Json.Obj(o);
                    if (string.Equals(Json.Str(k, "name").Trim(), name.Trim(), StringComparison.OrdinalIgnoreCase))
                        return Json.Int(k, "id");
                }
            throw new UntisException(0, Texte.FehlerKlasseNichtGefunden(name), Texte.FehlerKlasseNichtGefundenKurz);
        }

        public List<Lesson> GetTimetable(int elementId, int elementType, DateTime from, DateTime to)
        {
            var el = new Dictionary<string, object>();
            el["id"] = elementId; el["type"] = elementType;
            var fields = new string[] { "id", "name", "longname" };
            var o = new Dictionary<string, object>();
            o["element"] = el;
            o["startDate"] = ToUntisDate(from);
            o["endDate"] = ToUntisDate(to);
            o["showInfo"] = true; o["showSubstText"] = true; o["showLsText"] = true; o["showBooking"] = true;
            o["showStudentgroup"] = true;
            o["klasseFields"] = fields; o["roomFields"] = fields; o["subjectFields"] = fields; o["teacherFields"] = fields;
            var p = new Dictionary<string, object>();
            p["options"] = o;
            object res = Rpc("getTimetable", p);
            ExpectList(res);
            var arr = Json.Arr(res);
            var list = new List<Lesson>();
            if (arr == null) return list;
            foreach (object item in arr)
            {
                var l = Parse.Lesson(Json.Obj(item));
                if (l != null) list.Add(l);
            }
            return list;
        }

        /// Holt heute + die nächsten Tage. Liegt das Ende außerhalb des Schuljahres,
        /// wird der Zeitraum schrittweise verkleinert.
        public List<Lesson> GetUpcoming(int elementId, int elementType, DateTime today)
        {
            int[] spans = { TimetableDays, 6, 2, 0 };
            foreach (int span in spans)
            {
                try { return GetTimetable(elementId, elementType, today, today.AddDays(span)); }
                catch (UntisException ex)
                {
                    if (ex.Code != -7004 && ex.Code != -8507) throw;
                }
            }
            return new List<Lesson>();   // heute außerhalb des Schuljahres (Ferien)
        }

        static bool IsClientError(int code) { return code == 400 || code == 403 || code == 404 || code == 405; }

        // ------------------------------------------------------------ Hausübungen
        public List<Homework> GetHomework(Child child, DateTime today)
        {
            DateTime start = today.AddDays(HomeworkFrom), end = today.AddDays(HomeworkTo);
            var list = new List<Homework>();
            try
            {
                var range = new Dictionary<string, object>();
                range["start"] = Iso(start); range["end"] = Iso(end);
                var body = new Dictionary<string, object>();
                body["classId"] = child.ClassId != 0 ? (object)child.ClassId : null;
                body["teacherId"] = null; body["subjectId"] = null;
                body["dateRange"] = range; body["dateRangeType"] = "WEEK";
                object raw = Rest("POST", "api/rest/view/v1/classreg/homework/list", null, body);
                ExpectObject(raw);
                var res = Json.Obj(raw);
                var arr = Json.Arr(Json.Get(res, "homeworkList"));
                if (arr != null) foreach (object x in arr) { var h = Parse.Homework(Json.Obj(x)); if (h != null) list.Add(h); }
                return list;
            }
            catch (UntisException ex)
            {
                if (!IsClientError(ex.Code)) throw;
            }
            var data = Legacy("api/homeworks/lessons", "startDate", ToUntisDate(start), "endDate", ToUntisDate(end));
            var subjects = new Dictionary<string, string>();
            var lessons = Json.Arr(Json.Get(data, "lessons"));
            if (lessons != null)
                foreach (object o in lessons)
                {
                    var l = Json.Obj(o);
                    if (l != null) subjects[Json.Str(l, "id")] = Json.NameOf(l, "subject", "name");
                }
            var hws = Json.Arr(Json.Get(data, "homeworks"));
            if (hws != null)
                foreach (object o in hws)
                {
                    var x = Json.Obj(o);
                    var h = Parse.Homework(x);
                    if (h == null) continue;
                    string s;
                    if (h.Subject.Length == 0 && subjects.TryGetValue(Json.Str(x, "lessonId"), out s)) h.Subject = s;
                    list.Add(h);
                }
            return list;
        }

        // ------------------------------------------------------------ Tests
        static List<int> Ids(object arr)
        {
            var ids = new List<int>();
            var a = Json.Arr(arr);
            if (a != null) foreach (object o in a) { var d = Json.Obj(o); if (d != null) ids.Add(Json.Int(d, "id")); }
            return ids;
        }

        public List<Exam> GetExams(Child child, DateTime today)
        {
            DateTime start = today, end = today.AddDays(ExamsTo);
            var list = new List<Exam>();
            try
            {
                object raw = Rest("GET", "api/rest/view/v1/exams",
                    new object[] { "start", Iso(start), "end", Iso(end), "withDeleted", "false" }, null);
                ExpectObject(raw);
                var res = Json.Obj(raw);
                var arr = Json.Arr(Json.Get(res, "exams"));
                if (arr != null)
                    foreach (object o in arr)
                    {
                        var x = Json.Obj(o);
                        if (x == null || Json.Truthy(Json.Get(x, "deleted"))) continue;
                        var ids = Ids(Json.Get(x, "students"));
                        var classes = Ids(Json.Get(x, "classes"));
                        if (ids.Count > 0 && !ids.Contains(child.Id)) continue;
                        if (ids.Count == 0 && classes.Count > 0 && child.ClassId != 0 && !classes.Contains(child.ClassId)) continue;
                        list.Add(Parse.ExamRest(x));
                    }
                return list;
            }
            catch (UntisException ex)
            {
                if (!IsClientError(ex.Code)) throw;
            }
            var data = Legacy("api/exams", "startDate", ToUntisDate(start), "endDate", ToUntisDate(end),
                              "klasseId", child.ClassId != 0 ? child.ClassId : -1, "withGrades", "false");
            var exams = Json.Arr(Json.Get(data, "exams"));
            if (exams != null)
                foreach (object o in exams)
                {
                    var x = Json.Obj(o);
                    if (x == null) continue;
                    var ids = Ids(Json.Get(x, "assignedStudents"));
                    if (ids.Count > 0 && !ids.Contains(child.Id)) continue;
                    list.Add(Parse.ExamLegacy(x));
                }
            return list;
        }

        // ------------------------------------------------------------ Abwesenheiten, Klassenbucheinträge
        /// Abwesenheiten und Verspätungen (eigener Bereich "absences").
        public List<ClassregItem> GetAbsences(Child child, DateTime today)
        {
            DateTime start = today.AddDays(ClassregFrom);
            var list = new List<ClassregItem>();
            var data = Legacy("api/classreg/absences/students", "startDate", ToUntisDate(start), "endDate", ToUntisDate(today),
                              "studentId", child.Id, "excuseStatusId", -1);
            var arr = Json.Arr(Json.Get(data, "absences"));
            if (arr != null) foreach (object o in arr) { var a = Parse.Absence(Json.Obj(o)); if (a != null) list.Add(a); }
            return list;
        }

        /// Klassenbucheinträge (Bereich "classreg"): zuerst der Web-Abruf der Weboberfläche; scheitert er mit 400, 403,
        /// 404 oder 405, der JSON-RPC-Rückfall getClassregEvents. „Nicht freigegeben“ nur, wenn auch der -32601 meldet.
        public List<ClassregItem> GetClassreg(Child child, DateTime today)
        {
            DateTime start = today.AddDays(ClassregFrom);
            var list = new List<ClassregItem>();
            try
            {
                var data = Legacy("api/classreg/classregevents", "startDate", ToUntisDate(start), "endDate", ToUntisDate(today),
                                  "studentId", child.Id);
                object rows = Json.Get(data, "rows");
                ExpectList(rows);
                var rowList = Json.Arr(rows);
                if (rowList != null)
                    foreach (object o in rowList)
                    {
                        var c = Parse.ClassregRow(Json.Obj(o), child);
                        if (c != null) list.Add(c);
                    }
                return list;
            }
            catch (UntisException ex)
            {
                if (ex.Code != 400 && ex.Code != 403 && ex.Code != 404 && ex.Code != 405) throw;
            }
            list.Clear();
            var el = new Dictionary<string, object>();
            el["id"] = child.Id; el["type"] = 5;
            var p = new Dictionary<string, object>();
            p["startDate"] = ToUntisDate(start); p["endDate"] = ToUntisDate(today); p["element"] = el;
            object res;
            try
            {
                try { res = Rpc("getClassregEvents", p); }
                catch (UntisException ex)
                {
                    if (ex.Code != -32602 && ex.Code != -32600) throw;
                    p.Remove("element");
                    res = Rpc("getClassregEvents", p);
                }
            }
            catch (UntisException ex)
            {
                if (ex.Code == -32601) throw new UntisException(ex.Code, Views.ClassregNotOffered);
                throw;
            }
            ExpectList(res);
            var arr = Json.Arr(res);
            if (arr != null)
                foreach (object o in arr)
                {
                    var x = Json.Obj(o);
                    if (x == null) continue;
                    if (Json.Truthy(Json.Get(x, "studentid")) && Json.Int(x, "studentid") != child.Id) continue;
                    var c = new ClassregItem();
                    c.Kind = "entry"; c.Date = Parse.Date(Json.Get(x, "date"));
                    c.Title = Json.Text(Json.Get(x, "reason")); c.Text = Json.Text(Json.Get(x, "text"));
                    c.Subject = Json.Text(Json.Get(x, "subject"));
                    list.Add(c);
                }
            return list;
        }

        // ------------------------------------------------------------ Mitteilungen
        /// Nachrichten des Tages und Mitteilungen; error: der Fehler der Mitteilungen (RFB-4). Scheitern die Mitteilungen,
        /// kommen die Nachrichten des Tages trotzdem; bei einem Verbindungsfehler bleiben die letzten Mitteilungen
        /// (previous, RFE-1). Die Nachrichten des Tages gelten nur für heute und bleiben nie stehen; fehlen sie, ist das
        /// kein Fehler – nicht jede Schule bietet sie an.
        public List<MessageItem> GetMessages(DateTime today, List<MessageItem> previous, out UntisException error)
        {
            var list = new List<MessageItem>();
            UntisException ignored;
            var news = Guarded<List<MessageItem>>(delegate
            {
                var found = new List<MessageItem>();
                var data = Legacy("api/public/news/newsWidgetData", "date", ToUntisDate(today));
                var arr = Json.Arr(Json.Get(data, "messagesOfDay"));
                if (arr != null)
                    foreach (object o in arr)
                    {
                        var x = Json.Obj(o);
                        if (x == null) continue;
                        var m = new MessageItem();
                        m.Id = Json.Int(x, "id"); m.Kind = "news"; m.Date = ToUntisDate(today);
                        m.Subject = Parse.StripHtml(Json.Text(Json.Get(x, "subject")));
                        m.Preview = Parse.StripHtml(Json.Text(Json.Get(x, "text")));
                        found.Add(m);
                    }
                return found;
            }, out ignored);
            if (news != null) list.AddRange(news);
            var messages = Guarded<List<MessageItem>>(delegate
            {
                var found = new List<MessageItem>();
                object raw = Rest("GET", "api/rest/view/v1/messages", null, null);
                ExpectObject(raw);
                var arr = Json.Arr(Json.Get(Json.Obj(raw), "incomingMessages"));
                if (arr != null)
                    foreach (object o in arr)
                    {
                        var x = Json.Obj(o);
                        if (x == null) continue;
                        var m = new MessageItem();
                        m.Id = Json.Int(x, "id"); m.Kind = "message";
                        m.Date = Parse.Date(Json.Get(x, "sentDateTime")); m.Time = Parse.Time(Json.Get(x, "sentDateTime"));
                        m.Subject = Json.Text(Json.Get(x, "subject"));
                        m.Sender = Json.NameOf(Json.Get(x, "sender"), "displayName");
                        m.Preview = Parse.StripHtml(Json.Text(Json.Get(x, "contentPreview")));
                        m.Unread = !Json.Truthy(Json.Get(x, "isMessageRead"));
                        found.Add(m);
                    }
                return found;
            }, out error);
            if (messages != null) list.AddRange(messages);
            else if (error != null && error.Connection && previous != null) list.AddRange(previous);
            return list;
        }

        // ------------------------------------------------------------ Schulsuche
        /// extraUrls: nur für Tests (Mock-Server), vor den echten Adressen.
        public static List<SchoolInfo> SearchSchools(string query, params string[] extraUrls)
        {
            var urls = new List<string>(extraUrls);
            urls.Add("https://schoolsearch.webuntis.com/schoolquery2");
            urls.Add("https://mobile.webuntis.com/ms/schoolquery2");
            return SearchSchoolsAt(query, urls);
        }

        /// Die Suche bei genau diesen Adressen, der Reihe nach (ein Fehler des Servers lässt die nächste versuchen). So lassen sich die
        /// Fehlerwege ohne das Netz prüfen; SI-5 gilt unverändert: `Http` lehnt jede Adresse ohne https:// ab.
        internal static List<SchoolInfo> SearchSchoolsAt(string query, IEnumerable<string> urls)
        {
            string q = (query ?? "").Trim();
            if (q.Length < 3) throw new UntisException(-6003, Texte.FehlerSucheZuKurz);
            var body = new Dictionary<string, object>();
            body["id"] = "wu_schulsuche-" + DateTime.UtcNow.Ticks;
            body["method"] = "searchSchool";
            var p = new Dictionary<string, object>();
            p["search"] = q.ToLowerInvariant();
            body["params"] = new object[] { p };
            body["jsonrpc"] = "2.0";
            UntisException last = null;
            foreach (string url in urls)
            {
                try
                {
                    var h = new Dictionary<string, string>();
                    h["Content-Type"] = "application/json"; h["Accept"] = "application/json";
                    string text;
                    int status = Http("POST", url, h, Json.Write(body), out text);
                    var root = Json.Obj(ParseJson(text, "Schulsuche"));
                    var err = Json.Obj(Json.Get(root, "error"));
                    if (err != null)
                    {
                        int code = Json.Int(err, "code");
                        // -8509 ohne den Hinweis auf die Klasse: der gehört zum Abruf, nicht zur Schulsuche (wie Linux)
                        throw new UntisException(code != 0 ? code : -1, code == -8509 ? Texte.Rpc8509 : ErrorText(code, Json.Str(err, "message")), ErrorFixed(code));
                    }
                    if (status >= 400) throw HttpError(status, text, "Schulsuche");
                    var list = new List<SchoolInfo>();
                    var arr = Json.Arr(Json.Get(Json.Obj(Json.Get(root, "result")), "schools"));
                    if (arr != null)
                        foreach (object o in arr)
                        {
                            var s = Json.Obj(o);
                            if (s == null) continue;
                            var si = new SchoolInfo();
                            si.DisplayName = Json.Str(s, "displayName"); si.LoginName = Json.Str(s, "loginName");
                            si.Server = Json.Str(s, "server"); si.ServerUrl = Json.Str(s, "serverUrl");
                            si.Address = Json.Str(s, "address");
                            list.Add(si);
                        }
                    return list;
                }
                catch (UntisException ex)
                {
                    if (ex.Code != 0 && !(ex.Code >= 300 && ex.Code < 600)) throw;   // echte Antwort (z. B. zu viele Treffer)
                    last = ex;
                }
            }
            throw last ?? new UntisException(0, Texte.FehlerSucheNichtErreichbar);
        }
    }
}
