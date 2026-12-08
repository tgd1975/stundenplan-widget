// JSON-Leser für die Diagnose: Zahlen bleiben als Rohtext (RawNumber), ohne den Umweg über int, double oder decimal.
// Nur so lassen sich Kennungen in jeder Schreibweise und Größe (1234e0, 1.234e3, 123456789e400, 400-stellige Ganzzahlen)
// ohne Rundung vergleichen und ersetzen (SI-7, Diagnose.cs). Der Baum hat dieselbe Form wie der von Json.Parse:
// Dictionary<string, object> (in Reihenfolge der Schlüssel), List<object>, string, bool, null – und RawNumber.
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;

namespace StundenplanWidget
{
    /// Eine JSON-Zahl in der Schreibweise der Antwort. ToString() ist der Rohtext.
    public sealed class RawNumber
    {
        public readonly string Text;
        public RawNumber(string text) { Text = text; }
        public override string ToString() { return Text; }

        /// Ungleich null, ohne die Zahl zu runden: eine Ziffer 1 bis 9 in der Mantisse (vor „e“/„E“).
        public bool IsNonZero()
        {
            foreach (char c in Text)
            {
                if (c == 'e' || c == 'E') break;
                if (c >= '1' && c <= '9') return true;
            }
            return false;
        }
    }

    public static class RawJson
    {
        const int MaxDepth = 1000;

        /// Wirft FormatException bei ungültigem JSON.
        public static object Parse(string text)
        {
            int pos = 0;
            object v = Value(text, ref pos, 0);
            Skip(text, ref pos);
            if (pos != text.Length) throw new FormatException("JSON: Text nach dem Wert");
            return v;
        }

        static void Skip(string t, ref int p)
        {
            while (p < t.Length && (t[p] == ' ' || t[p] == '\t' || t[p] == '\n' || t[p] == '\r')) p++;
        }

        static object Value(string t, ref int p, int depth)
        {
            if (depth > MaxDepth) throw new FormatException("JSON: zu tief");
            Skip(t, ref p);
            if (p >= t.Length) throw new FormatException("JSON: Ende");
            char c = t[p];
            if (c == '{')
            {
                p++;
                var d = new Dictionary<string, object>();
                Skip(t, ref p);
                if (p < t.Length && t[p] == '}') { p++; return d; }
                while (true)
                {
                    Skip(t, ref p);
                    if (p >= t.Length || t[p] != '"') throw new FormatException("JSON: Schlüssel");
                    string k = Str(t, ref p);
                    Skip(t, ref p);
                    if (p >= t.Length || t[p] != ':') throw new FormatException("JSON: ':'");
                    p++;
                    d[k] = Value(t, ref p, depth + 1);
                    Skip(t, ref p);
                    if (p < t.Length && t[p] == ',') { p++; continue; }
                    if (p < t.Length && t[p] == '}') { p++; return d; }
                    throw new FormatException("JSON: ',' oder '}'");
                }
            }
            if (c == '[')
            {
                p++;
                var l = new List<object>();
                Skip(t, ref p);
                if (p < t.Length && t[p] == ']') { p++; return l; }
                while (true)
                {
                    l.Add(Value(t, ref p, depth + 1));
                    Skip(t, ref p);
                    if (p < t.Length && t[p] == ',') { p++; continue; }
                    if (p < t.Length && t[p] == ']') { p++; return l; }
                    throw new FormatException("JSON: ',' oder ']'");
                }
            }
            if (c == '"') return Str(t, ref p);
            if (Word(t, ref p, "true")) return true;
            if (Word(t, ref p, "false")) return false;
            if (Word(t, ref p, "null")) return null;
            return Number(t, ref p);
        }

        static bool Word(string t, ref int p, string w)
        {
            if (string.CompareOrdinal(t, p, w, 0, w.Length) != 0) return false;
            p += w.Length;
            return true;
        }

        static bool Digit(string t, int p) { return p < t.Length && t[p] >= '0' && t[p] <= '9'; }

        /// -?(0|[1-9][0-9]*)(.[0-9]+)?([eE][+-]?[0-9]+)? – Ziffern und Exponent beliebig lang.
        static object Number(string t, ref int p)
        {
            int start = p;
            if (p < t.Length && t[p] == '-') p++;
            if (!Digit(t, p)) throw new FormatException("JSON: Zahl");
            if (t[p] == '0') p++; else while (Digit(t, p)) p++;
            if (p < t.Length && t[p] == '.')
            {
                p++;
                if (!Digit(t, p)) throw new FormatException("JSON: Zahl");
                while (Digit(t, p)) p++;
            }
            if (p < t.Length && (t[p] == 'e' || t[p] == 'E'))
            {
                p++;
                if (p < t.Length && (t[p] == '+' || t[p] == '-')) p++;
                if (!Digit(t, p)) throw new FormatException("JSON: Zahl");
                while (Digit(t, p)) p++;
            }
            return new RawNumber(t.Substring(start, p - start));
        }

        static string Str(string t, ref int p)
        {
            p++;   // "
            var sb = new StringBuilder();
            while (true)
            {
                if (p >= t.Length) throw new FormatException("JSON: Text nicht beendet");
                char c = t[p++];
                if (c == '"') return sb.ToString();
                if (c < 0x20) throw new FormatException("JSON: Steuerzeichen im Text");
                if (c != '\\') { sb.Append(c); continue; }
                if (p >= t.Length) throw new FormatException("JSON: Text nicht beendet");
                char e = t[p++];
                switch (e)
                {
                    case '"': sb.Append('"'); break;
                    case '\\': sb.Append('\\'); break;
                    case '/': sb.Append('/'); break;
                    case 'b': sb.Append('\b'); break;
                    case 'f': sb.Append('\f'); break;
                    case 'n': sb.Append('\n'); break;
                    case 'r': sb.Append('\r'); break;
                    case 't': sb.Append('\t'); break;
                    case 'u':
                        int code;
                        if (p + 4 > t.Length || !int.TryParse(t.Substring(p, 4), NumberStyles.AllowHexSpecifier, CultureInfo.InvariantCulture, out code))
                            throw new FormatException("JSON: \\u");
                        sb.Append((char)code);
                        p += 4;
                        break;
                    default: throw new FormatException("JSON: Escape");
                }
            }
        }
    }
}
