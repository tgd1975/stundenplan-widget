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
using System.Net.Http;
using System.Security.Authentication;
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

    public partial class UntisClient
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
        bool relogged;   // höchstens eine Neuanmeldung je Sitzung (401)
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
        // (Compiler-Schalter MOCK, gesetzt allein von der CI und den lokalen Tests; die App-Projektdatei setzt ihn nie).
        // Im ausgelieferten Programm gibt es das Feld nicht (RFB-15).
#if MOCK
        public static bool AllowLocalHttp;
#endif

        /// SI-5: ausdrücklich TLS 1.2 und 1.3, nie der Systemstandard (der ließe je nach Windows auch ältere Versionen zu).
        public const SslProtocols TlsProtocols = SslProtocols.Tls12 | SslProtocols.Tls13;

        // Ein Client für alle Aufrufe: keine Weiterleitungen, kein eigener Cookie-Speicher (die Sitzung steht nur im
        // Arbeitsspeicher dieser Klasse, SI-4), keine Zertifikatsausnahme – Zertifikat und Rechnername prüft das System.
        static readonly HttpClient Client = NewClient();

        static HttpClient NewClient()
        {
            var client = new HttpClient(NewHandler());
            // Zeitgrenze für Anfrage und ganze Antwort (wie auf dem iPhone); das Aufbauen der Verbindung hat eigene 20 s.
            client.Timeout = TimeSpan.FromSeconds(45);
            return client;
        }

        /// Die Einstellungen von SI-4 und SI-5 an einer Stelle (die Tests prüfen genau diesen Handler).
        internal static SocketsHttpHandler NewHandler()
        {
            var handler = new SocketsHttpHandler
            {
                AllowAutoRedirect = false,
                UseCookies = false,
                AutomaticDecompression = DecompressionMethods.None,
                ConnectTimeout = TimeSpan.FromSeconds(20),
                // Jeder Aufruf mit eigener Verbindung, keine zwischengespeicherten: ein Server, der nach der Antwort schließt (der Mock,
                // manche Schulserver), ließ sonst gelegentlich den nächsten Aufruf an einer toten Verbindung scheitern.
                PooledConnectionLifetime = TimeSpan.Zero,
            };
            handler.SslOptions.EnabledSslProtocols = TlsProtocols;
            return handler;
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
            if (BaseUrl.Length == 0)
            {
                if ((server ?? "").Trim().Length > 0) throw new UntisException(0, Texte.FehlerServerAdresseUngueltig);
                throw new UntisException(0, Texte.FehlerKeinServer);
            }
            if (!UrlAllowed(BaseUrl)) throw new UntisException(0, Texte.FehlerNurHttps);
            if (School.Length == 0) throw new UntisException(0, Texte.FehlerKeinSchulname);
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
            if (!UrlAllowed(url)) throw new UntisException(0, Texte.FehlerNurHttps);
            using (var req = new HttpRequestMessage(new HttpMethod(method), url))
            {
                req.Headers.TryAddWithoutValidation("User-Agent", UserAgent);
                req.Headers.TryAddWithoutValidation("Cache-Control", "no-cache");
                req.Headers.TryAddWithoutValidation("Pragma", "no-cache");
                req.Headers.TryAddWithoutValidation("X-Requested-With", "XMLHttpRequest");
                string contentType = null;
                if (headers != null)
                    foreach (var kv in headers)
                    {
                        if (kv.Key == "Content-Type") contentType = kv.Value;
                        else req.Headers.TryAddWithoutValidation(kv.Key, kv.Value);
                    }
                if (body != null)
                {
                    req.Content = new ByteArrayContent(Encoding.UTF8.GetBytes(body));
                    if (contentType != null) req.Content.Headers.TryAddWithoutValidation("Content-Type", contentType);
                }
                try
                {
                    using (HttpResponseMessage resp = Client.Send(req, HttpCompletionOption.ResponseContentRead))
                    {
                        byte[] data;
                        using (var rs = resp.Content.ReadAsStream())
                        using (var ms = new MemoryStream()) { rs.CopyTo(ms); data = ms.ToArray(); }
                        // Weniger Bytes als angekündigt: die Verbindung brach ab
                        long? announced = resp.Content.Headers.ContentLength;
                        if (announced.HasValue && data.LongLength < announced.Value) throw NoConnection(url, new IOException("Antwort abgebrochen"));
                        int skip = data.Length >= 3 && data[0] == 0xEF && data[1] == 0xBB && data[2] == 0xBF ? 3 : 0;   // BOM wie StreamReader
                        text = Encoding.UTF8.GetString(data, skip, data.Length - skip);
                        return (int)resp.StatusCode;
                    }
                }
                catch (UntisException) { throw; }
                // Verbindungsfehler und Zeitüberschreitung (auch beim Lesen der Antwort): RFE-1, die letzten Daten bleiben
                catch (HttpRequestException ex) { throw NoConnection(url, ex); }
                catch (IOException ex) { throw NoConnection(url, ex); }
                catch (OperationCanceledException ex) { throw NoConnection(url, ex); }
            }
        }

        /// Im Widget mit Server und Meldung; in der Diagnose nur der Name des Fehlertyps (die Meldung kann Adressen enthalten).
        static UntisException NoConnection(string url, Exception ex)
        {
            Exception reason = ex.InnerException ?? ex;
            return new UntisException(0, Texte.FehlerKeineVerbindung(new Uri(url).Host, ex.Message),
                                      Texte.FehlerKeineVerbindungKurz(reason.GetType().Name), true);
        }

        public const string NoJsonFixed = Texte.FehlerKeinJsonKurz;
        public const string UnexpectedFixed = Texte.FehlerUnerwartetKurz;

        /// Fester Text für jede Antwort, aus der sich nichts lesen lässt (RFB-3).
        public static UntisException Unexpected() { return new UntisException(0, UnexpectedFixed) { UnexpectedAnswer = true }; }

        /// Eine unerwartete Antwort nennt die WebUntis-Version, mit der sie nicht geprüft ist (Anzeige). Der feste Text
        /// der Diagnose bleibt wie er ist (SI-7: nichts vom Server); ohne bekannte Version und bei jedem anderen Fehler
        /// bleibt alles beim Alten.
        public static UntisException WithVersion(UntisException e, string version)
        {
            if (!e.UnexpectedAnswer || string.IsNullOrEmpty(version)) return e;
            var o = new UntisException(e.Code, Texte.FehlerUnerwartetVersion(version), e.Fixed, e.Connection);
            o.Account = e.Account; o.UnexpectedAnswer = true;
            return o;
        }

        /// Die Version steht in den Adressen der Skripte der Startseite (…/WebUntis/static/2027.5.4/…); nur Ziffern und
        /// Punkte werden übernommen (SI-7: nie freier Text vom Server).
        static readonly Regex VersionRe = new Regex(@"static/([0-9]{4}\.[0-9]{1,4}\.[0-9]{1,4})\b", RegexOptions.CultureInvariant);

        public static string VersionIn(string html)
        {
            Match m = VersionRe.Match(html ?? "");
            return m.Success ? m.Groups[1].Value : "";
        }

        /// WebUntis-Version der Schule aus der Startseite (ein GET ohne Cookie); "" = unbekannt. Scheitert der Abruf oder
        /// steht keine Version darin, ist das kein Fehler.
        public string ServerVersion()
        {
            try
            {
                string text;
                var h = new Dictionary<string, string>();
                h["Accept"] = "text/html";
                int status = Http("GET", WebUrl(), h, null, out text);
                return status == 200 ? VersionIn(text) : "";
            }
            catch (UntisException) { return ""; }
        }

        /// Ein Bereich in einem Aufruf: das Ergebnis, oder der Fehler des Bereichs in err. Fehler des Zugangs (Account)
        /// gehen weiter; jede andere Ausnahme beim Auslesen ist ein Fehler des Bereichs mit festem Text (RFB-3).
        public static T Guarded<T>(Func<T> fn, out UntisException err)
        {
            err = null;
            try { return fn(); }
            catch (UntisException ex)
            {
                if (ex.Account) throw;
                err = ex;
            }
            catch (Exception) { err = Unexpected(); }
            return default(T);
        }

        /// Antwort ist weder leer noch eine Liste (bzw. kein Objekt): „Unerwartete Antwort.“
        static void ExpectList(object res) { if (Json.Truthy(res) && !(res is IList)) throw Unexpected(); }
        static void ExpectObject(object res) { if (Json.Truthy(res) && !(res is IDictionary<string, object>)) throw Unexpected(); }

        static UntisException ParseFailure(string what) { return new UntisException(0, Texte.FehlerKeinJson(what) + " " + Texte.HinweisServerPruefen, NoJsonFixed) { UnexpectedAnswer = true }; }

        static object ParseJson(string text, string what)
        {
            try { return Json.Parse(text); }
            catch { throw ParseFailure(what); }   // RFE-2: mit Hinweis, wie Linux _json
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
            if (status == 403) return new UntisException(403, Texte.FehlerHttp403);
            if (status == 404) return new UntisException(404, Texte.FehlerHttp404);
            if (status >= 300 && status < 400)
                return new UntisException(status, Texte.FehlerHttpUmleitung(status));
            return new UntisException(status, code.Length > 0 ? Texte.FehlerHttpMitCode(status, what, code) : Texte.FehlerHttp(status, what),
                                      key.Length > 0 ? Texte.FehlerHttpMitCodeKurz(status, key) : Texte.FehlerHttpKurz(status), status >= 500);
        }

        /// Fester Text für die Diagnose (wie RPC_ERRORS in linux/untis.py): bekannte Codes mit ihrem Text, sonst ohne Servertext.
        public static string ErrorFixed(int code)
        {
            switch (code)
            {
                case -8500: return Texte.Rpc8500;
                case -8504: return Texte.Rpc8504;
                case -8520: return Texte.Rpc8520;
                case -8509: return Texte.Rpc8509;
                case -7004:
                case -8507: return Texte.Rpc7004;
                case -6003: return Texte.Rpc6003;
            }
            return Texte.FehlerWebuntisKurz;
        }

        public static string ErrorText(int code, string msg)
        {
            switch (code)
            {
                case -8500: return Texte.Rpc8500;
                case -8504: return Texte.Rpc8504;
                case -8520: return Texte.Rpc8520;
                case -8509: return Texte.Rpc8509 + " " + Texte.HinweisKlasseEintragen;
                case -7004:
                case -8507: return Texte.Rpc7004;
                case -6003: return Texte.Rpc6003;
            }
            return string.IsNullOrEmpty(msg) ? Texte.FehlerWebuntisCodeOhneMeldung(code.ToString()) : Texte.FehlerWebuntisCode(code.ToString(), msg);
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
                if (status >= 500) throw HttpError(status, text, method);   // Seite des Servers statt JSON
                throw ParseFailure(method);
            }
            var root = Json.Obj(parsed);
            if (root == null) throw new UntisException(0, Texte.FehlerUnerwartet(method), UnexpectedFixed) { UnexpectedAnswer = true };
            if (status >= 500 && !root.ContainsKey("result") && !root.ContainsKey("error")) throw HttpError(status, text, method);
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
            if (string.IsNullOrEmpty(user)) throw new UntisException(0, Texte.FehlerKeinBenutzer);
            // SI-2: nie mit leerem Passwort anmelden – das zählt beim Server als Fehlversuch.
            if (string.IsNullOrEmpty(password)) throw new UntisException(0, Texte.SchluesselKeinPasswort);
            this.user = user; this.password = password ?? "";
            var p = new Dictionary<string, object>();
            p["user"] = user; p["password"] = password ?? ""; p["client"] = ClientId;
            var res = Json.Obj(Rpc("authenticate", p));
            if (res == null || Json.Str(res, "sessionId").Length == 0)
                throw new UntisException(0, Texte.FehlerAnmeldung);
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
                throw new UntisException(status, Texte.FehlerRestToken);
            token = tok;
        }

        /// Sitzung verloren (REST antwortet 401): einmal je Sitzung abmelden und neu anmelden (RFB-1). Scheitert die
        /// Anmeldung (Passwort geändert, Schule), ist das ein Fehler des Zugangs – kein Bereich versucht es noch einmal.
        void Relogin()
        {
            relogged = true;
            Logout();
            try { Login(user, password); }
            catch (UntisException ex) { ex.Account = true; throw; }
        }

        IDictionary<string, object> App()
        {
            if (!appLoaded)
            {
                app = Json.Obj(Rest("GET", "api/rest/view/v1/app/data", null, null, false));
                appLoaded = true;
                string t = Json.Str(Json.Obj(Json.Get(app, "tenant")), "id");
                tenantId = t.Length > 0 ? t : null;
            }
            return app;
        }

        /// Aufruf der REST-Schnittstelle. path relativ zu /WebUntis/, z. B. "api/rest/view/v1/exams".
        /// query: abwechselnd Name und Wert.
        public object Rest(string method, string path, object[] query, object body, bool tenant)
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
            if (status == 401 && !relogged)
            {
                Relogin();
                return Rest(method, path, query, body, tenant);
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
            return Rest(method, path, query, body, true);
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
                    throw new UntisException(-1, Texte.FehlerWebuntisMeldet(key.Length > 0 ? key : Json.Write(err)),
                                             fixedKey.Length > 0 ? Texte.FehlerWebuntisMeldetSchluesselKurz(fixedKey) : Texte.FehlerWebuntisMeldetKurz);
                }
                return data;
            }
            throw new UntisException(0, Texte.FehlerUnerwartet(path), UnexpectedFixed) { UnexpectedAnswer = true };
        }

        static string LastSegment(string path)
        {
            int i = path.LastIndexOf('/');
            return i >= 0 ? path.Substring(i + 1) : path;
        }
    }
}
