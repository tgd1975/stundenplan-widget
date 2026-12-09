// Stundenplan-Widget für Windows – Auslesen der WebUntis-Antworten (wie parse_* in linux/untis.py).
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
            int n;
            if (Json.IsNumber(v))
            {
                long i;
                try { i = (long)Convert.ToDecimal(v, CultureInfo.InvariantCulture); }
                catch (OverflowException) { return 0; }   // zu groß (1e300)
                n = i >= 19000101 && i <= 29991231 ? (int)i : 0;
            }
            else
            {
                var m = DateRe.Match(Convert.ToString(v, CultureInfo.InvariantCulture).Trim());
                n = m.Success ? int.Parse(m.Groups[1].Value + m.Groups[2].Value + m.Groups[3].Value, CultureInfo.InvariantCulture) : 0;
            }
            return n != 0 && ValidDate(n) ? n : 0;
        }

        /// Ist yyyymmdd ein Tag im Kalender? (20261345 nicht – damit rechnet nichts weiter.)
        public static bool ValidDate(int d)
        {
            int y = d / 10000, mo = d / 100 % 100, day = d % 100;
            return y >= 1 && y <= 9999 && mo >= 1 && mo <= 12 && day >= 1 && day <= DateTime.DaysInMonth(y, mo);
        }

        /// Uhrzeit → hmm (z. B. 745). Akzeptiert 745, "0745", "07:45", "2026-12-07T07:45".
        public static int Time(object v)
        {
            if (v == null || (v is string && ((string)v).Length == 0)) return 0;
            if (v is bool) return (bool)v ? 1 : 0;   // wie Python: True ist 1 (gemeinsame Fälle)
            if (Json.IsNumber(v))
            {
                try { return (int)Convert.ToDecimal(v, CultureInfo.InvariantCulture); }
                catch (OverflowException) { return 0; }   // zu groß (1e300)
            }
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
            if (d == null) return null;
            int date = Date(Json.Get(d, "date"));
            if (date == 0) return null;   // fehlt oder gibt es nicht (20261345)
            var l = new Lesson();
            l.Date = date; l.Start = Json.Int(d, "startTime"); l.End = Json.Int(d, "endTime");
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

        /// Eine Zeile von api/classreg/classregevents: Datum ← createDate, Grund ← eventReasonName (leer: categoryName),
        /// Text ← text, Fach ← subjectName. Eine Zeile mit anderer studentId gehört einem anderen Kind; fehlt sie, bleibt
        /// die Zeile. Nicht angezeigt wird, wer sie angelegt und wer sie bestätigt hat.
        public static ClassregItem ClassregRow(IDictionary<string, object> x, Child child)
        {
            if (x == null) return null;
            int sid = Json.Int(x, "studentId");
            if (sid != 0 && sid != child.Id) return null;
            var c = new ClassregItem();
            c.Kind = "entry"; c.Date = Date(Json.Get(x, "createDate"));
            c.Title = Json.Text(Json.Get(x, "eventReasonName"));
            if (c.Title.Length == 0) c.Title = Json.Text(Json.Get(x, "categoryName"));
            c.Text = Json.Text(Json.Get(x, "text"));
            c.Subject = Json.Text(Json.Get(x, "subjectName"));
            return c;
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
            c.Title = reason.Length > 0 ? reason : Texte.AbwesenheitVorgabe;
            c.Text = StripHtml(Json.Text(Json.Get(x, "text")));
            c.Status = Json.Text(Json.Get(x, "excuseStatus"));
            if (c.Status.Length == 0)
                c.Status = Json.Truthy(excused) ? Texte.AbwesenheitEntschuldigt : (excused is bool && !(bool)excused) ? Texte.AbwesenheitOffen : "";
            c.Excused = excused is bool ? (bool?)(bool)excused : null;
            return c;
        }
    }
}
