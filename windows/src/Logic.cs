// Stundenplan-Widget für Windows – Tageslogik und Listen für die Widgets (wie linux/untis.py).
using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;

namespace StundenplanWidget
{
    public static class Timetable
    {
        public static int Minutes(int hmm) { return hmm / 100 * 60 + hmm % 100; }
        public static string Hhmm(int hmm) { return string.Format("{0:00}:{1:00}", hmm / 100, hmm % 100); }

        public static readonly string[] DayNames = SundayFirst(Texte.Wochentage);
        public static readonly string[] DayShort = SundayFirst(Texte.WochentageKurz);

        /// Die Wochentage aus Texte beginnen mit Montag; DayOfWeek zählt ab Sonntag.
        static string[] SundayFirst(string[] mondayFirst)
        {
            var list = new string[7];
            for (int i = 0; i < 7; i++) list[(i + 1) % 7] = mondayFirst[i];
            return list;
        }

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
            view.Title = diff == 0 ? Texte.TagtitelHeute : diff == 1 ? Texte.TagtitelMorgen : DayNames[(int)view.Date.DayOfWeek];
            view.DateText = DayShort[(int)view.Date.DayOfWeek] + ", " + view.Date.ToString("dd.MM.", CultureInfo.InvariantCulture);
            if (diff > 6) view.DateText = view.Date.ToString("dd.MM.yyyy", CultureInfo.InvariantCulture);
            return view;
        }

        /// Marke einer Stunde („Entfall“, „Prüfung“, …); roomTag ist der Text bei geänderter Raum (Pill: kurz, Übersicht: lang).
        public static string LessonTag(Lesson l, string roomTag)
        {
            return l.Cancelled ? Texte.TagEntfall : l.Exam ? Texte.TagPruefung : l.TeacherChanged ? Texte.TagVertretung
                 : l.RoomChanged ? roomTag : l.Irregular ? Texte.TagAenderung : "";
        }
    }

    /// Eine Zeile der Listen-Widgets ohne Farben: Accent nennt die Markierung ("" keine, "red",
    /// "orange", "purple", "accent") – sie färbt den Balken und die als markiert genannten Felder.
    public class ListRow
    {
        public string Left = "", Symbol = "", Title = "", Right = "", Detail = "";
        public string Accent = "";
        public bool LeftMarked, SymbolMarked, RightMarked;
    }

    /// Listen für Hausübungen, Tests, Klassenbucheinträge, Abwesenheiten, Mitteilungen und die Übersicht.
    public static class Views
    {
        /// Zahl mit Wort in Einzahl (genau 1) oder Mehrzahl: „1 Test“, „0 Tests“, „2 Tests“.
        public static string CountText(int n, string one, string many)
        {
            return n.ToString(CultureInfo.InvariantCulture) + " " + (n == 1 ? one : many);
        }

        /// Zeile des Verbindungstests je Kind (wie child_summary in linux/untis.py).
        public static string ChildSummary(ChildData cd)
        {
            int entries = 0;
            foreach (var c in cd.Classreg) if (c.Kind == "entry") entries++;
            return cd.Child.Name + " (" + (cd.Child.ClassName.Length > 0 ? cd.Child.ClassName : Texte.TestKlasseUnbekannt) + "): "
                + Texte.ZaehlStunden(cd.Lessons.Count) + ", " + Texte.ZaehlHausuebungen(cd.Homework.Count) + ", "
                + Texte.ZaehlTests(cd.Exams.Count) + ", " + Texte.ZaehlKlassenbucheintraege(entries) + ", "
                + Texte.ZaehlAbwesenheiten(cd.Classreg.Count - entries);
        }

        /// Rot nur bei einem Fehler des Zugangs (Anmeldung, Netz), wie auf den anderen Plattformen; keine Kinder allein ist kein Fehler.
        public static bool IsError(AccountData d) { return d.Error.Length > 0; }

        /// Ergebnis des Verbindungstests, Aufbau wie `connection_report` in linux/untis.py: Kopfzeile, je Kind ein Block (Leerzeile davor,
        /// bei gesperrten Bereichen eine Zeile mit 3 Leerzeichen Einzug in der Reihenfolge der Reiter, unbekannte Schlüssel danach),
        /// die Mitteilungen, ein Fehler des Zugangs.
        public static string Describe(AccountData d)
        {
            var text = new StringBuilder(Texte.TestVerbindungOk);
            foreach (var cd in d.Children)
            {
                text.Append("\n\n").Append(Texte.TestHaken(Views.ChildSummary(cd)));
                var errs = new List<string>();
                foreach (string s in Views.Sections)
                {
                    string e = cd.Error(s);
                    if (e.Length > 0) errs.Add(Texte.SetupBereichsfehlerEintrag(Views.SectionTitle(s), e));
                }
                foreach (var kv in cd.Errors)
                    if (kv.Value.Length > 0 && Array.IndexOf(Views.Sections, kv.Key) < 0) errs.Add(Texte.SetupBereichsfehlerEintrag(kv.Key, kv.Value));
                if (errs.Count > 0) text.Append("\n   ").Append(Texte.TestNichtVerfuegbar(string.Join("; ", errs.ToArray())));
            }
            text.Append("\n\n");
            if (d.MessagesError.Length > 0) text.Append(Texte.TestMitteilungenNichtVerfuegbar(d.MessagesError));
            else text.Append(Texte.TestHaken(Views.MessagesSummary(d.Messages.Count)));
            text.Append("\n\n").Append(d.ServerVersion.Length > 0 ? Texte.TestWebuntisVersion(d.ServerVersion) : Texte.TestWebuntisVersionUnbekannt);
            if (d.Error.Length > 0) text.Append("\n\n").Append(Texte.FehlerZeile(d.Error));
            return text.ToString();
        }

        public static string MessagesSummary(int n) { return Texte.ZaehlMitteilungen(n); }

        /// Bereiche (Reiter des Sammelwidgets, Schlüssel in ChildData.Errors). Begriffe wie in WebUntis:
        /// Klassenbucheinträge und Abwesenheiten sind getrennt; "messages" gilt für den Zugang, nicht ein Kind.
        public static readonly string[] Sections = { "timetable", "homework", "exams", "classreg", "absences", "messages" };

        /// getClassregEvents gibt es nicht auf jedem Server (-32601 „method not found“): dann ist das kein Fehler, die
        /// Schule gibt die Einträge für Apps nur nicht frei – ob es welche gibt, lässt sich so nicht sagen.
        public const string ClassregNotOffered = Texte.FehlerKlassenbuchNichtFreigegeben;

        public static string SectionTitle(string s)
        {
            switch (s)
            {
                case "timetable": return Texte.BereichStundenplan;
                case "homework": return Texte.BereichHausuebungen;
                case "exams": return Texte.BereichTests;
                case "classreg": return Texte.BereichKlassenbuch;
                case "absences": return Texte.BereichAbwesenheiten;
                case "messages": return Texte.BereichMitteilungen;
            }
            return s;
        }

        /// Beschriftung der Reiter des Sammelwidgets: kurz, damit sechs auch in ein schmales Widget passen.
        public static string TabLabel(string s)
        {
            switch (s)
            {
                case "timetable": return Texte.ReiterStundenplan;
                case "homework": return Texte.ReiterHausuebungen;
                case "exams": return Texte.BereichTests;
                case "classreg": return Texte.ReiterKlassenbuch;
                case "absences": return Texte.AbwesenheitAbwesend;
                case "messages": return Texte.ReiterMitteilungen;
            }
            return s;
        }

        /// Reiter des Sammelwidgets in fester Reihenfolge; unbekannte fallen weg, keiner = alle.
        public static List<string> ShownTabs(List<string> tabs)
        {
            var list = new List<string>();
            foreach (string s in Sections) if (tabs != null && tabs.Contains(s)) list.Add(s);
            if (list.Count == 0) list.AddRange(Sections);
            return list;
        }

        /// Darstellung des Sammelwidgets: Liste (Vorgabe) oder Reiter.
        public const string PresentationList = "list", PresentationTabs = "tabs";

        /// Reiter nur bei "tabs"; fehlt der Wert oder ist er unbekannt, gilt die Liste.
        public static bool IsTabs(string presentation) { return (presentation ?? "").Trim().ToLowerInvariant() == PresentationTabs; }

        /// Sammelwidget als Liste: der Stundenplan vollständig, jeder andere Bereich höchstens ListLimit Einträge, dann
        /// „+ N weitere“ (list_cut und more_text in linux/untis.py). Gibt die gezeigten zurück, more die weiteren.
        public const int ListLimit = 3;

        public static int ListCut(string section, int count, out int more)
        {
            int n = Math.Max(0, count);
            if (section == "timetable") { more = 0; return n; }
            int shown = Math.Min(n, ListLimit);
            more = n - shown;
            return shown;
        }

        public static string ListMoreText(int more) { return Texte.WeitereN(more); }

        /// Kopf der Liste: mit Kinderzeile (◀ Name n/m ▶) „Heute“ (der Name steht nur dort), sonst der Vorname.
        public static string ListTitle(bool kidRow, string firstName) { return kidRow ? Texte.TagtitelHeute : firstName; }

        /// Überschrift eines Bereichs in der Liste; beim Stundenplan mit dem gezeigten Tag („Stundenplan – Heute (Mo, 09.11.)“).
        public static string ListHeading(string section, string dayTitle, string dateText)
        {
            if (section == "timetable" && !string.IsNullOrEmpty(dayTitle)) return Texte.SammelStundenplanTitel(dayTitle, dateText);
            return SectionTitle(section);
        }

        /// Aktiver Reiter: der zuletzt gewählte, wenn er zu den gezeigten gehört, sonst der erste.
        public static string ActiveTab(string section, List<string> tabs)
        {
            var shown = ShownTabs(tabs);
            return shown.Contains(section ?? "") ? section : shown[0];
        }

        /// Einen Reiter an- oder abwählen; mindestens einer bleibt. Alle gewählt → leer (= alle).
        public static List<string> ToggleTab(List<string> tabs, string section)
        {
            var chosen = ShownTabs(tabs);
            if (chosen.Contains(section)) { if (chosen.Count > 1) chosen.Remove(section); }
            else chosen.Add(section);
            var result = new List<string>();
            foreach (string s in Sections) if (chosen.Contains(s)) result.Add(s);
            return result.Count == Sections.Length ? new List<string>() : result;
        }

        static int U(DateTime d) { return UntisClient.ToUntisDate(d); }

        /// "heute", "morgen", "gestern" oder "Mo 07.12.".
        public static string DayLabel(int d, DateTime today)
        {
            if (d == 0) return "";
            DateTime day;
            try { day = UntisClient.FromUntisDate(d); } catch { return ""; }
            int diff = (int)(day - today.Date).TotalDays;
            if (diff == 0) return Texte.RelativHeute;
            if (diff == 1) return Texte.RelativMorgen;
            if (diff == -1) return Texte.RelativGestern;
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

        /// Nicht leere Teile mit " · " verbunden.
        public static string JoinParts(params string[] parts)
        {
            var list = new List<string>();
            foreach (string p in parts) if (!string.IsNullOrEmpty(p)) list.Add(p);
            return string.Join(" · ", list.ToArray());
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

        /// Klassenbucheinträge (entries = true) oder Abwesenheiten und Verspätungen (entries = false)
        /// der letzten days Tage, neueste zuerst.
        public static List<ClassregItem> ClassregView(List<ClassregItem> items, DateTime today, int days, bool entries)
        {
            int t = U(today.AddDays(-days));
            var list = new List<ClassregItem>();
            foreach (var c in items) if (c.Date >= t && (c.Kind == "entry") == entries) list.Add(c);
            Timetable.StableSort(list, delegate (ClassregItem a, ClassregItem b)
            {
                int c = b.Date.CompareTo(a.Date);
                return c != 0 ? c : b.Start.CompareTo(a.Start);
            });
            return list;
        }

        /// Nachrichten des Tages zuerst, dann Mitteilungen neueste zuerst: ungelesene immer,
        /// gelesene der letzten days Tage; doppelte (Art, Id) nur einmal.
        public static List<MessageItem> MessagesView(List<MessageItem> messages, DateTime today, int days)
        {
            int t = U(today.AddDays(-days));
            var list = new List<MessageItem>();
            var seen = new HashSet<string>();
            foreach (var m in messages)
                if ((m.Kind == "news" || m.Unread || m.Date >= t) && seen.Add(m.Kind + ":" + m.Id)) list.Add(m);
            Timetable.StableSort(list, delegate (MessageItem a, MessageItem b)
            {
                int c = (a.Kind == "news" ? 0 : 1).CompareTo(b.Kind == "news" ? 0 : 1);
                if (c == 0) c = b.Date.CompareTo(a.Date);
                if (c == 0) c = b.Time.CompareTo(a.Time);
                return c;
            });
            return list;
        }

        /// Klassenbucheinträge der letzten 30 Tage (höchstens limit).
        public static List<ListRow> ClassregRows(List<ClassregItem> items, DateTime today, int limit)
        {
            var list = new List<ListRow>();
            foreach (var c in ClassregView(items, today, 30, true))
            {
                if (list.Count >= limit) break;
                var r = new ListRow();
                r.Left = DayLabel(c.Date, today);
                r.Title = c.Title.Length > 0 ? c.Title : Texte.KlassenbuchEintragStandard;
                r.Right = c.Subject;
                r.Detail = c.Text;
                list.Add(r);
            }
            return list;
        }

        /// Abwesenheiten und Verspätungen der letzten 30 Tage; nicht entschuldigte in Rot.
        public static List<ListRow> AbsenceRows(List<ClassregItem> items, DateTime today, int limit)
        {
            var list = new List<ListRow>();
            foreach (var c in ClassregView(items, today, 30, false))
            {
                if (list.Count >= limit) break;
                var r = new ListRow();
                if (c.Excused.HasValue && !c.Excused.Value) { r.Accent = "red"; r.RightMarked = true; }
                r.Left = DayLabel(c.Date, today);
                string art = c.Kind == "late" ? Texte.AbwesenheitVerspaetung : Texte.AbwesenheitAbwesend;
                r.Title = c.Title.Length > 0 && c.Title != Texte.AbwesenheitVerspaetung ? Texte.AbwesenheitMitTitel(art, c.Title) : art;
                r.Right = c.Status;
                r.Detail = JoinParts(c.Start != 0 ? Texte.VonBis(Timetable.Hhmm(c.Start), Timetable.Hhmm(c.End)) : "", c.Text);
                list.Add(r);
            }
            return list;
        }

        /// Nachrichten des Tages (★) und Mitteilungen (✉); Nachrichten und Ungelesenes mit Balken in Akzentfarbe.
        public static List<ListRow> MessageRows(List<MessageItem> messages, DateTime today, int limit)
        {
            var list = new List<ListRow>();
            foreach (var m in MessagesView(messages, today, 30))
            {
                if (list.Count >= limit) break;
                bool news = m.Kind == "news";
                var r = new ListRow();
                if (news || m.Unread) { r.Accent = "accent"; r.LeftMarked = true; r.SymbolMarked = true; }
                r.Symbol = news ? Texte.SymbolNachrichtDesTages : Texte.SymbolMitteilung;
                r.Left = DayLabel(m.Date, today);
                r.Title = m.Subject.Length > 0 ? m.Subject : news ? Texte.MitteilungNachrichtDesTages : Texte.MitteilungStandard;
                r.Right = m.Sender;
                r.Detail = m.Preview;
                list.Add(r);
            }
            return list;
        }

        /// Fehler beim Laden der Mitteilungen (gilt je Zugang, höchstens zwei Zeilen); Zugänge mit
        /// allgemeinem Fehler zählen nicht. users: Benutzer je Zugang (wie data), multi: mehrere Zugänge.
        public static string MessagesError(List<string> users, List<AccountData> data, bool multi)
        {
            var lines = new List<string>();
            for (int i = 0; i < data.Count && lines.Count < 2; i++)
            {
                var d = data[i];
                if (d.Error.Length > 0 || d.MessagesError.Length == 0) continue;
                lines.Add(multi && i < users.Count ? Texte.FehlerMitteilungenZeileKonto(users[i], d.MessagesError) : Texte.FehlerMitteilungenZeile(d.MessagesError));
            }
            return string.Join("\n", lines.ToArray());
        }

        /// Das Wichtigste aller angegebenen Kinder in einer Liste (max. limit Einträge):
        /// Nachrichten des Tages und ungelesene Mitteilungen, Stundenplanänderungen heute bis +3 Tage,
        /// Tests heute bis +14 Tage, offene Hausübungen fällig heute bis +3 Tage, Klassenbucheinträge und
        /// Abwesenheiten der letzten 7 Tage.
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
                    outList.Add(new OverviewItem(t, 0, 1, "message", m.Subject, m.Sender.Length > 0 ? Texte.UebersichtVonAbsender(m.Sender) : "", ""));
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
                        ? (l.PeriodFrom == l.PeriodTo || l.PeriodTo.Length == 0 ? Texte.UebersichtStundeEine(l.PeriodFrom) : Texte.UebersichtStundeBereich(l.PeriodFrom, l.PeriodTo))
                        : Timetable.Hhmm(l.Start);
                    string detail = Timetable.LessonTag(l, Texte.TagRaumaenderung);
                    if (l.TeacherChanged && l.TeacherOrg.Length > 0)
                        detail += " " + Texte.UebersichtVertretungStatt(l.TeacherLong.Length > 0 ? l.TeacherLong : l.Teacher, l.TeacherOrg);
                    else if (l.RoomChanged && l.Room.Length > 0)
                        detail += " " + (l.RoomOrg.Length > 0 && l.RoomOrg != l.Room ? Texte.UebersichtRaumStatt(l.Room, l.RoomOrg) : Texte.UebersichtRaum(l.Room));
                    outList.Add(new OverviewItem(l.Date, l.Start, l.Cancelled ? 2 : 3, l.Cancelled ? "cancel" : "change",
                        DayLabel(l.Date, today) + " " + per + " " + (l.SubjectLong.Length > 0 ? l.SubjectLong : l.Subject), detail, who));
                }
                foreach (var e in ExamsView(cd.Exams, today))
                {
                    if (e.Date > examHorizon) break;
                    outList.Add(new OverviewItem(e.Date, e.Start, 2, "exam", ((e.Kind.Length > 0 ? e.Kind : Texte.UebersichtTestVorgabe) + " " + e.Subject).Trim(),
                        DayLabel(e.Date, today) + (e.Start != 0 ? ", " + Timetable.Hhmm(e.Start) : "") + (e.Text.Length > 0 ? " · " + e.Text : ""), who));
                }
                foreach (var h in cd.Homework)
                {
                    if (h.Completed || h.DueDate < t || h.DueDate > horizon) continue;
                    outList.Add(new OverviewItem(h.DueDate, 0, 3, "homework", Texte.UebersichtHausuebungTitel(h.Subject).Trim(),
                        Texte.UebersichtHausuebungDetail(DayLabel(h.DueDate, today), h.Text), who));
                }
                foreach (var c in cd.Classreg)
                {
                    if (c.Date < regFrom) continue;
                    string title = c.Kind == "absence" ? Texte.AbwesenheitAbwesend : c.Kind == "late" ? Texte.UebersichtVerspaetet : Texte.UebersichtKlassenbucheintrag;
                    string detail = Texte.UebersichtEintragDetail(DayLabel(c.Date, today), c.Title) + (c.Subject.Length > 0 ? " " + Texte.UebersichtFachKlammer(c.Subject) : "");
                    if (c.Kind != "entry" && c.Status.Length > 0) detail += " " + Texte.UebersichtStatus(c.Status);
                    outList.Add(new OverviewItem(c.Date, c.Start, 4, c.Kind == "entry" ? "entry" : "absence", title, detail, who));
                }
            }
            // Zukünftiges/Heutiges nach Datum aufsteigend, Vergangenes (Klassenbucheinträge, Abwesenheiten) danach, neueste zuerst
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
