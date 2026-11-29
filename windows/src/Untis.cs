// Stundenplan-Widget für Windows – API-Client, Datenmodell und Tageslogik.
// Bewusst in C# 5 geschrieben, damit der in Windows enthaltene Compiler
// (%WINDIR%\Microsoft.NET\Framework64\v4.0.30319\csc.exe) ausreicht.
using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Net;
using System.Text;
using System.Web.Script.Serialization;

namespace StundenplanWidget
{
    public class Lesson
    {
        public int Date;            // yyyymmdd
        public int Start, End;      // hmm (z. B. 800, 1345)
        public string Subject = "", SubjectLong = "";
        public string Teacher = "", TeacherLong = "", TeacherOrg = "";
        public string Room = "", RoomLong = "", RoomOrg = "";
        public bool TeacherChanged, RoomChanged;
        public string Code = "";    // "", "cancelled", "irregular"
        public string LsType = "";  // "ls", "ex" (Prüfung), "oh", "sb", "bs"
        public string Info = "";
        public string PeriodFrom = "", PeriodTo = "";

        public bool Cancelled { get { return Code == "cancelled"; } }
        public bool Irregular { get { return Code == "irregular"; } }
        public bool Exam { get { return LsType == "ex"; } }

        public string MergeKey()
        {
            return string.Join("|", new string[] { Subject, Teacher, TeacherOrg, Room, RoomOrg, Code, LsType, Info,
                TeacherChanged ? "1" : "0", RoomChanged ? "1" : "0" });
        }

        public Lesson Clone() { return (Lesson)MemberwiseClone(); }

        public Dictionary<string, object> ToDict()
        {
            var d = new Dictionary<string, object>();
            d["date"] = Date; d["start"] = Start; d["end"] = End;
            d["su"] = Subject; d["suL"] = SubjectLong; d["te"] = Teacher; d["teL"] = TeacherLong; d["teO"] = TeacherOrg;
            d["ro"] = Room; d["roL"] = RoomLong; d["roO"] = RoomOrg; d["teC"] = TeacherChanged; d["roC"] = RoomChanged;
            d["code"] = Code; d["type"] = LsType; d["info"] = Info; d["pF"] = PeriodFrom; d["pT"] = PeriodTo;
            return d;
        }

        public static Lesson FromDict(IDictionary<string, object> d)
        {
            var l = new Lesson();
            l.Date = Json.Int(d, "date"); l.Start = Json.Int(d, "start"); l.End = Json.Int(d, "end");
            l.Subject = Json.Str(d, "su"); l.SubjectLong = Json.Str(d, "suL");
            l.Teacher = Json.Str(d, "te"); l.TeacherLong = Json.Str(d, "teL"); l.TeacherOrg = Json.Str(d, "teO");
            l.Room = Json.Str(d, "ro"); l.RoomLong = Json.Str(d, "roL"); l.RoomOrg = Json.Str(d, "roO");
            l.TeacherChanged = Json.Bool(d, "teC"); l.RoomChanged = Json.Bool(d, "roC");
            l.Code = Json.Str(d, "code"); l.LsType = Json.Str(d, "type"); l.Info = Json.Str(d, "info");
            l.PeriodFrom = Json.Str(d, "pF"); l.PeriodTo = Json.Str(d, "pT");
            return l;
        }
    }

    public class TimeUnit
    {
        public int Day;   // WebUntis: 1 = Sonntag … 7 = Samstag
        public string Name = "";
        public int Start, End;
    }

    public class SchoolInfo
    {
        public string DisplayName = "", LoginName = "", Server = "", ServerUrl = "", Address = "";
        public override string ToString()
        {
            return string.IsNullOrEmpty(Address) ? DisplayName : DisplayName + "  –  " + Address;
        }
    }

    public class DayView
    {
        public DateTime Date;
        public bool HasDay;
        public bool IsToday;
        public string Title = "";      // "Heute", "Morgen", "Montag"
        public string DateText = "";   // "Mo, 30.11."
        public List<Lesson> Lessons = new List<Lesson>();
    }

    public class UntisException : Exception
    {
        public int Code;
        public UntisException(int code, string message) : base(message) { Code = code; }
    }

    // ---------------------------------------------------------------- JSON-Helfer
    public static class Json
    {
        static JavaScriptSerializer Ser()
        {
            var s = new JavaScriptSerializer();
            s.MaxJsonLength = int.MaxValue;
            s.RecursionLimit = 256;
            return s;
        }
        public static object Parse(string json) { return Ser().DeserializeObject(json); }
        public static string Write(object o) { return Ser().Serialize(o); }

        public static IDictionary<string, object> Obj(object o) { return o as IDictionary<string, object>; }
        public static IList Arr(object o) { return o as IList; }

        public static object Get(IDictionary<string, object> d, string key)
        {
            object v;
            if (d != null && d.TryGetValue(key, out v)) return v;
            return null;
        }
        public static string Str(IDictionary<string, object> d, string key)
        {
            object v = Get(d, key);
            return v == null ? "" : Convert.ToString(v, CultureInfo.InvariantCulture);
        }
        public static int Int(IDictionary<string, object> d, string key)
        {
            object v = Get(d, key);
            if (v == null) return 0;
            try { return Convert.ToInt32(v, CultureInfo.InvariantCulture); } catch { return 0; }
        }
        public static bool Bool(IDictionary<string, object> d, string key)
        {
            object v = Get(d, key);
            if (v is bool) return (bool)v;
            return v != null && Convert.ToString(v, CultureInfo.InvariantCulture).ToLowerInvariant() == "true";
        }
    }

    // ---------------------------------------------------------------- API-Client
    public class UntisClient
    {
        public const string UserAgent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) StundenplanWidget/1.0";
        const string ClientId = "StundenplanWidget";

        public readonly string BaseUrl;   // z. B. https://nessa.webuntis.com
        public readonly string School;
        string sessionId;
        public int PersonId, PersonType;

        public UntisClient(string server, string school)
        {
            BaseUrl = NormalizeServer(server);
            School = (school ?? "").Trim();
            if (BaseUrl.Length == 0) throw new UntisException(0, "Kein Server eingetragen.");
            if (School.Length == 0) throw new UntisException(0, "Kein Schulname eingetragen.");
        }

        /// Akzeptiert "nessa.webuntis.com" oder eine komplette WebUntis-URL.
        public static string NormalizeServer(string server)
        {
            string s = (server ?? "").Trim();
            if (s.Length == 0) return "";
            if (s.IndexOf("://", StringComparison.Ordinal) < 0) s = "https://" + s.TrimStart('/');
            Uri u;
            if (!Uri.TryCreate(s, UriKind.Absolute, out u)) return "";
            return u.GetLeftPart(UriPartial.Authority);
        }

        /// Liest den Parameter "school" aus einer WebUntis-URL (oder "").
        public static string SchoolFromUrl(string url)
        {
            string s = url ?? "";
            int q = s.IndexOf('?');
            if (q < 0) return "";
            string query = s.Substring(q + 1);
            int hash = query.IndexOf('#');
            if (hash >= 0) query = query.Substring(0, hash);
            foreach (string part in query.Split('&'))
            {
                int eq = part.IndexOf('=');
                if (eq > 0 && part.Substring(0, eq).ToLowerInvariant() == "school")
                    return Uri.UnescapeDataString(part.Substring(eq + 1).Replace('+', ' ')).Trim();
            }
            return "";
        }

        public string WebUrl()
        {
            return BaseUrl + "/WebUntis/?school=" + Uri.EscapeDataString(School);
        }

        static string Post(string url, string body, string cookie)
        {
            var req = (HttpWebRequest)WebRequest.Create(url);
            req.Method = "POST";
            req.ContentType = "application/json; charset=UTF-8";
            req.Accept = "application/json";
            req.UserAgent = UserAgent;
            req.AllowAutoRedirect = false;
            req.Timeout = 20000;
            req.ReadWriteTimeout = 20000;
            req.Headers["Cache-Control"] = "no-cache";
            req.Headers["Pragma"] = "no-cache";
            req.Headers["X-Requested-With"] = "XMLHttpRequest";
            if (!string.IsNullOrEmpty(cookie)) req.Headers["Cookie"] = cookie;
            byte[] data = Encoding.UTF8.GetBytes(body);
            req.ContentLength = data.Length;
            HttpWebResponse resp;
            try
            {
                using (Stream rs = req.GetRequestStream()) rs.Write(data, 0, data.Length);
                resp = (HttpWebResponse)req.GetResponse();
            }
            catch (WebException ex)
            {
                resp = ex.Response as HttpWebResponse;
                if (resp == null)
                    throw new UntisException(0, "Keine Verbindung zu " + new Uri(url).Host + " (" + ex.Message + ")");
            }
            using (resp)
            {
                int status = (int)resp.StatusCode;
                if (status >= 300 && status < 400)
                    throw new UntisException(0, "Server leitet um (HTTP " + status + ") – Server und Schulname prüfen.");
                string text;
                using (var sr = new StreamReader(resp.GetResponseStream(), Encoding.UTF8)) text = sr.ReadToEnd();
                if (status >= 400 && !text.TrimStart().StartsWith("{"))
                    throw new UntisException(0, "HTTP-Fehler " + status + " von " + new Uri(url).Host);
                return text;
            }
        }

        static object ParseRpc(string text)
        {
            IDictionary<string, object> root;
            try { root = Json.Obj(Json.Parse(text)); }
            catch { root = null; }
            if (root == null) throw new UntisException(0, "Unerwartete Antwort vom Server (kein JSON) – Server-Adresse prüfen.");
            var err = Json.Obj(Json.Get(root, "error"));
            if (err != null)
            {
                int code = Json.Int(err, "code");
                throw new UntisException(code, ErrorText(code, Json.Str(err, "message")));
            }
            return Json.Get(root, "result");
        }

        public static string ErrorText(int code, string msg)
        {
            switch (code)
            {
                case -8500: return "Schule nicht gefunden – Schulname prüfen.";
                case -8504: return "Benutzername oder Passwort falsch.";
                case -8520: return "Nicht angemeldet (Sitzung abgelaufen).";
                case -8509: return "Keine Berechtigung für diesen Stundenplan. Ggf. in den Einstellungen eine Klasse eintragen.";
                case -7004:
                case -8507: return "Datum liegt außerhalb des Schuljahres.";
                case -6003: return "Zu viele Treffer – bitte genauer suchen.";
            }
            return "WebUntis-Fehler " + code + (string.IsNullOrEmpty(msg) ? "" : ": " + msg);
        }

        string Cookie()
        {
            if (sessionId == null) return null;
            string b64 = "_" + Convert.ToBase64String(Encoding.UTF8.GetBytes(School));
            return "JSESSIONID=" + sessionId + "; schoolname=" + Uri.EscapeDataString(b64);
        }

        object Rpc(string method, object parameters)
        {
            var body = new Dictionary<string, object>();
            body["id"] = ClientId;
            body["method"] = method;
            body["params"] = parameters ?? new Dictionary<string, object>();
            body["jsonrpc"] = "2.0";
            string url = BaseUrl + "/WebUntis/jsonrpc.do?school=" + Uri.EscapeDataString(School);
            return ParseRpc(Post(url, Json.Write(body), Cookie()));
        }

        public void Login(string user, string password)
        {
            if (string.IsNullOrEmpty(user)) throw new UntisException(0, "Kein Benutzername eingetragen.");
            var p = new Dictionary<string, object>();
            p["user"] = user; p["password"] = password ?? ""; p["client"] = ClientId;
            var res = Json.Obj(Rpc("authenticate", p));
            if (res == null || Json.Str(res, "sessionId").Length == 0)
                throw new UntisException(0, "Anmeldung fehlgeschlagen (keine Sitzung erhalten).");
            sessionId = Json.Str(res, "sessionId");
            PersonId = Json.Int(res, "personId");
            PersonType = Json.Int(res, "personType");
        }

        public void Logout()
        {
            if (sessionId == null) return;
            try { Rpc("logout", null); } catch { }
            sessionId = null;
        }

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
            throw new UntisException(0, "Klasse \"" + name + "\" nicht gefunden.");
        }

        public static int ToUntisDate(DateTime d) { return d.Year * 10000 + d.Month * 100 + d.Day; }
        public static DateTime FromUntisDate(int d) { return new DateTime(d / 10000, d / 100 % 100, d % 100); }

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
            var arr = Json.Arr(Rpc("getTimetable", p));
            var list = new List<Lesson>();
            if (arr == null) return list;
            foreach (object item in arr)
            {
                var l = ParseLesson(Json.Obj(item));
                if (l != null) list.Add(l);
            }
            return list;
        }

        /// Holt heute + die nächsten Tage. Liegt das Ende außerhalb des Schuljahres,
        /// wird der Zeitraum schrittweise verkleinert.
        public List<Lesson> GetUpcoming(int elementId, int elementType, DateTime today)
        {
            int[] spans = { 13, 6, 2, 0 };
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

        static void Names(IList arr, out string shortName, out string longName, out string orgName, out bool changed)
        {
            var s = new List<string>(); var l = new List<string>(); var org = new List<string>();
            changed = false;
            if (arr != null)
                foreach (object o in arr)
                {
                    var d = Json.Obj(o);
                    if (d == null) continue;
                    string n = Json.Str(d, "name"), ln = Json.Str(d, "longname");
                    if (n.Length > 0) s.Add(n);
                    if (ln.Length > 0 || n.Length > 0) l.Add(ln.Length > 0 ? ln : n);
                    if (Json.Get(d, "orgid") != null || Json.Str(d, "orgname").Length > 0)
                    {
                        changed = true;
                        if (Json.Str(d, "orgname").Length > 0) org.Add(Json.Str(d, "orgname"));
                    }
                }
            shortName = string.Join(", ", s.ToArray());
            longName = string.Join(", ", l.ToArray());
            orgName = string.Join(", ", org.ToArray());
        }

        public static Lesson ParseLesson(IDictionary<string, object> d)
        {
            if (d == null) return null;
            var l = new Lesson();
            l.Date = Json.Int(d, "date"); l.Start = Json.Int(d, "startTime"); l.End = Json.Int(d, "endTime");
            if (l.Date == 0) return null;
            bool dummy;
            string org;
            Names(Json.Arr(Json.Get(d, "su")), out l.Subject, out l.SubjectLong, out org, out dummy);
            Names(Json.Arr(Json.Get(d, "te")), out l.Teacher, out l.TeacherLong, out l.TeacherOrg, out l.TeacherChanged);
            Names(Json.Arr(Json.Get(d, "ro")), out l.Room, out l.RoomLong, out l.RoomOrg, out l.RoomChanged);
            l.Code = Json.Str(d, "code");
            l.LsType = Json.Str(d, "lstype");
            if (l.Subject.Length == 0)
            {
                // Veranstaltungen ohne Fach (z. B. Ausflug) – Text als Titel verwenden
                string t = Json.Str(d, "lstext");
                if (t.Length == 0) t = Json.Str(d, "activityType");
                l.Subject = l.SubjectLong = t;
            }
            var infos = new List<string>();
            foreach (string key in new string[] { "substText", "lstext", "info" })
            {
                string v = Json.Str(d, key).Trim();
                if (v.Length > 0 && !infos.Contains(v) && v != l.Subject) infos.Add(v);
            }
            l.Info = string.Join(" · ", infos.ToArray());
            return l;
        }

        // ------------------------------------------------------------ Schulsuche
        public static List<SchoolInfo> SearchSchools(string query)
        {
            string q = (query ?? "").Trim();
            if (q.Length < 3) throw new UntisException(-6003, "Bitte mindestens 3 Zeichen eingeben.");
            var urls = new List<string>();
            string env = Environment.GetEnvironmentVariable("STUNDENPLAN_WIDGET_SEARCH_URL");
            if (!string.IsNullOrEmpty(env)) urls.Add(env);
            urls.Add("https://schoolsearch.webuntis.com/schoolquery2");
            urls.Add("https://mobile.webuntis.com/ms/schoolquery2");
            var body = new Dictionary<string, object>();
            body["id"] = "wu_schulsuche-" + DateTime.UtcNow.Ticks;
            body["method"] = "searchSchool";
            var p = new Dictionary<string, object>();
            p["search"] = q.ToLowerInvariant();
            body["params"] = new object[] { p };
            body["jsonrpc"] = "2.0";
            Exception last = null;
            foreach (string url in urls)
            {
                try
                {
                    var res = Json.Obj(ParseRpc(Post(url, Json.Write(body), null)));
                    var list = new List<SchoolInfo>();
                    var arr = Json.Arr(Json.Get(res, "schools"));
                    if (arr != null)
                        foreach (object o in arr)
                        {
                            var s = Json.Obj(o);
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
                    if (ex.Code != 0) throw;   // echte Antwort (z. B. zu viele Treffer)
                    last = ex;
                }
            }
            throw last ?? new UntisException(0, "Schulsuche nicht erreichbar.");
        }
    }

    // ---------------------------------------------------------------- Tageslogik
    public static class Timetable
    {
        public static int Minutes(int hmm) { return hmm / 100 * 60 + hmm % 100; }
        public static string Hhmm(int hmm) { return string.Format("{0:00}:{1:00}", hmm / 100, hmm % 100); }

        static readonly string[] DayNames = { "Sonntag", "Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag" };
        static readonly string[] DayShort = { "So", "Mo", "Di", "Mi", "Do", "Fr", "Sa" };

        /// Ordnet Stundennummern zu (über das Zeitraster der Schule).
        public static void ApplyTimegrid(List<Lesson> lessons, List<TimeUnit> grid)
        {
            if (grid == null || grid.Count == 0) return;
            foreach (var l in lessons)
            {
                int day = (int)FromDate(l.Date).DayOfWeek + 1;
                l.PeriodFrom = l.PeriodTo = "";
                foreach (var u in grid)
                {
                    if (u.Day != day) continue;
                    if (l.PeriodFrom.Length == 0 && u.Start <= l.Start && l.Start < u.End) l.PeriodFrom = u.Name;
                    if (u.Start < l.End && l.End <= u.End) l.PeriodTo = u.Name;
                }
                if (l.PeriodTo.Length == 0) l.PeriodTo = l.PeriodFrom;
                if (l.PeriodFrom.Length == 0) l.PeriodFrom = l.PeriodTo;
            }
        }

        static DateTime FromDate(int d) { return UntisClient.FromUntisDate(d); }

        /// Fasst aufeinanderfolgende gleiche Stunden (Doppelstunden) zusammen – auch über
        /// eine kurze Pause (≤ 25 min), nicht aber über eine Freistunde oder Mittagspause.
        public static List<Lesson> Merge(List<Lesson> lessons)
        {
            var sorted = new List<Lesson>(lessons);
            sorted.Sort(delegate (Lesson a, Lesson b)
            {
                int c = a.Date.CompareTo(b.Date);
                if (c == 0) c = a.Start.CompareTo(b.Start);
                if (c == 0) c = string.CompareOrdinal(a.Subject, b.Subject);
                return c;
            });
            var result = new List<Lesson>();
            var seen = new HashSet<string>();
            foreach (var l in sorted)
            {
                string exact = l.Date + "/" + l.Start + "/" + l.End + "/" + l.MergeKey();
                if (!seen.Add(exact)) continue;   // Duplikate verwerfen
                Lesson target = null;
                foreach (var r in result)
                {
                    int gap = Minutes(l.Start) - Minutes(r.End);
                    if (r.Date == l.Date && gap >= 0 && gap <= 25 && r.MergeKey() == l.MergeKey()) { target = r; break; }
                }
                if (target != null)
                {
                    target.End = l.End;
                    if (l.PeriodTo.Length > 0) target.PeriodTo = l.PeriodTo;
                }
                else result.Add(l.Clone());
            }
            return result;
        }

        /// Heute, solange die letzte (nicht entfallene) Stunde noch nicht vorbei ist,
        /// sonst der nächste Tag mit Unterricht.
        public static DayView PickDay(List<Lesson> all, DateTime now)
        {
            var view = new DayView();
            int today = UntisClient.ToUntisDate(now.Date);
            int nowMin = now.Hour * 60 + now.Minute;
            var byDate = new SortedDictionary<int, List<Lesson>>();
            foreach (var l in all)
            {
                if (l.Date < today) continue;
                List<Lesson> list;
                if (!byDate.TryGetValue(l.Date, out list)) { list = new List<Lesson>(); byDate[l.Date] = list; }
                list.Add(l);
            }
            foreach (var kv in byDate)
            {
                if (kv.Key == today)
                {
                    int lastActive = -1, lastAny = -1;
                    foreach (var l in kv.Value)
                    {
                        lastAny = Math.Max(lastAny, Minutes(l.End));
                        if (!l.Cancelled) lastActive = Math.Max(lastActive, Minutes(l.End));
                    }
                    int end = lastActive >= 0 ? lastActive : lastAny;
                    if (nowMin >= end) continue;   // Schultag vorbei → nächsten Tag zeigen
                }
                view.HasDay = true;
                view.Date = FromDate(kv.Key);
                view.Lessons = Merge(kv.Value);
                break;
            }
            if (!view.HasDay) return view;
            int diff = (int)(view.Date - now.Date).TotalDays;
            view.IsToday = diff == 0;
            view.Title = diff == 0 ? "Heute" : diff == 1 ? "Morgen" : DayNames[(int)view.Date.DayOfWeek];
            view.DateText = DayShort[(int)view.Date.DayOfWeek] + ", " + view.Date.ToString("dd.MM.", CultureInfo.InvariantCulture);
            if (diff > 6) view.DateText = view.Date.ToString("dd.MM.yyyy", CultureInfo.InvariantCulture);
            return view;
        }
    }
}
