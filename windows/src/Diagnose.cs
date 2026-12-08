﻿// Diagnose: anonymisierte Serverantworten zur Fehlersuche (Portierung von cmd_diagnose in linux/stundenplan.py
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

        /// Ein Aufzählungswert: nur A-Z a-z 0-9 _ -, 1 bis 40 Zeichen (also kein Punkt, Doppelpunkt, Leerzeichen).
        static readonly Regex EnumRe = Json.EnumRe;

        /// Datum, Zeit und Zeitstempel bleiben stehen – wie DATE_RE (nur ASCII-Ziffern, ganz, Sekundenbruchteile 1–9 Stellen).
        static readonly Regex DateRe = new Regex(
            @"^(?:[0-9]{4}-[0-9]{2}-[0-9]{2}(?:[T ][0-9]{2}:[0-9]{2}(?::[0-9]{2}(?:\.[0-9]{1,9})?)?)?(?:Z|[+-][0-9]{2}:?[0-9]{2})?"
            + @"|[0-9]{1,2}:[0-9]{2}(?::[0-9]{2})?)\z", RegexOptions.CultureInvariant);

        static readonly Regex DigitsRe = new Regex(@"^[0-9]+\z", RegexOptions.CultureInvariant);

        public const string KeepNote = "Namen und Texte sind durch Platzhalter ersetzt, Kennungen durch fortlaufende Nummern. Bitte vor dem Weitergeben kurz durchsehen.";

        /// Hinweis nach dem Speichern, Wortlaut wie unter Linux.
        public static string SavedMessage(string path)
        {
            return "Gespeichert: " + path + "\n\nEnthalten sind Aufbau und Statuswerte der Serverantworten; " + KeepNote;
        }

        /// Zeichen wie Python len(): Unicode-Codepunkte (ein UTF-16-Ersatzpaar zählt einfach; kein Rune in .NET Framework).
        public static int CodePoints(string s)
        {
            int n = 0;
            for (int i = 0; i < s.Length; i++)
            {
                if (char.IsHighSurrogate(s[i]) && i + 1 < s.Length && char.IsLowSurrogate(s[i + 1])) i++;
                n++;
            }
            return n;
        }

        static bool IsIdKey(string key)
        {
            return key == "id" || key.EndsWith("Id", StringComparison.Ordinal) || key.EndsWith("id", StringComparison.Ordinal)
                || key.EndsWith("ID", StringComparison.Ordinal) || key.EndsWith("Ids", StringComparison.Ordinal)
                || key.EndsWith("ids", StringComparison.Ordinal) || key.EndsWith("IDs", StringComparison.Ordinal);
        }

        /// Eine endliche Zahl größer 0 als Dezimaltext ohne führende Nullen und ohne überflüssige Nachkommastellen
        /// (1234.0 = 1234); null, wenn es keine solche Zahl ist. Kein Umweg über int: beliebig große Zahlen sind erlaubt.
        static string PositiveNumberText(object v)
        {
            if (v is bool) return null;
            if (v is int || v is long || v is short || v is byte || v is sbyte || v is ushort || v is uint)
            {
                long n = Convert.ToInt64(v, CultureInfo.InvariantCulture);
                return n > 0 ? n.ToString(CultureInfo.InvariantCulture) : null;
            }
            if (v is ulong) { ulong u = (ulong)v; return u > 0 ? u.ToString(CultureInfo.InvariantCulture) : null; }
            if (v is decimal)
            {
                decimal d = (decimal)v;
                return d > 0 ? TrimNumber(d.ToString(CultureInfo.InvariantCulture)) : null;
            }
            if (v is double || v is float)
            {
                double d = Convert.ToDouble(v, CultureInfo.InvariantCulture);
                if (double.IsNaN(d) || double.IsInfinity(d) || d <= 0) return null;
                if (d == Math.Floor(d) && d < 1e15) return d.ToString("F0", CultureInfo.InvariantCulture);
                return TrimNumber(d.ToString("R", CultureInfo.InvariantCulture));
            }
            return null;
        }

        static string TrimNumber(string t)
        {
            if (t.IndexOf('E') >= 0 || t.IndexOf('e') >= 0) return t;
            if (t.IndexOf('.') >= 0) t = t.TrimEnd('0').TrimEnd('.');
            t = t.TrimStart('0');
            if (t.Length == 0 || t[0] == '.') t = "0" + t;
            return t;
        }

        /// Ersatznummer; die Tabelle führt die Kennung als Dezimaltext (ohne führende Nullen).
        static int Alias(Dictionary<string, int> ids, string text)
        {
            int n;
            if (!ids.TryGetValue(text, out n)) { n = ids.Count + 1; ids[text] = n; }
            return n;
        }

        /// Struktur und Aufzählungswerte behalten, Texte, Namen und Kennungen ersetzen, Listen auf 3 Einträge kürzen –
        /// damit lässt sich die Antwort auswerten, ohne persönliche Daten (Regeln: linux/untis.py anonymize, Fälle:
        /// android/app/src/test/resources/diagnose/anonymisieren.json). ids: Zuordnung Kennung → Ersatznummer; für
        /// einen ganzen Bericht dieselbe übergeben. Gibt Dictionary, List&lt;object&gt;, string, Zahl, bool oder null zurück.
        public static object Anonymize(object v, string key, int depth, Dictionary<string, int> ids)
        {
            if (depth > 12) return "…";
            if (key.IndexOf("birth", StringComparison.OrdinalIgnoreCase) >= 0 && v != null && !(v is bool)) return "<Datum>";
            var d = v as IDictionary<string, object>;
            if (d != null)
            {
                var res = new Dictionary<string, object>();
                var keys = new List<string>(d.Keys);
                foreach (string k in keys)
                {
                    string nk = DigitsRe.IsMatch(k) ? Alias(ids, k.TrimStart('0').Length == 0 ? "0" : k.TrimStart('0')).ToString(CultureInfo.InvariantCulture) : k;
                    res[nk] = Anonymize(d[k], k, depth + 1, ids);
                }
                return res;
            }
            var l = v as IList;
            if (l != null)
            {
                var items = new List<object>();
                for (int i = 0; i < l.Count && i < 3; i++) items.Add(Anonymize(l[i], key, depth + 1, ids));
                if (l.Count > 3) items.Add("… " + l.Count.ToString(CultureInfo.InvariantCulture) + " Einträge insgesamt");
                return items;
            }
            string s = v as string;
            if (s != null)
            {
                if ((Array.IndexOf(KeepStringKeys, key) >= 0 && EnumRe.IsMatch(s)) || DateRe.IsMatch(s) || s == "" || s == "true" || s == "false") return s;
                return "<Text, " + CodePoints(s).ToString(CultureInfo.InvariantCulture) + " Zeichen>";
            }
            if (IsIdKey(key))
            {
                string n = PositiveNumberText(v);
                if (n != null) return Alias(ids, n);
            }
            return v;
        }

        public static object Anonymize(object v, Dictionary<string, int> ids) { return Anonymize(v, "", 0, ids); }
        public static object Anonymize(object v) { return Anonymize(v, "", 0, new Dictionary<string, int>()); }

        // ------------------------------------------------------------ Bericht
        /// Ein Zugang: Abruf mit Mitschnitt, dann Eintrag im Bericht. Fehler stehen nur als fester Text im Eintrag (SI-7):
        /// nichts vom Zugang (Server, Schule, Benutzer, Klasse) und nichts vom Server oder von Windows.
        public static Dictionary<string, object> AccountEntry(int number, Account a, DateTime today, Dictionary<string, int> ids)
        {
            var trace = new List<TraceEntry>();
            var entry = new Dictionary<string, object>();
            entry["account"] = number;
            entry["error"] = null;
            if (a.PasswordUnreadable && string.IsNullOrEmpty(a.Password))
                entry["error"] = "0: " + Config.DpapiReadFixed;   // gar nicht erst anmelden: ein leeres Passwort zählt beim Server als Fehlversuch
            else
                try
                {
                    var data = UntisClient.FetchAccount(a.Server, a.School, a.User, a.Password, a.ClassName, today, trace);
                    entry["children"] = data.Children.Count;
                    var errors = new List<object>();
                    foreach (var cd in data.Children)
                    {
                        var e = new Dictionary<string, object>();
                        foreach (var kv in cd.ErrorsReport) e[kv.Key] = kv.Value;
                        errors.Add(e);
                    }
                    entry["sectionErrors"] = errors;
                    entry["messagesError"] = data.MessagesErrorReport;
                }
                catch (Exception ex) { entry["error"] = UntisException.ReportOf(ex); }
            var calls = new List<object>();
            foreach (var t in trace)
            {
                var c = new Dictionary<string, object>();
                c["what"] = t.What;
                c["status"] = t.Status;
                c["body"] = Anonymize(t.Body, ids);
                calls.Add(c);
            }
            entry["calls"] = calls;
            return entry;
        }

        /// Bericht über alle vollständigen Zugänge, Version 2; die Ersatznummern gelten im ganzen Bericht.
        public static string Report(List<Account> accounts, DateTime now, DateTime today)
        {
            var report = new Dictionary<string, object>();
            report["version"] = 2;
            report["created"] = now.ToString("yyyy-MM-dd'T'HH:mm", CultureInfo.InvariantCulture);
            var list = new List<object>();
            var ids = new Dictionary<string, int>();
            int i = 0;
            foreach (var a in accounts)
            {
                if (!a.IsComplete) continue;
                list.Add(AccountEntry(++i, a, today, ids));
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
