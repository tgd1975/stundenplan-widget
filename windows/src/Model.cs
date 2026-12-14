// Stundenplan-Widget für Windows – Datenmodell und JSON-Helfer.
// Entspricht dem Modell in linux/untis.py (Referenzimplementierung, siehe docs/DESIGN.md).
// Der Quelltext bleibt in der schlichten Schreibweise der älteren C#-Fassung; gebaut wird mit .NET 8 (windows/README.md).
using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.Reflection;
using System.Text;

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
        public int ClassId;
        public string ClassName = "";

        public bool Cancelled { get { return Code == "cancelled"; } }
        public bool Irregular { get { return Code == "irregular"; } }
        public bool Exam { get { return LsType == "ex"; } }
        public bool Changed { get { return Irregular || TeacherChanged || RoomChanged; } }

        public string MergeKey()
        {
            return string.Join("|", new string[] { Subject, Teacher, TeacherOrg, Room, RoomOrg, Code, LsType, Info,
                TeacherChanged ? "1" : "0", RoomChanged ? "1" : "0" });
        }

        public Lesson Clone() { return (Lesson)MemberwiseClone(); }
    }

    public class Homework
    {
        public int Id;
        public string Subject = "";
        public int DueDate;         // yyyymmdd
        public int Date;            // aufgegeben am
        public string Text = "", Remark = "";
        public bool Completed;
    }

    public class Exam
    {
        public int Id, Date, Start, End;
        public string Subject = "";
        public string Kind = "";    // z. B. "Schularbeit", Texte.UebersichtTestVorgabe
        public string Name = "", Text = "", Rooms = "", Teachers = "";
    }

    public class ClassregItem
    {
        public string Kind = "";    // "absence", "late", "entry"
        public int Date, Start, End, EndDate;
        public string Title = "";   // Grund / Kategorie
        public string Text = "", Subject = "";
        public string Status = "";  // Texte.AbwesenheitEntschuldigt, Texte.AbwesenheitOffen, … (nur Abwesenheiten)
        public bool? Excused;
    }

    /// Mitteilung ("message") oder Nachricht des Tages ("news").
    public class MessageItem
    {
        public int Id;
        public string Kind = "";
        public int Date, Time;
        public string Subject = "", Sender = "", Preview = "";
        public bool Unread;
    }

    public class Child
    {
        public int Id;              // Schüler-ID in WebUntis
        public string Name = "";
        public int ClassId;
        public string ClassName = "";
        public Child() { }
        public Child(int id, string name) { Id = id; Name = name ?? ""; }
    }

    public class ChildData
    {
        public Child Child = new Child();
        public List<Lesson> Lessons = new List<Lesson>();
        public List<Homework> Homework = new List<Homework>();
        public List<Exam> Exams = new List<Exam>();
        public List<ClassregItem> Classreg = new List<ClassregItem>();
        public Dictionary<string, string> ErrorsReport = new Dictionary<string, string>();   // Bereich → fester Text für die Diagnose
        public Dictionary<string, string> Errors = new Dictionary<string, string>();   // Bereich → Fehlermeldung
        public ChildData() { }
        public ChildData(Child c) { Child = c; }

        public string Error(string section)
        {
            string e;
            return Errors.TryGetValue(section, out e) ? e : "";
        }
    }

    public class AccountData
    {
        public List<ChildData> Children = new List<ChildData>();
        public List<MessageItem> Messages = new List<MessageItem>();
        public string MessagesError = "";
        public string MessagesErrorReport = "";   // fester Text für die Diagnose
        public DateTime FetchedAt = DateTime.MinValue;
        public string Error = "";   // Kontofehler (Anmeldung, Netz)
        public int ErrorCode;
        public string ServerVersion = "";   // WebUntis-Version der Schule („2027.5.4“), leer = unbekannt

        public bool HasData { get { return FetchedAt != DateTime.MinValue; } }

        public Dictionary<string, object> ToDict()
        {
            var d = new Dictionary<string, object>();
            var kids = new List<object>();
            foreach (var cd in Children)
            {
                var c = new Dictionary<string, object>();
                c["child"] = Json.Fields(cd.Child);
                c["lessons"] = Json.FieldsList(cd.Lessons);
                c["homework"] = Json.FieldsList(cd.Homework);
                c["exams"] = Json.FieldsList(cd.Exams);
                c["classreg"] = Json.FieldsList(cd.Classreg);
                var errs = new Dictionary<string, object>();
                foreach (var kv in cd.Errors) errs[kv.Key] = kv.Value;
                c["errors"] = errs;
                kids.Add(c);
            }
            d["children"] = kids;
            d["messages"] = Json.FieldsList(Messages);
            d["messagesError"] = MessagesError;
            d["fetchedAt"] = FetchedAt == DateTime.MinValue ? "" : FetchedAt.ToString("o", CultureInfo.InvariantCulture);
            d["error"] = Error;
            d["errorCode"] = ErrorCode;
            d["serverVersion"] = ServerVersion;
            return d;
        }

        public static AccountData FromDict(IDictionary<string, object> d)
        {
            var a = new AccountData();
            if (d == null) return a;
            a.MessagesError = Json.Str(d, "messagesError");
            a.Error = Json.Str(d, "error");
            a.ErrorCode = Json.Int(d, "errorCode");
            a.ServerVersion = Json.Str(d, "serverVersion");
            DateTime t;
            if (DateTime.TryParse(Json.Str(d, "fetchedAt"), CultureInfo.InvariantCulture, DateTimeStyles.RoundtripKind, out t))
                a.FetchedAt = t;
            a.Messages = Json.FillList<MessageItem>(Json.Get(d, "messages"));
            var kids = Json.Arr(Json.Get(d, "children"));
            if (kids != null)
                foreach (object o in kids)
                {
                    var c = Json.Obj(o);
                    if (c == null) continue;
                    var cd = new ChildData(Json.Fill<Child>(Json.Obj(Json.Get(c, "child"))));
                    cd.Lessons = Json.FillList<Lesson>(Json.Get(c, "lessons"));
                    cd.Homework = Json.FillList<Homework>(Json.Get(c, "homework"));
                    cd.Exams = Json.FillList<Exam>(Json.Get(c, "exams"));
                    cd.Classreg = Json.FillList<ClassregItem>(Json.Get(c, "classreg"));
                    var errs = Json.Obj(Json.Get(c, "errors"));
                    if (errs != null) foreach (var kv in errs) cd.Errors[kv.Key] = Convert.ToString(kv.Value, CultureInfo.InvariantCulture);
                    a.Children.Add(cd);
                }
            return a;
        }
    }

    public class OverviewItem
    {
        public int Date, Time;
        public int Prio;            // 0 = am wichtigsten
        public string Kind = "";    // "news", "message", "cancel", "change", "exam", "homework", "absence", "entry"
        public string Title = "", Detail = "", Child = "";
        public OverviewItem(int date, int time, int prio, string kind, string title, string detail, string child)
        {
            Date = date; Time = time; Prio = prio; Kind = kind; Title = title ?? ""; Detail = detail ?? ""; Child = child ?? "";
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
        public string Title = "";      // Texte.TagtitelHeute, Texte.TagtitelMorgen, Wochentag
        public string DateText = "";   // "Mo, 30.11."
        public List<Lesson> Lessons = new List<Lesson>();
    }

    /// Message steht im Widget, Fixed in der Diagnose (SI-7): ein fester Text ohne Werte aus dem Zugang (Server,
    /// Schule, Benutzer, Klasse) und ohne Text vom Server. Enthält Message nichts Veränderliches, ist Fixed gleich
    /// Message; sonst muss Fixed angegeben werden (wie UntisError in linux/untis.py).
    public class UntisException : Exception
    {
        public int Code;
        public string Fixed;
        /// Keine Antwort, Zeitüberschreitung oder 5xx: die letzten Daten des Bereichs bleiben stehen (RFE-1).
        public bool Connection;
        /// Fehler des ganzen Zugangs (Neuanmeldung gescheitert), nicht eines Bereichs.
        public bool Account;
        /// Die Antwort ließ sich nicht lesen (Aufbau anders als erwartet), kein Netz- oder Rechtefehler.
        public bool UnexpectedAnswer;
        public UntisException(int code, string message) : this(code, message, null) { }
        public UntisException(int code, string message, string fixedText) : this(code, message, fixedText, false) { }
        public UntisException(int code, string message, string fixedText, bool connection) : base(message)
        {
            Code = code;
            Fixed = fixedText ?? message;
            Connection = connection;
        }

        public string Report() { return Code.ToString(CultureInfo.InvariantCulture) + ": " + Fixed; }

        /// Fehlertext der Diagnose für jede Ausnahme: eigene mit festem Text, fremde nur mit dem Namen des Typs
        /// (ihre Meldung kann Pfade, Namen oder Adressen enthalten).
        public static string ReportOf(Exception ex)
        {
            var u = ex as UntisException;
            return u != null ? u.Report() : "0: " + ex.GetType().Name;
        }
    }

    /// Eintrag für error.log (SI-7): nur Zeit, Typ der Ausnahme und die Aufrufe des Programms – nie ihre Meldung
    /// (sie kann Namen, Schule, Server oder einen Pfad mit dem Benutzernamen enthalten), keine Dateipfade der
    /// Stapelzeilen. Eine UntisException trägt zusätzlich ihren festen Berichtstext.
    public static class ErrorLog
    {
        public static string Entry(Exception ex, DateTime now)
        {
            var sb = new System.Text.StringBuilder();
            sb.Append(now.ToString("s", CultureInfo.InvariantCulture)).Append("  ");
            if (ex == null) return sb.Append(Texte.FehlerUnbekannt).Append("\r\n\r\n").ToString();
            for (int depth = 0; ex != null && depth < 5; ex = ex.InnerException, depth++)
            {
                if (depth > 0) sb.Append("\r\n  innere Ausnahme: ");
                sb.Append(ex.GetType().FullName);
                var u = ex as UntisException;
                if (u != null) sb.Append(" (").Append(u.Report()).Append(")");
                string trace = ex.StackTrace;
                if (trace == null) continue;
                foreach (string line in trace.Split('\n'))
                {
                    string t = line.Trim();
                    int at = t.IndexOf(" in ", StringComparison.Ordinal);   // " in C:\…\Datei.cs:line 12" fällt weg
                    if (at > 0) t = t.Substring(0, at);
                    if (t.Length > 0) sb.Append("\r\n    ").Append(t);
                }
            }
            return sb.Append("\r\n\r\n").ToString();
        }

        /// Höchstgröße von error.log: darüber beginnt die Datei neu (RFB-25).
        public const long MaxBytes = 100 * 1024;
        static string lastBody;

        /// Hängt den Eintrag an die Datei: nie über MaxBytes, und derselbe Fehler (zum Beispiel eine Ausnahme in OnPaint, die
        /// alle 15 s je Widget wiederkehrt) nur einmal je Programmlauf. Gibt zurück, ob etwas geschrieben wurde.
        public static bool Append(string path, Exception ex, DateTime now)
        {
            string entry = Entry(ex, now);
            string body = entry.Substring(Math.Min(entry.Length, 21));   // ohne Zeitstempel (yyyy-MM-ddTHH:mm:ss + zwei Leerzeichen)
            lock (typeof(ErrorLog))
            {
                if (body == lastBody) return false;
                lastBody = body;
            }
            if (System.IO.File.Exists(path) && new System.IO.FileInfo(path).Length + entry.Length > MaxBytes)
                System.IO.File.WriteAllText(path, entry);
            else
                System.IO.File.AppendAllText(path, entry);
            return true;
        }

        /// Für Tests: vergisst den zuletzt geschriebenen Fehler.
        public static void ForgetLast() { lock (typeof(ErrorLog)) lastBody = null; }
    }

    // ---------------------------------------------------------------- JSON-Helfer
    public static class Json
    {
        const int MaxDepth = 256;   // tiefer geschachteltes JSON wird abgelehnt (wie bisher der Grenzwert des alten Lesers)

        /// JSON lesen: Objekte als Dictionary<string, object>, Listen als object[], Zahlen als int, long, decimal oder double
        /// (Form wie bisher; .NET 8 hat den alten JavaScriptSerializer nicht mehr, gelesen wird mit RawJson.cs).
        /// Wirft FormatException bei ungültigem JSON.
        public static object Parse(string json) { return Plain(RawJson.Parse(json), 0); }

        static object Plain(object v, int depth)
        {
            if (depth > MaxDepth) throw new FormatException("JSON: zu tief");
            var raw = v as RawNumber;
            if (raw != null) return Number(raw.Text);
            var d = v as Dictionary<string, object>;
            if (d != null)
            {
                var o = new Dictionary<string, object>(d.Count);
                foreach (var kv in d) o[kv.Key] = Plain(kv.Value, depth + 1);
                return o;
            }
            var l = v as List<object>;
            if (l != null)
            {
                var a = new object[l.Count];
                for (int i = 0; i < a.Length; i++) a[i] = Plain(l[i], depth + 1);
                return a;
            }
            return v;
        }

        static object Number(string text)
        {
            var inv = CultureInfo.InvariantCulture;
            bool exponent = text.IndexOfAny(new[] { 'e', 'E' }) >= 0;
            if (text.IndexOf('.') < 0 && !exponent)
            {
                int i; long l; decimal m;
                if (int.TryParse(text, NumberStyles.AllowLeadingSign, inv, out i)) return i;
                if (long.TryParse(text, NumberStyles.AllowLeadingSign, inv, out l)) return l;
                if (decimal.TryParse(text, NumberStyles.AllowLeadingSign, inv, out m)) return m;
            }
            else if (!exponent)
            {
                decimal m;
                if (decimal.TryParse(text, NumberStyles.AllowLeadingSign | NumberStyles.AllowDecimalPoint, inv, out m)) return m;
            }
            return double.Parse(text, NumberStyles.Float, inv);
        }

        /// JSON schreiben (Objekte, Listen, Texte, Zahlen, Wahrheitswerte, null).
        public static string Write(object o)
        {
            var sb = new StringBuilder();
            Emit(sb, o, 0);
            return sb.ToString();
        }

        static void Emit(StringBuilder sb, object o, int depth)
        {
            if (depth > MaxDepth) throw new InvalidOperationException("JSON: zu tief");
            if (o == null) { sb.Append("null"); return; }
            string s = o as string;
            if (s != null) { Quote(sb, s); return; }
            if (o is bool) { sb.Append((bool)o ? "true" : "false"); return; }
            if (o is RawNumber) { sb.Append(o.ToString()); return; }
            if (o is char) { Quote(sb, o.ToString()); return; }
            if (o is double || o is float)
            {
                double x = Convert.ToDouble(o, CultureInfo.InvariantCulture);
                if (double.IsNaN(x) || double.IsInfinity(x)) throw new ArgumentException("JSON: keine endliche Zahl");
                sb.Append(x.ToString("R", CultureInfo.InvariantCulture));
                return;
            }
            if (o is IFormattable && IsNumber(o)) { sb.Append(((IFormattable)o).ToString(null, CultureInfo.InvariantCulture)); return; }
            var dict = o as IDictionary;
            if (dict != null)
            {
                sb.Append('{');
                bool first = true;
                foreach (DictionaryEntry e in dict)
                {
                    if (!first) sb.Append(',');
                    first = false;
                    Quote(sb, Convert.ToString(e.Key, CultureInfo.InvariantCulture));
                    sb.Append(':');
                    Emit(sb, e.Value, depth + 1);
                }
                sb.Append('}');
                return;
            }
            var list = o as IEnumerable;
            if (list != null)
            {
                sb.Append('[');
                bool first = true;
                foreach (object x in list)
                {
                    if (!first) sb.Append(',');
                    first = false;
                    Emit(sb, x, depth + 1);
                }
                sb.Append(']');
                return;
            }
            throw new ArgumentException("JSON: Typ nicht unterstützt: " + o.GetType().Name);
        }

        static void Quote(StringBuilder sb, string s)
        {
            sb.Append('"');
            foreach (char c in s)
            {
                switch (c)
                {
                    case '"': sb.Append("\\\""); break;
                    case '\\': sb.Append("\\\\"); break;
                    case '\n': sb.Append("\\n"); break;
                    case '\r': sb.Append("\\r"); break;
                    case '\t': sb.Append("\\t"); break;
                    case '\b': sb.Append("\\b"); break;
                    case '\f': sb.Append("\\f"); break;
                    default:
                        if (c < 0x20) sb.Append("\\u").Append(((int)c).ToString("x4", CultureInfo.InvariantCulture));
                        else sb.Append(c);
                        break;
                }
            }
            sb.Append('"');
        }

        /// Ein Aufzählungswert: ohne Leerzeichen, höchstens 40 Zeichen (SI-7: nie freier Text vom Server).
        public static readonly System.Text.RegularExpressions.Regex EnumRe =
            new System.Text.RegularExpressions.Regex(@"^[A-Za-z0-9_-]{1,40}\z", System.Text.RegularExpressions.RegexOptions.CultureInvariant);
        /// Der Wert nur, wenn er ein Text und ein Aufzählungswert ist, sonst "".
        public static string EnumOr(object v)
        {
            string s = v as string;
            return s != null && EnumRe.IsMatch(s) ? s : "";
        }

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
            if (v == null || v is IDictionary<string, object> || v is IList) return "";
            return Convert.ToString(v, CultureInfo.InvariantCulture);
        }
        public static int Int(IDictionary<string, object> d, string key) { return ToInt(Get(d, key)); }
        public static int ToInt(object v)
        {
            if (v == null || v is bool) return 0;
            if (v is RawNumber) v = v.ToString();   // Zahl als Rohtext (RawJson, nur Diagnose und Tests)
            try { return Convert.ToInt32(v, CultureInfo.InvariantCulture); } catch { return 0; }
        }
        public static bool Bool(IDictionary<string, object> d, string key)
        {
            object v = Get(d, key);
            if (v is bool) return (bool)v;
            return v != null && Convert.ToString(v, CultureInfo.InvariantCulture).ToLowerInvariant() == "true";
        }

        public static bool IsNumber(object v)
        {
            return v is int || v is long || v is decimal || v is double || v is float || v is short || v is RawNumber;
        }

        /// Wahrheitswert wie in Python (None, "", 0, leere Liste → falsch).
        public static bool Truthy(object v)
        {
            if (v == null) return false;
            if (v is bool) return (bool)v;
            if (v is string) return ((string)v).Length > 0;
            var raw = v as RawNumber;
            if (raw != null) return raw.IsNonZero();
            if (IsNumber(v)) return Convert.ToDecimal(v, CultureInfo.InvariantCulture) != 0;
            var c = v as ICollection;
            if (c != null) return c.Count > 0;
            return true;
        }

        /// Python: str(x or "")
        public static string Text(object v)
        {
            if (!Truthy(v) || v is IDictionary<string, object> || v is IList) return "";
            return Convert.ToString(v, CultureInfo.InvariantCulture);
        }

        /// Python name_of(): erstes nicht leeres Feld eines Objekts, oder der Text selbst.
        public static string NameOf(object o, params string[] keys)
        {
            var d = Obj(o);
            if (d != null)
            {
                foreach (string k in keys)
                    if (Truthy(Get(d, k))) return Text(Get(d, k));
                return "";
            }
            return o as string ?? "";
        }

        public static string JoinNames(object arr, params string[] keys)
        {
            var names = new List<string>();
            var a = Arr(arr);
            if (a != null)
                foreach (object x in a)
                {
                    string n = NameOf(x, keys);
                    if (n.Length > 0) names.Add(n);
                }
            return string.Join(", ", names.ToArray());
        }

        // ------------------------------------------------------------ (De)Serialisierung einfacher Klassen
        /// Alle öffentlichen Felder eines Objekts (int, string, bool, bool?) als Dictionary.
        public static Dictionary<string, object> Fields(object o)
        {
            var d = new Dictionary<string, object>();
            foreach (FieldInfo f in o.GetType().GetFields(BindingFlags.Public | BindingFlags.Instance))
                d[f.Name] = f.GetValue(o);
            return d;
        }

        public static List<object> FieldsList<T>(List<T> list)
        {
            var arr = new List<object>();
            foreach (T x in list) arr.Add(Fields(x));
            return arr;
        }

        public static T Fill<T>(IDictionary<string, object> d) where T : new()
        {
            var o = new T();
            if (d == null) return o;
            foreach (FieldInfo f in typeof(T).GetFields(BindingFlags.Public | BindingFlags.Instance))
            {
                object v;
                if (!d.TryGetValue(f.Name, out v)) continue;
                if (f.FieldType == typeof(int)) f.SetValue(o, ToInt(v));
                else if (f.FieldType == typeof(string)) f.SetValue(o, Str(d, f.Name));
                else if (f.FieldType == typeof(bool)) f.SetValue(o, Bool(d, f.Name));
                else if (f.FieldType == typeof(bool?)) f.SetValue(o, v is bool ? (object)(bool)v : null);
            }
            return o;
        }

        public static List<T> FillList<T>(object arr) where T : new()
        {
            var list = new List<T>();
            var a = Arr(arr);
            if (a != null) foreach (object o in a) { var d = Obj(o); if (d != null) list.Add(Fill<T>(d)); }
            return list;
        }
    }
}
