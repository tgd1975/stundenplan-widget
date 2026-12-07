// Diagnose: anonymisierte Serverantworten zur Fehlersuche (Portierung von cmd_diagnose in linux/stundenplan.py
// und anonymize in linux/untis.py). Gleiche Regeln und gleiches JSON-Format, damit eine Diagnose von jeder
// Plattform gleich auswertbar ist. SI-7: Es kommen nur Aufbau und Aufzählungswerte in die Datei, nie Namen,
// Texte, Passwörter, Token oder Sitzungsschlüssel.
using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using System.Text.RegularExpressions;

namespace StundenplanWidget
{
    public static class Diagnose
    {
        public const string DefaultFileName = "stundenplan-diagnose.json";

        /// Texte unter diesen Schlüsseln bleiben stehen (Aufzählungswerte, keine Namen) – wie KEEP_STRING_KEYS.
        public static readonly string[] KeepStringKeys = {
            "type", "status", "code", "lstype", "cellState", "roles", "errorCode", "dateRangeType",
            "availableTimetables", "icons", "excuseStatus", "resourceType", "lessonType", "activityType",
            "views", "permissions", "messageKey", "role", "timetableType", "layout" };

        /// Datum, Zeit und Zeitstempel bleiben stehen – wie DATE_RE.
        static readonly Regex DateRe = new Regex(
            @"^\d{4}-\d{2}-\d{2}([T ][\d:.]+)?(Z|[+-]\d{2}:?\d{2})?$|^\d{1,2}:\d{2}(:\d{2})?$", RegexOptions.CultureInvariant);

        public const string KeepNote = "Namen und Texte sind durch Platzhalter ersetzt. Bitte vor dem Weitergeben kurz durchsehen.";

        /// Hinweis nach dem Speichern, Wortlaut wie unter Linux.
        public static string SavedMessage(string path)
        {
            return "Gespeichert: " + path + "\n\nEnthalten sind Aufbau und Statuswerte der Serverantworten; " + KeepNote;
        }

        /// Zeichen wie Python len(): UTF-16-Ersatzpaare zählen einfach.
        static int CodePoints(string s)
        {
            int n = 0;
            for (int i = 0; i < s.Length; i++) if (!char.IsLowSurrogate(s[i])) n++;
            return n;
        }

        /// Struktur und Aufzählungswerte behalten, Texte/Namen durch Platzhalter ersetzen, Listen auf 3 Einträge
        /// kürzen – damit lässt sich die Antwort auswerten, ohne persönliche Daten. Gibt Dictionary, List&lt;object&gt;,
        /// string, Zahl, bool oder null zurück.
        public static object Anonymize(object v, string key, int depth)
        {
            if (depth > 12) return "…";
            var d = v as IDictionary<string, object>;
            if (d != null)
            {
                var res = new Dictionary<string, object>();
                var keys = new List<string>(d.Keys);
                foreach (string k in keys) res[k] = Anonymize(d[k], k, depth + 1);
                return res;
            }
            var l = v as IList;
            if (l != null)
            {
                var items = new List<object>();
                for (int i = 0; i < l.Count && i < 3; i++) items.Add(Anonymize(l[i], key, depth + 1));
                if (l.Count > 3) items.Add("… " + l.Count.ToString(CultureInfo.InvariantCulture) + " Einträge insgesamt");
                return items;
            }
            string s = v as string;
            if (s != null)
            {
                if (Array.IndexOf(KeepStringKeys, key) >= 0 || DateRe.IsMatch(s) || s == "" || s == "true" || s == "false") return s;
                return "<Text, " + CodePoints(s).ToString(CultureInfo.InvariantCulture) + " Zeichen>";
            }
            return v;
        }

        public static object Anonymize(object v) { return Anonymize(v, "", 0); }

        // ------------------------------------------------------------ Bericht
        /// Fehlertext ohne Server, Schulname und Benutzername (die Meldungen können sie enthalten).
        static string Scrub(string text, Account a)
        {
            text = text ?? "";
            string host = "";
            try { host = new Uri(UntisClient.NormalizeServer(a.Server)).Host; } catch { }
            foreach (var pair in new[] { new[] { host, "<Server>" }, new[] { a.School, "<Schule>" }, new[] { a.User, "<Benutzer>" } })
                if (pair[0].Length >= 2)
                    text = Regex.Replace(text, @"(?<![\p{L}\p{N}])" + Regex.Escape(pair[0]) + @"(?![\p{L}\p{N}])", pair[1],
                                         RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);
            return text;
        }

        /// Ein Zugang: Abruf mit Mitschnitt, dann Eintrag im Bericht. Anmeldefehler stehen im Eintrag.
        public static Dictionary<string, object> AccountEntry(int number, Account a, DateTime today)
        {
            var trace = new List<TraceEntry>();
            var entry = new Dictionary<string, object>();
            entry["account"] = number;
            entry["error"] = null;
            try
            {
                var data = UntisClient.FetchAccount(a.Server, a.School, a.User, a.Password, a.ClassName, today, trace);
                entry["children"] = data.Children.Count;
                var errors = new List<object>();
                foreach (var cd in data.Children)
                {
                    var e = new Dictionary<string, object>();
                    foreach (var kv in cd.Errors) e[kv.Key] = Scrub(kv.Value, a);
                    errors.Add(e);
                }
                entry["sectionErrors"] = errors;
                entry["messagesError"] = Scrub(data.MessagesError, a);
            }
            catch (UntisException ex) { entry["error"] = ex.Code + ": " + Scrub(ex.Message, a); }
            catch (Exception ex) { entry["error"] = "0: " + ex.GetType().Name; }   // Meldung weglassen: kann Daten enthalten
            var calls = new List<object>();
            foreach (var t in trace)
            {
                var c = new Dictionary<string, object>();
                c["what"] = t.What;
                c["status"] = t.Status;
                c["body"] = Anonymize(t.Body);
                calls.Add(c);
            }
            entry["calls"] = calls;
            return entry;
        }

        /// Bericht über alle vollständigen Zugänge, Version 2.
        public static string Report(List<Account> accounts, DateTime now, DateTime today)
        {
            var report = new Dictionary<string, object>();
            report["version"] = 2;
            report["created"] = now.ToString("yyyy-MM-dd'T'HH:mm", CultureInfo.InvariantCulture);
            var list = new List<object>();
            int i = 0;
            foreach (var a in accounts)
            {
                if (!a.IsComplete) continue;
                list.Add(AccountEntry(++i, a, today));
            }
            report["accounts"] = list;
            return Format(report);
        }

        public static void Write(string path, string json)
        {
            File.WriteAllText(path, json, new UTF8Encoding(false));
        }

        // ------------------------------------------------------------ JSON wie Python json.dumps(indent=1, ensure_ascii=False)
        public static string Format(object v)
        {
            var sb = new StringBuilder();
            WriteValue(sb, v, 0);
            return sb.ToString();
        }

        static void Indent(StringBuilder sb, int level) { sb.Append('\n').Append(' ', level); }

        static void WriteValue(StringBuilder sb, object v, int level)
        {
            var d = v as IDictionary<string, object>;
            var l = v as IList;
            if (v == null) sb.Append("null");
            else if (v is bool) sb.Append((bool)v ? "true" : "false");
            else if (v is string) WriteString(sb, (string)v);
            else if (d != null)
            {
                if (d.Count == 0) { sb.Append("{}"); return; }
                sb.Append('{');
                bool first = true;
                foreach (var kv in d)
                {
                    if (!first) sb.Append(',');
                    first = false;
                    Indent(sb, level + 1);
                    WriteString(sb, kv.Key);
                    sb.Append(": ");
                    WriteValue(sb, kv.Value, level + 1);
                }
                Indent(sb, level);
                sb.Append('}');
            }
            else if (l != null)
            {
                if (l.Count == 0) { sb.Append("[]"); return; }
                sb.Append('[');
                for (int i = 0; i < l.Count; i++)
                {
                    if (i > 0) sb.Append(',');
                    Indent(sb, level + 1);
                    WriteValue(sb, l[i], level + 1);
                }
                Indent(sb, level);
                sb.Append(']');
            }
            else sb.Append(Convert.ToString(v, CultureInfo.InvariantCulture));
        }

        static void WriteString(StringBuilder sb, string s)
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
    }
}
