// Stundenplan-Widget für Windows – WebUntis-Client (Portierung von linux/untis.py).
// Eine Sitzung pro Zugang: JSON-RPC-Anmeldung, daraus Bearer-Token für die REST-Schnittstelle
// (api/token/new) samt Tenant-Id (api/rest/view/v1/app/data) und ältere Endpunkte (/WebUntis/api/…)
// mit dem Sitzungs-Cookie. Regeln und Rückfälle: docs/DESIGN.md.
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
    /// Eine aufgezeichnete Antwort: was abgerufen wurde, HTTP-Status, Inhalt (roh, nur im Arbeitsspeicher).
    public class TraceEntry
    {
        public readonly string What;
        public readonly int Status;
        public readonly object Body;
        public TraceEntry(string what, int status, object body) { What = what; Status = status; Body = body; }
    }

    public class UntisClient
    {
        public const string UserAgent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) StundenplanWidget/2.0";
        const string ClientId = "StundenplanWidget";

        // Zeiträume (Tage relativ zu heute), wie in untis.py
        public const int TimetableDays = 13, HomeworkFrom = -7, HomeworkTo = 28, ExamsTo = 42, ClassregFrom = -60;

        public readonly string BaseUrl;   // z. B. https://nessa.webuntis.com
        public readonly string School;
        string sessionId, token, tenantId, user = "", password = "";
        IDictionary<string, object> app;
        bool appLoaded;
        public int PersonId, PersonType;

        /// Für die Diagnose: Mitschnitt der Antworten (Aufruf, Status, Inhalt) – nur im Arbeitsspeicher, Diagnose.cs
        /// anonymisiert ihn, bevor etwas geschrieben wird (SI-7). Ohne Mitschnitt (null) wird nichts gemerkt.
        public List<TraceEntry> Trace;

        void Record(string what, int status, object body)
        {
            if (Trace != null) Trace.Add(new TraceEntry(what, status, body));
        }

        /// Für die Diagnose: die Antwort noch einmal lesen, mit Zahlen als Rohtext (RawJson); gelingt das nicht, der
        /// schon gelesene Baum. Nur mit Mitschnitt aufrufen.
        static object RawTree(string text, object fallback)
        {
            try { return RawJson.Parse(text); }
            catch (FormatException) { return fallback; }
        }

        // SI-5 (docs/entwicklung/sicherheit.md): nur HTTPS mit mindestens TLS 1.2. Einzige Ausnahme ist
        // der Mock-Server tools/mock_untis.py auf dem eigenen Rechner – und die gibt es nur im Test-Build
        // (Compiler-Schalter MOCK, gesetzt allein von der CI und den lokalen Tests; build.cmd setzt ihn nie).
        // Im ausgelieferten Programm gibt es das Feld nicht (RFB-15).
#if MOCK
        public static bool AllowLocalHttp;
#endif
        public const string HttpsOnly = "Nur https:// ist erlaubt – über http:// ginge das Passwort unverschlüsselt durchs Netz."
            + " Server-Adresse ohne „http://“ eingeben.";

        static UntisClient()
        {
            // Fest statt Systemstandard: der lässt auf älteren Windows-Versionen auch TLS 1.0 und 1.1 zu.
            // Untergrenze TLS 1.2; TLS 1.3 dazu, wo das System es kennt (.NET Framework 4.8 unter Windows 11),
            // sonst nur 1.2 (ein unbekannter Wert löst NotSupportedException aus).
            const SecurityProtocolType Tls13 = (SecurityProtocolType)12288;
            try { ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12 | Tls13; }
            catch (NotSupportedException) { ServicePointManager.SecurityProtocol = SecurityProtocolType.Tls12; }
        }

        public static bool UrlAllowed(string url)
        {
            Uri u;
            if (!Uri.TryCreate(url, UriKind.Absolute, out u)) return false;
            if (u.Scheme == "https") return true;
#if MOCK
            return AllowLocalHttp && u.Scheme == "http" && (u.Host == "127.0.0.1" || u.Host == "localhost");
#else
            return false;
#endif
        }

        public UntisClient(string server, string school)
        {
            BaseUrl = NormalizeServer(server);
            School = (school ?? "").Trim();
            if (BaseUrl.Length == 0) throw new UntisException(0, "Kein Server eingetragen.");
            if (!UrlAllowed(BaseUrl)) throw new UntisException(0, HttpsOnly);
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

        public static int ToUntisDate(DateTime d) { return d.Year * 10000 + d.Month * 100 + d.Day; }
        public static DateTime FromUntisDate(int d) { return new DateTime(d / 10000, d / 100 % 100, d % 100); }
        static string Iso(DateTime d) { return d.ToString("yyyy-MM-dd", CultureInfo.InvariantCulture); }

        // ------------------------------------------------------------ HTTP
        /// Liefert den HTTP-Status und den Text. Weiterleitungen werden nicht verfolgt (3xx kommt als Status zurück).
        static int Http(string method, string url, Dictionary<string, string> headers, string body, out string text)
        {
            if (!UrlAllowed(url)) throw new UntisException(0, HttpsOnly);
            var req = (HttpWebRequest)WebRequest.Create(url);
            req.Method = method;
            req.UserAgent = UserAgent;
            req.AllowAutoRedirect = false;
            req.Timeout = 20000;
            req.ReadWriteTimeout = 20000;
            req.Headers["Cache-Control"] = "no-cache";
            req.Headers["Pragma"] = "no-cache";
            req.Headers["X-Requested-With"] = "XMLHttpRequest";
            try { req.ServicePoint.Expect100Continue = false; } catch { }
            if (headers != null)
                foreach (var kv in headers)
                {
                    if (kv.Key == "Accept") req.Accept = kv.Value;
                    else if (kv.Key == "Content-Type") req.ContentType = kv.Value;
                    else req.Headers[kv.Key] = kv.Value;
                }
            HttpWebResponse resp;
            try
            {
                if (body != null)
                {
                    byte[] data = Encoding.UTF8.GetBytes(body);
                    req.ContentLength = data.Length;
                    using (Stream rs = req.GetRequestStream()) rs.Write(data, 0, data.Length);
                }
                resp = (HttpWebResponse)req.GetResponse();
            }
            catch (WebException ex)
            {
                resp = ex.Response as HttpWebResponse;
                if (resp == null) throw NoConnection(url, ex);
            }
            catch (IOException ex)
            {
                throw NoConnection(url, ex);
            }
            using (resp)
            {
                try
                {
                    using (var sr = new StreamReader(resp.GetResponseStream(), Encoding.UTF8)) text = sr.ReadToEnd();
                }
                catch (Exception) { text = ""; }
                return (int)resp.StatusCode;
            }
        }

        /// Im Widget mit Server und Meldung; in der Diagnose nur der Name des Fehlertyps (die Meldung kann Adressen enthalten).
        static UntisException NoConnection(string url, Exception ex)
        {
            Exception reason = ex.InnerException ?? ex;
            return new UntisException(0, "Keine Verbindung zu " + new Uri(url).Host + " (" + ex.Message + ")",
                                      "Keine Verbindung (" + reason.GetType().Name + ")");
        }

        public const string NoJsonFixed = "Unerwartete Antwort – kein JSON.";
        public const string UnexpectedFixed = "Unerwartete Antwort.";

        static object ParseJson(string text, string what)
        {
            try { return Json.Parse(text); }
            catch { throw new UntisException(0, "Unerwartete Antwort (" + what + ") – kein JSON.", NoJsonFixed); }
        }

        public static UntisException HttpError(int status, string text, string what)
        {
            string code = "", key = "";
            try
            {
                var o = Json.Obj(Json.Parse(text));
                code = Json.Str(o, "errorCode");
                key = Json.EnumOr(Json.Get(o, "errorCode"));
            }
            catch { }
            if (status == 403) return new UntisException(403, "Keine Berechtigung (von der Schule nicht freigegeben).");
            if (status == 404) return new UntisException(404, "Von diesem WebUntis-Server nicht angeboten.");
            if (status >= 300 && status < 400)
                return new UntisException(status, "Server leitet um (HTTP " + status + ") – Server und Schulname prüfen.");
            return new UntisException(status, "HTTP-Fehler " + status + " bei " + what + (code.Length > 0 ? " (" + code + ")" : ""),
                                      "HTTP-Fehler " + status + (key.Length > 0 ? " (" + key + ")" : ""));
        }

        /// Fester Text für die Diagnose (wie RPC_ERRORS in linux/untis.py): bekannte Codes mit ihrem Text, sonst ohne Servertext.
        public static string ErrorFixed(int code)
        {
            switch (code)
            {
                case -8500: return "Schule nicht gefunden – Schulname prüfen.";
                case -8504: return "Benutzername oder Passwort falsch.";
                case -8520: return "Nicht angemeldet (Sitzung abgelaufen).";
                case -8509: return "Keine Berechtigung.";
                case -7004:
                case -8507: return "Datum liegt außerhalb des Schuljahres.";
                case -6003: return "Zu viele Treffer – bitte genauer suchen.";
            }
            return "WebUntis-Fehler";
        }

        public static string ErrorText(int code, string msg)
        {
            switch (code)
            {
                case -8500: return "Schule nicht gefunden – Schulname prüfen.";
                case -8504: return "Benutzername oder Passwort falsch.";
                case -8520: return "Nicht angemeldet (Sitzung abgelaufen).";
                case -8509: return "Keine Berechtigung. Ggf. beim Zugang eine Klasse eintragen.";
                case -7004:
                case -8507: return "Datum liegt außerhalb des Schuljahres.";
                case -6003: return "Zu viele Treffer – bitte genauer suchen.";
            }
            return "WebUntis-Fehler " + code + (string.IsNullOrEmpty(msg) ? "" : ": " + msg);
        }

        static string Query(params object[] kv)
        {
            var sb = new StringBuilder();
            for (int i = 0; i + 1 < kv.Length; i += 2)
            {
                sb.Append(sb.Length == 0 ? "?" : "&");
                sb.Append(Uri.EscapeDataString(Convert.ToString(kv[i], CultureInfo.InvariantCulture))).Append('=')
                  .Append(Uri.EscapeDataString(Convert.ToString(kv[i + 1], CultureInfo.InvariantCulture)));
            }
            return sb.ToString();
        }

        // ------------------------------------------------------------ JSON-RPC
        string Cookie()
        {
            if (sessionId == null) return null;
            string b64 = "_" + Convert.ToBase64String(Encoding.UTF8.GetBytes(School));
            return "JSESSIONID=" + sessionId + "; schoolname=" + Uri.EscapeDataString(b64);
        }

        Dictionary<string, string> Headers(string accept)
        {
            var h = new Dictionary<string, string>();
            h["Accept"] = accept;
            string c = Cookie();
            if (c != null) h["Cookie"] = c;
            return h;
        }

        public object Rpc(string method, object parameters)
        {
            var body = new Dictionary<string, object>();
            body["id"] = ClientId;
            body["method"] = method;
            body["params"] = parameters ?? new Dictionary<string, object>();
            body["jsonrpc"] = "2.0";
            string url = BaseUrl + "/WebUntis/jsonrpc.do?school=" + Uri.EscapeDataString(School);
            var h = Headers("application/json");
            h["Content-Type"] = "application/json; charset=UTF-8";
            string text;
            int status = Http("POST", url, h, Json.Write(body), out text);
            if (status >= 300 && status < 400) throw HttpError(status, text, method);
            object parsed;
            try { parsed = Json.Parse(text); }
            catch
            {
                throw new UntisException(0, "Unerwartete Antwort (" + method + ") – kein JSON. Server-Adresse prüfen.", NoJsonFixed);
            }
            var root = Json.Obj(parsed);
            if (root == null) throw new UntisException(0, "Unerwartete Antwort (" + method + ").", UnexpectedFixed);
            if (Trace != null)
            {
                var traced = Json.Obj(RawTree(text, root)) ?? root;
                Record("rpc:" + method, status, traced.ContainsKey("result") ? traced["result"] : Json.Get(traced, "error"));
            }
            var err = Json.Obj(Json.Get(root, "error"));
            if (err != null)
            {
                int code = Json.Int(err, "code");
                throw new UntisException(code, ErrorText(code, Json.Str(err, "message")), ErrorFixed(code));
            }
            return Json.Get(root, "result");
        }

        public void Login(string user, string password)
        {
            if (string.IsNullOrEmpty(user)) throw new UntisException(0, "Kein Benutzername eingetragen.");
            // SI-2: nie mit leerem Passwort anmelden – das zählt beim Server als Fehlversuch.
            if (string.IsNullOrEmpty(password)) throw new UntisException(0, "Kein Passwort gespeichert – beim Zugang neu eingeben.");
            this.user = user; this.password = password ?? "";
            var p = new Dictionary<string, object>();
            p["user"] = user; p["password"] = password ?? ""; p["client"] = ClientId;
            var res = Json.Obj(Rpc("authenticate", p));
            if (res == null || Json.Str(res, "sessionId").Length == 0)
                throw new UntisException(0, "Anmeldung fehlgeschlagen (keine Sitzung erhalten).");
            sessionId = Json.Str(res, "sessionId");
            PersonId = Json.Int(res, "personId");
            PersonType = Json.Int(res, "personType");
            token = null;
        }

        public void Logout()
        {
            if (sessionId != null)
            {
                try { Rpc("logout", null); } catch { }
            }
            sessionId = null;
            token = null;
        }

        // ------------------------------------------------------------ REST
        void EnsureToken()
        {
            if (token != null) return;
            string text;
            int status = Http("GET", BaseUrl + "/WebUntis/api/token/new", Headers("*/*"), null, out text);
            string tok = (text ?? "").Trim();
            if (status != 200 || tok.Length == 0 || tok.StartsWith("<"))
                throw new UntisException(status, "REST-Zugang nicht möglich (kein Token).");
            token = tok;
        }

        IDictionary<string, object> App()
        {
            if (!appLoaded)
            {
                app = Json.Obj(Rest("GET", "api/rest/view/v1/app/data", null, null, false, true));
                appLoaded = true;
                string t = Json.Str(Json.Obj(Json.Get(app, "tenant")), "id");
                tenantId = t.Length > 0 ? t : null;
            }
            return app;
        }

        /// Aufruf der REST-Schnittstelle. path relativ zu /WebUntis/, z. B. "api/rest/view/v1/exams".
        /// query: abwechselnd Name und Wert.
        public object Rest(string method, string path, object[] query, object body, bool tenant, bool retry)
        {
            EnsureToken();
            if (tenant) App();
            string url = BaseUrl + "/WebUntis/" + path + (query != null ? Query(query) : "");
            var h = Headers("application/json, text/plain, */*");
            h["Authorization"] = "Bearer " + token;
            if (tenant && tenantId != null) h["Tenant-Id"] = tenantId;
            string data = null;
            if (body != null) { h["Content-Type"] = "application/json"; data = Json.Write(body); }
            string text;
            int status = Http(method, url, h, data, out text);
            if (status == 401 && retry)
            {
                // Sitzung verloren: einmal neu anmelden und wiederholen
                Login(user, password);
                return Rest(method, path, query, body, tenant, false);
            }
            if (status >= 300) { Record(path, status, Head(text)); throw HttpError(status, text, LastSegment(path)); }
            object result = ParseJson(text, path);
            if (Trace != null) Record(path, status, RawTree(text, result));
            return result;
        }

        /// Die ersten 500 Zeichen einer Fehlerantwort für den Mitschnitt.
        static string Head(string text)
        {
            text = text ?? "";
            // 500 Zeichen wie in Python (Unicode-Codepunkte, ein Ersatzpaar wird nicht zerschnitten)
            int cut = 0;
            for (int n = 0; cut < text.Length && n < 500; n++)
                cut += char.IsHighSurrogate(text[cut]) && cut + 1 < text.Length && char.IsLowSurrogate(text[cut + 1]) ? 2 : 1;
            return cut < text.Length ? text.Substring(0, cut) : text;
        }

        object Rest(string method, string path, object[] query, object body)
        {
            return Rest(method, path, query, body, true, true);
        }

        /// Ältere Endpunkte unter /WebUntis/api/… (Sitzungs-Cookie). Liefert das Feld "data".
        public IDictionary<string, object> Legacy(string path, params object[] query)
        {
            string text;
            int status = Http("GET", BaseUrl + "/WebUntis/" + path + Query(query), Headers("application/json"), null, out text);
            if (status >= 300) { Record(path, status, Head(text)); throw HttpError(status, text, LastSegment(path)); }
            var root = Json.Obj(ParseJson(text, path));
            if (Trace != null) Record(path, status, RawTree(text, root));
            var data = Json.Obj(Json.Get(root, "data"));
            if (data != null)
            {
                object err = Json.Get(data, "error");
                if (Json.Truthy(err))
                {
                    object mkey = Json.Get(Json.Obj(Json.Get(Json.Obj(err), "data")), "messageKey");
                    string key = Json.Str(Json.Obj(Json.Get(Json.Obj(err), "data")), "messageKey");
                    string fixedKey = Json.EnumOr(mkey);
                    throw new UntisException(-1, "WebUntis meldet: " + (key.Length > 0 ? key : Json.Write(err)),
                                             "WebUntis meldet einen Fehler" + (fixedKey.Length > 0 ? " (" + fixedKey + ")" : ""));
                }
                return data;
            }
            throw new UntisException(0, "Unerwartete Antwort (" + path + ").", UnexpectedFixed);
        }

        static string LastSegment(string path)
        {
            int i = path.LastIndexOf('/');
            return i >= 0 ? path.Substring(i + 1) : path;
        }

        // ------------------------------------------------------------ Kinder
        /// Schülerkonto: das Kind selbst. Eltern-Konto: alle verknüpften Kinder.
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
                            kids.Add(new Child(Json.Int(r, "id"), Json.NameOf(r, "displayName", "longName", "shortName")));
                    }
                var mine = Json.Obj(Json.Get(menu, "myTimetable"));
                var mr = Json.Obj(Json.Get(mine, "resource"));
                if (kids.Count == 0 && Json.Str(mine, "type").ToUpperInvariant() == "STUDENT" && Json.Truthy(Json.Get(mr, "id")))
                    kids.Add(new Child(Json.Int(mr, "id"), Json.NameOf(mr, "displayName", "longName", "shortName")));
            }
            catch (UntisException) { }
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
                            kids.Add(new Child(Json.ToInt(sid), name.Length > 0 ? name : "Kind " + Json.ToInt(sid)));
                        }
                }
                catch (UntisException) { }
            }
            if (kids.Count == 0 && PersonType == 5)
            {
                string name = "";
                try { name = Json.NameOf(Json.Get(Json.Obj(Json.Get(App(), "user")), "person"), "displayName"); }
                catch (UntisException) { }
                kids.Add(new Child(PersonId, name.Length > 0 ? name : user));
            }
            return kids;
        }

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
            throw new UntisException(0, "Klasse \"" + name + "\" nicht gefunden.", "Klasse nicht gefunden.");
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
            var arr = Json.Arr(Rpc("getTimetable", p));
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
                var res = Json.Obj(Rest("POST", "api/rest/view/v1/classreg/homework/list", null, body));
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
                var res = Json.Obj(Rest("GET", "api/rest/view/v1/exams",
                    new object[] { "start", Iso(start), "end", Iso(end), "withDeleted", "false" }, null));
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

        /// Klassenbucheinträge (Bereich "classreg").
        public List<ClassregItem> GetClassreg(Child child, DateTime today)
        {
            DateTime start = today.AddDays(ClassregFrom);
            var list = new List<ClassregItem>();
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
        public List<MessageItem> GetMessages(DateTime today)
        {
            var list = new List<MessageItem>();
            var errors = new List<UntisException>();
            try
            {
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
                        list.Add(m);
                    }
            }
            catch (UntisException ex) { errors.Add(ex); }
            try
            {
                var res = Json.Obj(Rest("GET", "api/rest/view/v1/messages", null, null));
                var arr = Json.Arr(Json.Get(res, "incomingMessages"));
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
                        list.Add(m);
                    }
            }
            catch (UntisException ex) { errors.Add(ex); }
            if (errors.Count == 2) throw errors[1];
            return list;
        }

        // ------------------------------------------------------------ Abruf eines Zugangs
        /// Klasse des Kindes = häufigste kl-Angabe im Stundenplan.
        public static void MostCommonClass(List<Lesson> lessons, out int classId, out string className)
        {
            var counts = new Dictionary<string, int>();
            var order = new List<Lesson>();
            foreach (var l in lessons)
            {
                if (l.ClassId == 0) continue;
                string k = l.ClassId + "|" + l.ClassName;
                int n;
                if (!counts.TryGetValue(k, out n)) { order.Add(l); n = 0; }
                counts[k] = n + 1;
            }
            classId = 0; className = "";
            int best = 0;
            foreach (var l in order)
            {
                int n = counts[l.ClassId + "|" + l.ClassName];
                if (n > best) { best = n; classId = l.ClassId; className = l.ClassName; }
            }
        }

        /// Alles für einen Zugang holen. Fehler einzelner Bereiche landen in ChildData.Errors,
        /// Anmeldefehler werden als UntisException geworfen.
        public static AccountData FetchAccount(string server, string school, string user, string password, string className, DateTime today)
        {
            return FetchAccount(server, school, user, password, className, today, null);
        }

        /// trace: Mitschnitt für die Diagnose (null = keiner).
        public static AccountData FetchAccount(string server, string school, string user, string password, string className, DateTime today, List<TraceEntry> trace)
        {
            var s = new UntisClient(server, school);
            s.Trace = trace;
            s.Login(user, password);
            var acc = new AccountData();
            acc.FetchedAt = DateTime.Now;
            try
            {
                var kids = s.Children();
                List<TimeUnit> grid;
                try { grid = s.GetTimegrid(); }
                catch (UntisException) { grid = new List<TimeUnit>(); }
                foreach (var kid in kids)
                {
                    var cd = new ChildData(kid);
                    try
                    {
                        List<Lesson> lessons;
                        try { lessons = s.GetUpcoming(kid.Id, 5, today); }
                        catch (UntisException)
                        {
                            if ((className ?? "").Trim().Length == 0) throw;
                            lessons = s.GetUpcoming(s.FindClassId(className), 1, today);
                        }
                        Timetable.ApplyTimegrid(lessons, grid);
                        cd.Lessons = lessons;
                        if (lessons.Count > 0)
                        {
                            int id; string name;
                            MostCommonClass(lessons, out id, out name);
                            kid.ClassId = id; kid.ClassName = name;
                        }
                    }
                    catch (Exception ex) { cd.Errors["timetable"] = ex.Message; cd.ErrorsReport["timetable"] = UntisException.ReportOf(ex); }
                    try { cd.Homework = s.GetHomework(kid, today); }
                    catch (Exception ex) { cd.Errors["homework"] = ex.Message; cd.ErrorsReport["homework"] = UntisException.ReportOf(ex); }
                    try { cd.Exams = s.GetExams(kid, today); }
                    catch (Exception ex) { cd.Errors["exams"] = ex.Message; cd.ErrorsReport["exams"] = UntisException.ReportOf(ex); }
                    // Abwesenheiten und Klassenbucheinträge: getrennt geladen, gemeinsam in cd.Classreg
                    try { cd.Classreg.AddRange(s.GetAbsences(kid, today)); }
                    catch (Exception ex) { cd.Errors["absences"] = ex.Message; cd.ErrorsReport["absences"] = UntisException.ReportOf(ex); }
                    try { cd.Classreg.AddRange(s.GetClassreg(kid, today)); }
                    catch (Exception ex) { cd.Errors["classreg"] = ex.Message; cd.ErrorsReport["classreg"] = UntisException.ReportOf(ex); }
                    acc.Children.Add(cd);
                }
                try { acc.Messages = s.GetMessages(today); }
                catch (Exception ex) { acc.MessagesError = ex.Message; acc.MessagesErrorReport = UntisException.ReportOf(ex); }
                if (kids.Count == 0) acc.Error = "Für dieses Konto wurden keine Schüler gefunden.";
            }
            finally { s.Logout(); }
            return acc;
        }

        // ------------------------------------------------------------ Schulsuche
        /// extraUrls: nur für Tests (Mock-Server), vor den echten Adressen.
        public static List<SchoolInfo> SearchSchools(string query, params string[] extraUrls)
        {
            string q = (query ?? "").Trim();
            if (q.Length < 3) throw new UntisException(-6003, "Bitte mindestens 3 Zeichen eingeben.");
            var urls = new List<string>(extraUrls);
            urls.Add("https://schoolsearch.webuntis.com/schoolquery2");
            urls.Add("https://mobile.webuntis.com/ms/schoolquery2");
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
                        throw new UntisException(code != 0 ? code : -1, ErrorText(code, Json.Str(err, "message")), ErrorFixed(code));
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
            throw last ?? new UntisException(0, "Schulsuche nicht erreichbar.");
        }
    }

    // ---------------------------------------------------------------- Parser (wie in untis.py)
    public static class Parse
    {
        static readonly Regex DateRe = new Regex(@"^(\d{4})-?(\d{2})-?(\d{2})", RegexOptions.CultureInvariant);
        static readonly Regex TimeT = new Regex(@"T(\d{2}):(\d{2})", RegexOptions.CultureInvariant);
        static readonly Regex TimeColon = new Regex(@"^(\d{1,2}):(\d{2})", RegexOptions.CultureInvariant);
        static readonly Regex Breaks = new Regex(@"<br\s*/?>|</p>|</div>|</li>", RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);
        static readonly Regex Tags = new Regex(@"<[^>]+>", RegexOptions.CultureInvariant);
        static readonly Regex Spaces = new Regex(@"[ \t]+", RegexOptions.CultureInvariant);

        /// Beliebige WebUntis-Datumsangabe → yyyymmdd (0 = unbekannt).
        /// Akzeptiert 20261207, "20261207", "2026-12-07", "2026-12-07T08:00[:00][Z|+01:00]".
        public static int Date(object v)
        {
            if (v == null || (v is string && ((string)v).Length == 0)) return 0;
            if (Json.IsNumber(v))
            {
                long i = (long)Convert.ToDecimal(v, CultureInfo.InvariantCulture);
                return i >= 19000101 && i <= 29991231 ? (int)i : 0;
            }
            var m = DateRe.Match(Convert.ToString(v, CultureInfo.InvariantCulture).Trim());
            return m.Success ? int.Parse(m.Groups[1].Value + m.Groups[2].Value + m.Groups[3].Value, CultureInfo.InvariantCulture) : 0;
        }

        /// Uhrzeit → hmm (z. B. 745). Akzeptiert 745, "0745", "07:45", "2026-12-07T07:45".
        public static int Time(object v)
        {
            if (v == null || (v is string && ((string)v).Length == 0)) return 0;
            if (Json.IsNumber(v)) return (int)Convert.ToDecimal(v, CultureInfo.InvariantCulture);
            string s = Convert.ToString(v, CultureInfo.InvariantCulture);
            var m = TimeT.Match(s);
            if (!m.Success) m = TimeColon.Match(s);
            if (m.Success) return int.Parse(m.Groups[1].Value, CultureInfo.InvariantCulture) * 100 + int.Parse(m.Groups[2].Value, CultureInfo.InvariantCulture);
            if (s.Length == 0) return 0;
            foreach (char c in s) if (c < '0' || c > '9') return 0;
            int r;
            return int.TryParse(s, NumberStyles.None, CultureInfo.InvariantCulture, out r) ? r : 0;
        }

        public static string StripHtml(string s)
        {
            s = Breaks.Replace(s ?? "", "\n");
            s = Tags.Replace(s, "");
            return Spaces.Replace(WebUtility.HtmlDecode(s), " ").Trim();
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
                    string n = Json.Text(Json.Get(d, "name")), ln = Json.Text(Json.Get(d, "longname"));
                    if (n.Length > 0) s.Add(n);
                    if (ln.Length > 0 || n.Length > 0) l.Add(ln.Length > 0 ? ln : n);
                    if (d.ContainsKey("orgid") || Json.Truthy(Json.Get(d, "orgname")))
                    {
                        changed = true;
                        if (Json.Truthy(Json.Get(d, "orgname"))) org.Add(Json.Text(Json.Get(d, "orgname")));
                    }
                }
            shortName = string.Join(", ", s.ToArray());
            longName = string.Join(", ", l.ToArray());
            orgName = string.Join(", ", org.ToArray());
        }

        public static Lesson Lesson(IDictionary<string, object> d)
        {
            if (d == null || !Json.Truthy(Json.Get(d, "date"))) return null;
            var l = new Lesson();
            l.Date = Json.Int(d, "date"); l.Start = Json.Int(d, "startTime"); l.End = Json.Int(d, "endTime");
            bool dummy;
            string org;
            Names(Json.Arr(Json.Get(d, "su")), out l.Subject, out l.SubjectLong, out org, out dummy);
            Names(Json.Arr(Json.Get(d, "te")), out l.Teacher, out l.TeacherLong, out l.TeacherOrg, out l.TeacherChanged);
            Names(Json.Arr(Json.Get(d, "ro")), out l.Room, out l.RoomLong, out l.RoomOrg, out l.RoomChanged);
            if (l.Subject.Length == 0)
            {
                // Veranstaltungen ohne Fach (z. B. Ausflug) – Text als Titel verwenden
                string t = Json.Text(Json.Get(d, "lstext"));
                if (t.Length == 0) t = Json.Text(Json.Get(d, "activityType"));
                l.Subject = l.SubjectLong = t;
            }
            var infos = new List<string>();
            foreach (string key in new string[] { "substText", "lstext", "info" })
            {
                string v = Json.Text(Json.Get(d, key)).Trim();
                if (v.Length > 0 && v != l.Subject && !infos.Contains(v)) infos.Add(v);
            }
            l.Info = string.Join(" · ", infos.ToArray());
            l.Code = Json.Text(Json.Get(d, "code"));
            l.LsType = Json.Text(Json.Get(d, "lstype"));
            var kl = Json.Arr(Json.Get(d, "kl"));
            if (kl != null)
                foreach (object o in kl)
                {
                    var k = Json.Obj(o);
                    if (k == null) continue;
                    l.ClassId = Json.Int(k, "id"); l.ClassName = Json.Text(Json.Get(k, "name"));
                    break;
                }
            return l;
        }

        public static Homework Homework(IDictionary<string, object> x)
        {
            if (x == null) return null;
            int due = Date(Json.Get(x, "dueDate"));
            if (due == 0) return null;
            object subject = Json.Get(x, "subject");
            var h = new Homework();
            h.Id = Json.Int(x, "id");
            h.Subject = Json.Obj(subject) != null ? Json.NameOf(subject, "name", "longName", "displayName", "nameShort") : Json.Text(subject);
            h.DueDate = due;
            h.Date = Date(Json.Get(x, "date"));
            object text = Json.Get(x, "homework");
            if (!Json.Truthy(text)) text = Json.Get(x, "text");
            h.Text = StripHtml(Json.Text(text));
            h.Remark = StripHtml(Json.Text(Json.Get(x, "remark")));
            h.Completed = Json.Truthy(Json.Get(x, "completed"));
            return h;
        }

        public static Exam ExamRest(IDictionary<string, object> x)
        {
            var e = new Exam();
            e.Id = Json.Truthy(Json.Get(x, "examId")) ? Json.Int(x, "examId") : Json.Int(x, "id");
            e.Date = Date(Json.Get(x, "examStart"));
            e.Start = Time(Json.Get(x, "examStart"));
            e.End = Time(Json.Get(x, "examEnd"));
            e.Subject = Json.NameOf(Json.Get(x, "subject"), "longName", "displayName", "shortName");
            e.Kind = Json.NameOf(Json.Get(x, "examType"), "longName", "displayName", "shortName");
            e.Name = Json.Text(Json.Get(x, "examName"));
            e.Text = StripHtml(Json.Text(Json.Get(x, "examText")));
            e.Rooms = Json.JoinNames(Json.Get(x, "rooms"), "shortName", "displayName");
            e.Teachers = Json.JoinNames(Json.Get(x, "teachers"), "displayName", "shortName");
            return e;
        }

        static string JoinPlain(object arr)
        {
            var parts = new List<string>();
            var a = Json.Arr(arr);
            if (a != null) foreach (object o in a) parts.Add(Convert.ToString(o, CultureInfo.InvariantCulture));
            return string.Join(", ", parts.ToArray());
        }

        public static Exam ExamLegacy(IDictionary<string, object> x)
        {
            var e = new Exam();
            e.Id = Json.Int(x, "id");
            e.Date = Date(Json.Get(x, "examDate"));
            e.Start = Time(Json.Get(x, "startTime"));
            e.End = Time(Json.Get(x, "endTime"));
            e.Subject = Json.Text(Json.Get(x, "subject"));
            e.Kind = Json.Text(Json.Get(x, "examType"));
            e.Name = Json.Text(Json.Get(x, "name"));
            e.Text = StripHtml(Json.Text(Json.Get(x, "text")));
            e.Rooms = JoinPlain(Json.Get(x, "rooms"));
            e.Teachers = JoinPlain(Json.Get(x, "teachers"));
            return e;
        }

        public static ClassregItem Absence(IDictionary<string, object> x)
        {
            if (x == null) return null;
            string reason = Json.Text(Json.Get(x, "reason"));
            string low = reason.ToLowerInvariant();
            bool late = low.Contains("versp") || low.Contains("late");
            object excused = Json.Get(x, "isExcused");
            var c = new ClassregItem();
            c.Kind = late ? "late" : "absence";
            c.Date = Date(Json.Get(x, "startDate"));
            c.Start = Time(Json.Get(x, "startTime"));
            c.End = Time(Json.Get(x, "endTime"));
            c.EndDate = Date(Json.Get(x, "endDate"));
            c.Title = reason.Length > 0 ? reason : "Abwesenheit";
            c.Text = StripHtml(Json.Text(Json.Get(x, "text")));
            c.Status = Json.Text(Json.Get(x, "excuseStatus"));
            if (c.Status.Length == 0)
                c.Status = Json.Truthy(excused) ? "entschuldigt" : (excused is bool && !(bool)excused) ? "offen" : "";
            c.Excused = excused is bool ? (bool?)(bool)excused : null;
            return c;
        }
    }
}
