// Stundenplan-Widget für Windows – Tageslogik und Listen für die Widgets (wie linux/untis.py).
using System;
using System.Collections.Generic;
using System.Globalization;

namespace StundenplanWidget
{
    public static class Timetable
    {
        public static int Minutes(int hmm) { return hmm / 100 * 60 + hmm % 100; }
        public static string Hhmm(int hmm) { return string.Format("{0:00}:{1:00}", hmm / 100, hmm % 100); }

        public static readonly string[] DayNames = { "Sonntag", "Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag" };
        public static readonly string[] DayShort = { "So", "Mo", "Di", "Mi", "Do", "Fr", "Sa" };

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

        /// Stabil sortieren (wie Pythons sorted), List.Sort ist es nicht.
        public static void StableSort<T>(List<T> list, Comparison<T> cmp)
        {
            var keyed = new List<KeyValuePair<int, T>>();
            for (int i = 0; i < list.Count; i++) keyed.Add(new KeyValuePair<int, T>(i, list[i]));
            keyed.Sort(delegate (KeyValuePair<int, T> a, KeyValuePair<int, T> b)
            {
                int c = cmp(a.Value, b.Value);
                return c != 0 ? c : a.Key.CompareTo(b.Key);
            });
            for (int i = 0; i < list.Count; i++) list[i] = keyed[i].Value;
        }

        /// Fasst aufeinanderfolgende gleiche Stunden (Doppelstunden) zusammen – auch über
        /// eine kurze Pause (≤ 25 min), nicht aber über eine Freistunde oder Mittagspause.
        public static List<Lesson> Merge(List<Lesson> lessons)
        {
            var sorted = new List<Lesson>(lessons);
            StableSort(sorted, delegate (Lesson a, Lesson b)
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

        public static string LessonTag(Lesson l)
        {
            return l.Cancelled ? "Entfall" : l.Exam ? "Prüfung" : l.TeacherChanged ? "Vertretung"
                 : l.RoomChanged ? "Raumänderung" : l.Irregular ? "Änderung" : "";
        }
    }

    /// Listen für Hausübungen, Tests, Klassenbuch und die Übersicht.
    public static class Views
    {
        public static readonly string[] Sections = { "timetable", "homework", "exams", "classreg" };

        public static string SectionTitle(string s)
        {
            switch (s)
            {
                case "timetable": return "Stundenplan";
                case "homework": return "Hausübungen";
                case "exams": return "Tests";
                case "classreg": return "Klassenbuch";
                case "messages": return "Mitteilungen";
            }
            return s;
        }

        static int U(DateTime d) { return UntisClient.ToUntisDate(d); }

        /// "heute", "morgen", "gestern" oder "Mo 07.12.".
        public static string DayLabel(int d, DateTime today)
        {
            if (d == 0) return "";
            DateTime day;
            try { day = UntisClient.FromUntisDate(d); } catch { return ""; }
            int diff = (int)(day - today.Date).TotalDays;
            if (diff == 0) return "heute";
            if (diff == 1) return "morgen";
            if (diff == -1) return "gestern";
            return Timetable.DayShort[(int)day.DayOfWeek] + " " + day.ToString("dd.MM.", CultureInfo.InvariantCulture);
        }

        /// "Mo, 07.12." für die Kopfzeile.
        public static string DateShort(DateTime d)
        {
            return Timetable.DayShort[(int)d.DayOfWeek] + ", " + d.ToString("dd.MM.", CultureInfo.InvariantCulture);
        }

        public static string Cut(string s, int n)
        {
            s = (s ?? "").Replace("\n", " ");
            return s.Length <= n ? s : s.Substring(0, Math.Max(1, n - 1)).TrimEnd() + "…";
        }

        public static string FirstName(string name)
        {
            string[] parts = (name ?? "").Split(new char[] { ' ', '\t' }, StringSplitOptions.RemoveEmptyEntries);
            return parts.Length > 0 ? parts[0] : "";
        }

        /// Offene Hausübungen ab heute (nach Fälligkeit), danach erledigte der nächsten Tage.
        public static List<Homework> HomeworkView(List<Homework> hw, DateTime today)
        {
            int t = U(today);
            var open = new List<Homework>(); var done = new List<Homework>();
            foreach (var h in hw)
                if (h.DueDate >= t) (h.Completed ? done : open).Add(h);
            Comparison<Homework> cmp = delegate (Homework a, Homework b)
            {
                int c = a.DueDate.CompareTo(b.DueDate);
                return c != 0 ? c : string.CompareOrdinal(a.Subject, b.Subject);
            };
            Timetable.StableSort(open, cmp);
            Timetable.StableSort(done, cmp);
            open.AddRange(done);
            return open;
        }

        public static List<Exam> ExamsView(List<Exam> exams, DateTime today)
        {
            int t = U(today);
            var list = new List<Exam>();
            foreach (var e in exams) if (e.Date >= t) list.Add(e);
            Timetable.StableSort(list, delegate (Exam a, Exam b)
            {
                int c = a.Date.CompareTo(b.Date);
                return c != 0 ? c : a.Start.CompareTo(b.Start);
            });
            return list;
        }

        public static List<ClassregItem> ClassregView(List<ClassregItem> items, DateTime today, int days)
        {
            int t = U(today.AddDays(-days));
            var list = new List<ClassregItem>();
            foreach (var c in items) if (c.Date >= t) list.Add(c);
            Timetable.StableSort(list, delegate (ClassregItem a, ClassregItem b)
            {
                int c = b.Date.CompareTo(a.Date);
                return c != 0 ? c : b.Start.CompareTo(a.Start);
            });
            return list;
        }

        /// Das Wichtigste aller angegebenen Kinder in einer Liste (max. limit Einträge):
        /// Nachrichten des Tages und ungelesene Mitteilungen, Stundenplanänderungen heute bis +3 Tage,
        /// Tests heute bis +14 Tage, offene Hausübungen fällig heute bis +3 Tage, Klassenbuch der letzten 7 Tage.
        /// names: Anzeigenamen der Kinder (gleiche Reihenfolge wie data) oder null.
        public static List<OverviewItem> Overview(List<ChildData> data, List<string> names, List<MessageItem> messages, DateTime now, int limit)
        {
            DateTime today = now.Date;
            int t = U(today);
            int nowMin = now.Hour * 60 + now.Minute;
            bool multi = data.Count > 1;
            var outList = new List<OverviewItem>();
            foreach (var m in messages)
            {
                if (m.Kind == "news" && (m.Date == 0 || m.Date == t))
                    outList.Add(new OverviewItem(t, 0, 0, "news", m.Subject, Cut(m.Preview, 120), ""));
                else if (m.Kind == "message" && m.Unread)
                    outList.Add(new OverviewItem(t, 0, 1, "message", m.Subject, m.Sender.Length > 0 ? "von " + m.Sender : "", ""));
            }
            int horizon = U(today.AddDays(3)), examHorizon = U(today.AddDays(14)), regFrom = U(today.AddDays(-7));
            for (int i = 0; i < data.Count; i++)
            {
                var cd = data[i];
                string who = "";
                if (multi) who = FirstName(names != null && i < names.Count && !string.IsNullOrEmpty(names[i]) ? names[i] : cd.Child.Name);
                foreach (var l in Timetable.Merge(cd.Lessons))
                {
                    if (l.Date < t || l.Date > horizon || !(l.Cancelled || l.Changed)) continue;
                    if (l.Date == t && Timetable.Minutes(l.End) <= nowMin) continue;
                    string per = l.PeriodFrom.Length > 0
                        ? (l.PeriodFrom == l.PeriodTo || l.PeriodTo.Length == 0 ? l.PeriodFrom + ". Std" : l.PeriodFrom + ".–" + l.PeriodTo + ". Std")
                        : Timetable.Hhmm(l.Start);
                    string detail = Timetable.LessonTag(l);
                    if (l.TeacherChanged && l.TeacherOrg.Length > 0)
                        detail += " (" + (l.TeacherLong.Length > 0 ? l.TeacherLong : l.Teacher) + " statt " + l.TeacherOrg + ")";
                    else if (l.RoomChanged && l.Room.Length > 0)
                        detail += " (Raum " + l.Room + (l.RoomOrg.Length > 0 && l.RoomOrg != l.Room ? " statt " + l.RoomOrg + ")" : ")");
                    outList.Add(new OverviewItem(l.Date, l.Start, l.Cancelled ? 2 : 3, l.Cancelled ? "cancel" : "change",
                        DayLabel(l.Date, today) + " " + per + " " + (l.SubjectLong.Length > 0 ? l.SubjectLong : l.Subject), detail, who));
                }
                foreach (var e in ExamsView(cd.Exams, today))
                {
                    if (e.Date > examHorizon) break;
                    outList.Add(new OverviewItem(e.Date, e.Start, 2, "exam", ((e.Kind.Length > 0 ? e.Kind : "Test") + " " + e.Subject).Trim(),
                        DayLabel(e.Date, today) + (e.Start != 0 ? ", " + Timetable.Hhmm(e.Start) : "") + (e.Text.Length > 0 ? " · " + e.Text : ""), who));
                }
                foreach (var h in cd.Homework)
                {
                    if (h.Completed || h.DueDate < t || h.DueDate > horizon) continue;
                    outList.Add(new OverviewItem(h.DueDate, 0, 3, "homework", ("HÜ " + h.Subject).Trim(),
                        "bis " + DayLabel(h.DueDate, today) + ": " + h.Text, who));
                }
                foreach (var c in cd.Classreg)
                {
                    if (c.Date < regFrom) continue;
                    string title = c.Kind == "absence" ? "Abwesend" : c.Kind == "late" ? "Verspätet" : "Klassenbuch";
                    string detail = DayLabel(c.Date, today) + ": " + c.Title + (c.Subject.Length > 0 ? " (" + c.Subject + ")" : "");
                    if (c.Kind != "entry" && c.Status.Length > 0) detail += " – " + c.Status;
                    outList.Add(new OverviewItem(c.Date, c.Start, 4, c.Kind == "entry" ? "entry" : "absence", title, detail, who));
                }
            }
            // Zukünftiges/Heutiges nach Datum aufsteigend, Vergangenes (Klassenbuch) danach, neueste zuerst
            Timetable.StableSort(outList, delegate (OverviewItem a, OverviewItem b)
            {
                int ga = a.Date >= t ? 0 : 1, gb = b.Date >= t ? 0 : 1;
                int c = ga.CompareTo(gb);
                if (c == 0) c = ga == 0 ? a.Date.CompareTo(b.Date) : b.Date.CompareTo(a.Date);
                if (c == 0) c = a.Prio.CompareTo(b.Prio);
                if (c == 0) c = a.Time.CompareTo(b.Time);
                return c;
            });
            if (outList.Count > limit) outList.RemoveRange(limit, outList.Count - limit);
            return outList;
        }
    }
}
