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

        /// Ein Aufzählungswert: nur A-Z a-z 0-9 _ -, 1 bis 40 Zeichen (also kein Punkt, Doppelpunkt, Leerzeichen).
        static readonly Regex EnumRe = Json.EnumRe;

        /// Datum, Zeit und Zeitstempel bleiben stehen – wie DATE_RE (nur ASCII-Ziffern, ganz, Sekundenbruchteile 1–9 Stellen).
        static readonly Regex DateRe = new Regex(
            @"^(?:[0-9]{4}-[0-9]{2}-[0-9]{2}(?:[T ][0-9]{2}:[0-9]{2}(?::[0-9]{2}(?:\.[0-9]{1,9})?)?)?(?:Z|[+-][0-9]{2}:?[0-9]{2})?"
            + @"|[0-9]{1,2}:[0-9]{2}(?::[0-9]{2})?)\z", RegexOptions.CultureInvariant);

        static readonly Regex DigitsRe = new Regex(@"^[0-9]+\z", RegexOptions.CultureInvariant);

        public const string KeepNote = "Namen und Texte sind durch Platzhalter ersetzt, Kennungen durch fortlaufende Nummern. Bitte vor dem Weitergeben kurz durchsehen.";

        /// Meldung nach dem Speichern im Status des Fensters, Wortlaut wie unter Linux und am Mac:
        /// „Gespeichert: <Dateiname>. Enthalten sind …“ (nur der Name, nie der Pfad).
        public static string SavedNote(string path)
        {
            return "Gespeichert: " + Path.GetFileName(path) + ". Enthalten sind Aufbau und Statuswerte der Serverantworten; " + KeepNote;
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

        /// Vergleichsschlüssel einer JSON-Zahl: (Ziffern ohne führende und nachgestellte Nullen, Exponent) als Text
        /// "<Ziffern>e<Exponent>", davor "-" bei negativen Zahlen, "0" für null. Gleicher Schlüssel genau dann, wenn
        /// der Wert mathematisch gleich ist (1234 = 1234.0 = 1234e0 = 1.234e3 = 12340e-1), ohne Rundung und in jeder
        /// Größe: Ziffern und Exponent sind Text, der Exponent wird ohne Zahlentyp gerechnet. null, wenn v keine Zahl ist.
        /// Der Schlüssel ist nur die Tabellenzeile, ausgeschrieben wird er nie.
        public static string NumberKey(object v)
        {
            if (v == null || v is bool || v is string) return null;
            var raw = v as RawNumber;
            if (raw != null) return NumberKeyOfText(raw.Text);
            if (v is int || v is long || v is short || v is byte || v is sbyte || v is ushort || v is uint || v is ulong || v is decimal)
                return NumberKeyOfText(Convert.ToString(v, CultureInfo.InvariantCulture));
            if (v is double || v is float)
            {
                double d = Convert.ToDouble(v, CultureInfo.InvariantCulture);
                if (double.IsNaN(d) || double.IsInfinity(d)) return null;
                return NumberKeyOfText(d.ToString("R", CultureInfo.InvariantCulture));
            }
            return null;
        }

        static bool IsDigit(string t, int i) { return i < t.Length && t[i] >= '0' && t[i] <= '9'; }

        /// Zahlentext nach der JSON-Schreibweise (auch "+", E+30 und Ziffernfolgen mit führenden Nullen); null, wenn ungültig.
        public static string NumberKeyOfText(string t)
        {
            int i = 0; bool neg = false;
            if (i < t.Length && (t[i] == '-' || t[i] == '+')) { neg = t[i] == '-'; i++; }
            int a = i; while (IsDigit(t, i)) i++;
            string ip = t.Substring(a, i - a), fp = "";
            if (i < t.Length && t[i] == '.') { i++; int b = i; while (IsDigit(t, i)) i++; fp = t.Substring(b, i - b); }
            if (ip.Length + fp.Length == 0) return null;
            bool eneg = false; string em = "0";
            if (i < t.Length && (t[i] == 'e' || t[i] == 'E'))
            {
                i++;
                if (i < t.Length && (t[i] == '-' || t[i] == '+')) { eneg = t[i] == '-'; i++; }
                int c = i; while (IsDigit(t, i)) i++;
                if (i == c) return null;
                em = t.Substring(c, i - c);
            }
            if (i != t.Length) return null;
            string digits = (ip + fp).TrimStart('0');
            if (digits.Length == 0) return "0";
            string core = digits.TrimEnd('0');
            long delta = (long)(digits.Length - core.Length) - fp.Length;   // Nullen hinten gehören in den Exponenten, Nachkommastellen heraus
            return (neg ? "-" : "") + core + "e" + AddToExponent(eneg, em, delta);
        }

        /// (-1)^neg * mag + delta als Dezimaltext; mag ist beliebig lang, delta passt in einen long.
        static string AddToExponent(bool neg, string mag, long delta)
        {
            mag = mag.TrimStart('0');
            if (mag.Length == 0) mag = "0";
            if (mag.Length <= 17)
            {
                long m = long.Parse(mag, CultureInfo.InvariantCulture);
                return ((neg ? -m : m) + delta).ToString(CultureInfo.InvariantCulture);
            }
            // mindestens 10^17: das Vorzeichen bleibt, nur der Betrag ändert sich um +-delta (delta ist viel kleiner)
            long d = neg ? -delta : delta;
            string r = d >= 0 ? AddDigits(mag, (d).ToString(CultureInfo.InvariantCulture)) : SubDigits(mag, (-d).ToString(CultureInfo.InvariantCulture));
            return (neg ? "-" : "") + r;
        }

        static string AddDigits(string a, string b)
        {
            var r = new StringBuilder();
            int carry = 0;
            for (int i = 0; i < Math.Max(a.Length, b.Length) || carry > 0; i++)
            {
                int x = i < a.Length ? a[a.Length - 1 - i] - '0' : 0, y = i < b.Length ? b[b.Length - 1 - i] - '0' : 0;
                int s = x + y + carry;
                r.Insert(0, (char)('0' + s % 10));
                carry = s / 10;
            }
            return r.ToString();
        }

        /// a - b für a >= b.
        static string SubDigits(string a, string b)
        {
            var r = new StringBuilder();
            int borrow = 0;
            for (int i = 0; i < a.Length; i++)
            {
                int x = a[a.Length - 1 - i] - '0' - borrow, y = i < b.Length ? b[b.Length - 1 - i] - '0' : 0;
                if (x < y) { x += 10; borrow = 1; } else borrow = 0;
                r.Insert(0, (char)('0' + x - y));
            }
            string s = r.ToString().TrimStart('0');
            return s.Length == 0 ? "0" : s;
        }

        /// Ersatznummer; die Tabelle führt die Kennung unter ihrem Vergleichsschlüssel (NumberKey).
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
                    string nk = DigitsRe.IsMatch(k) ? Alias(ids, NumberKeyOfText(k)).ToString(CultureInfo.InvariantCulture) : k;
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
                string n = NumberKey(v);
                if (n != null && n != "0" && n[0] != '-') return Alias(ids, n);   // jede Zahl > 0, in jeder Schreibweise und Größe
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
                    // wartet auf einen laufenden Abruf dieses Zugangs: nur eine Sitzung je Konto (RFB-7)
                    var data = SessionLock.Run(a, () => UntisClient.FetchAccount(a.Server, a.School, a.User, a.Password, a.ClassName, today, trace));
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
            else sb.Append(Convert.ToString(v, CultureInfo.InvariantCulture));   // Zahl (RawNumber: der Rohtext, nur nach dem JSON-Leser gültig)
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
