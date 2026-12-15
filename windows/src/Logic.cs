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

        /// Fach: kurz („M“) oder lang („Mathematik“), jeweils mit dem anderen als Ersatz.
        public static string LessonSubject(Lesson l, bool shortNames)
        {
            return shortNames ? (l.Subject.Length > 0 ? l.Subject : l.SubjectLong) : (l.SubjectLong.Length > 0 ? l.SubjectLong : l.Subject);
        }

        /// Kompakte Zeile einer Stunde (nach Merge). grid: hat der Tag Stundennummern – sonst entfällt die Spalte.
        /// Laufend und vergangen gibt es nur am heutigen Tag.
        public static CompactLine Compact(Lesson l, DateTime now, bool shortNames, bool grid)
        {
            int nowMin = now.Hour * 60 + now.Minute;
            bool today = l.Date == UntisClient.ToUntisDate(now.Date);
            bool current = today && Minutes(l.Start) <= nowMin && nowMin < Minutes(l.End);
            bool past = today && nowMin >= Minutes(l.End);
            string tag = LessonTag(l, Texte.TagRaumaenderung);
            var c = new CompactLine();
            if (grid) c.Period = l.PeriodTo.Length == 0 || l.PeriodTo == l.PeriodFrom ? l.PeriodFrom : Texte.VonBis(l.PeriodFrom, l.PeriodTo);
            c.Time = Texte.VonBis(Hhmm(l.Start), Hhmm(l.End));
            c.Subject = LessonSubject(l, shortNames);
            c.SubjectTone = l.Cancelled ? Tone.Cancel : Tone.None;
            c.Strike = l.Cancelled;
            c.Room = l.Room.Length > 0 ? l.Room : l.RoomLong;
            c.RoomTone = l.RoomChanged && !l.Cancelled ? Tone.Change : Tone.None;
            c.Pill = tag == Texte.TagRaumaenderung ? Texte.StundeMarkeRaumKurz : tag;
            c.PillTone = l.Cancelled ? Tone.Cancel : l.Exam ? Tone.Exam : tag.Length > 0 ? Tone.Change : Tone.None;
            c.Bar = l.Cancelled ? Tone.Cancel : l.Exam ? Tone.Exam : l.Changed ? Tone.Change : current ? Tone.Accent : Tone.None;
            c.Current = current;
            c.Faded = past || l.Cancelled;
            return c;
        }

        /// Welche Stunde bei knappem Platz oben stehen soll (Index in DayView.Lessons): am heutigen Tag die laufende, in einer
        /// Pause die nächste, vor Beginn die erste; nach der letzten Stunde und an jedem anderen Tag die erste.
        public static int LessonFocus(List<Lesson> lessons, DateTime now)
        {
            int today = UntisClient.ToUntisDate(now.Date);
            int nowMin = now.Hour * 60 + now.Minute;
            for (int i = 0; i < lessons.Count; i++)
                if (lessons[i].Date == today && nowMin < Minutes(lessons[i].End)) return i;
            return 0;
        }

        /// Erste gezeigte Stunde, wenn nur capacity Stunden passen: LessonFocus oben, aber nie weiter, als dass die letzte
        /// Stunde noch unten steht (wie ein Scrollen bis zum Ende der Liste); passt alles, 0.
        public static int FirstVisible(List<Lesson> lessons, DateTime now, int capacity)
        {
            int n = lessons.Count;
            if (capacity <= 0 || n <= capacity) return 0;
            return Math.Min(LessonFocus(lessons, now), n - capacity);
        }

        /// Marke einer Stunde („Entfall“, „Prüfung“, …); roomTag ist der Text bei geänderter Raum (Pill: kurz, Übersicht: lang).
        public static string LessonTag(Lesson l, string roomTag)
        {
            return l.Cancelled ? Texte.TagEntfall : l.Exam ? Texte.TagPruefung : l.TeacherChanged ? Texte.TagVertretung
                 : l.RoomChanged ? roomTag : l.Irregular ? Texte.TagAenderung : "";
        }
    }

    /// Die eine Zeile einer Stunde in der kompakten Sicht (Einstellung „Kompakt – eine Zeile je Stunde“, compact_line in
    /// linux/untis.py): Nummer, Uhrzeit „von–bis“, Fach, Raum, bei einer Änderung die Pill. Farben als Tone.
    public class CompactLine
    {
        public string Period = "", Time = "", Subject = "", Room = "", Pill = "";
        public Tone SubjectTone = Tone.None, RoomTone = Tone.None, PillTone = Tone.None, Bar = Tone.None;
        public bool Strike, Current, Faded;

        public override bool Equals(object o)
        {
            var c = o as CompactLine;
            return c != null && Period == c.Period && Time == c.Time && Subject == c.Subject && Room == c.Room && Pill == c.Pill
                && SubjectTone == c.SubjectTone && RoomTone == c.RoomTone && PillTone == c.PillTone && Bar == c.Bar
                && Strike == c.Strike && Current == c.Current && Faded == c.Faded;
        }
        public override int GetHashCode() { return Time.GetHashCode() ^ Subject.GetHashCode(); }
        public override string ToString()
        {
            return string.Join("|", new string[] { Period, Time, Subject, SubjectTone.ToString(), Strike.ToString(), Room, RoomTone.ToString(),
                Pill, PillTone.ToString(), Bar.ToString(), Current.ToString(), Faded.ToString() });
        }
    }

    /// Eine Zeile des Widgets „Nächste Stunde“ (NextRow in linux/untis.py). Key: now (Jetzt), pause, next (Dann), after (Danach).
    /// Sign (✗ bei Entfall, ⇄ bei einer Änderung) steht immer mit dem Wort in Change (Grundsatz 3). Date yyyymmdd, Start und End hmm
    /// (bei der Pause: Date heute, Start der Beginn der nächsten Stunde, End 0).
    public class NextRow
    {
        public string Key = "", Label = "", Subject = "", Teacher = "", Room = "", RoomAccent = "", Sign = "", Change = "", When = "";
        public bool Strike;
        public int Date, Start, End;

        public override bool Equals(object o) { var r = o as NextRow; return r != null && ToString() == r.ToString(); }
        public override int GetHashCode() { return Key.GetHashCode() ^ Start; }
        public override string ToString()
        {
            return string.Join("|", new string[] { Key, Label, Subject, Teacher, Room, RoomAccent, Strike.ToString(), Sign, Change, When,
                Date.ToString(), Start.ToString(), End.ToString() });
        }
    }

    /// Was „Nächste Stunde“ zeigt (NextView in linux/untis.py). State: before, now, pause, after, none. Head: Überschrift bei after und
    /// none, sonst "". Stand: „Stand 09:12“ (leer ohne Abruf), StandOld: ab dem Vortag.
    public class NextView
    {
        public string State = "", Head = "", Stand = "";
        public bool StandOld;
        public List<NextRow> Rows = new List<NextRow>();

        public bool SameShown(NextView o)
        {
            if (o == null || State != o.State || Head != o.Head || Rows.Count != o.Rows.Count) return false;
            for (int i = 0; i < Rows.Count; i++) if (!Rows[i].Equals(o.Rows[i])) return false;
            return true;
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
        /// bei gesperrten Bereichen eine Zeile mit 3 Leerzeichen Einzug in der Reihenfolge der Sammel-Liste, unbekannte Schlüssel danach),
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

        /// Bereiche (Sammelwidget, Schlüssel in ChildData.Errors). Begriffe wie in WebUntis:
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
                case "next": return Texte.BereichNaechsteStunde;
            }
            return s;
        }

        /// Bereiche des Sammelwidgets in fester Reihenfolge; unbekannte fallen weg, keiner = alle.
        public static List<string> ShownSections(List<string> sections)
        {
            var list = new List<string>();
            foreach (string s in Sections) if (sections != null && sections.Contains(s)) list.Add(s);
            if (list.Count == 0) list.AddRange(Sections);
            return list;
        }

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

        /// Einen Bereich an- oder abwählen; mindestens einer bleibt. Alle gewählt → leer (= alle).
        public static List<string> ToggleSection(List<string> sections, string section)
        {
            var chosen = ShownSections(sections);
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

        /// So weit zurück zeigt die Einstellung „Überfällige Hausübungen zeigen“ (= der Abruf, HomeworkFrom).
        public const int HomeworkOverdueDays = -UntisClient.HomeworkFrom;

        /// Überfällig: nicht erledigt und der Termin liegt vor heute. WebUntis hat dafür kein eigenes Feld (nur completed und
        /// dueDate, docs/entwicklung/schnittstellen.md); „überfällig“ ist abgeleitet.
        public static bool HomeworkOverdue(Homework h, DateTime today) { return !h.Completed && h.DueDate < U(today); }

        /// Orange: nicht erledigt und bis morgen fällig (auch überfällig).
        public static bool HomeworkDueSoon(Homework h, DateTime today) { return !h.Completed && h.DueDate <= U(today.AddDays(1)); }

        /// Farbe einer Hausübung in der Liste: überfällig "red", bis morgen fällig "orange", sonst "".
        public static string HomeworkAccent(Homework h, DateTime today)
        {
            return HomeworkOverdue(h, today) ? "red" : HomeworkDueSoon(h, today) ? "orange" : "";
        }

        public static List<Homework> HomeworkView(List<Homework> hw, DateTime today) { return HomeworkView(hw, today, false); }

        /// Offene Hausübungen ab heute (nach Fälligkeit), danach erledigte der nächsten Tage. overdue (Einstellung des Widgets):
        /// zuerst die überfälligen der letzten HomeworkOverdueDays Tage.
        public static List<Homework> HomeworkView(List<Homework> hw, DateTime today, bool overdue)
        {
            int t = U(today), first = U(today.AddDays(-HomeworkOverdueDays));
            var late = new List<Homework>(); var open = new List<Homework>(); var done = new List<Homework>();
            foreach (var h in hw)
            {
                if (h.DueDate >= t) (h.Completed ? done : open).Add(h);
                else if (overdue && HomeworkOverdue(h, today) && h.DueDate >= first) late.Add(h);
            }
            Comparison<Homework> cmp = delegate (Homework a, Homework b)
            {
                int c = a.DueDate.CompareTo(b.DueDate);
                return c != 0 ? c : string.CompareOrdinal(a.Subject, b.Subject);
            };
            Timetable.StableSort(late, cmp);
            Timetable.StableSort(open, cmp);
            Timetable.StableSort(done, cmp);
            late.AddRange(open);
            late.AddRange(done);
            return late;
        }

        // ------------------------------------------------------------ Nächste Stunde
        /// Der Stand-Text aller Widgets (stand_text in linux/untis.py): heute „Stand 09:12“, gestern „Stand gestern 16:30“, früher
        /// „Stand 12.12. 16:30“ – nach Kalendertagen von now, nicht nach 24 Stunden; ein Abruf in der Zukunft zählt als heute; ohne Abruf "".
        /// fromYesterday: der Abruf ist von gestern oder älter.
        public static string StandText(DateTime? fetched, DateTime now, out bool fromYesterday)
        {
            fromYesterday = false;
            if (!fetched.HasValue) return "";
            DateTime f = fetched.Value;
            int diff = (int)(now.Date - f.Date).TotalDays;
            if (diff <= 0) return Texte.StatusStand(f.ToString("HH:mm", CultureInfo.InvariantCulture));
            fromYesterday = true;
            if (diff == 1) return Texte.StatusStandGestern(f.ToString("HH:mm", CultureInfo.InvariantCulture));
            return Texte.StatusStand(f.ToString("dd.MM. HH:mm", CultureInfo.InvariantCulture));
        }

        /// Der Stand-Text eines Widgets ohne den zweiten Wert.
        public static string StandText(DateTime? fetched, DateTime now) { bool old; return StandText(fetched, now, out old); }

        static string LessonPeriod(Lesson l)
        {
            if (l.PeriodFrom.Length == 0) return "";
            return l.PeriodTo.Length == 0 || l.PeriodTo == l.PeriodFrom ? l.PeriodFrom : Texte.VonBis(l.PeriodFrom, l.PeriodTo);
        }

        /// Zeichen und Wort einer Stunde: Entfall, sonst die Änderungen (Raum, Lehrkraft, sonst „Änderung“, mit „, “); ohne Änderung leer.
        static void LessonChange(Lesson l, out string sign, out string word)
        {
            sign = word = "";
            if (l.Cancelled) { sign = Texte.SymbolEntfall; word = Texte.TagEntfall; return; }
            var parts = new List<string>();
            string room = l.Room.Length > 0 ? l.Room : l.RoomLong;
            if (l.RoomChanged)
                parts.Add(l.RoomOrg.Length > 0 && l.RoomOrg != room && room.Length > 0 ? Texte.NaechsteRaumStatt(room, l.RoomOrg) : Texte.TagRaumaenderung);
            if (l.TeacherChanged)
                parts.Add(l.TeacherOrg.Length > 0 ? Texte.NaechsteVertretungStatt(l.TeacherOrg) : Texte.TagVertretung);
            if (parts.Count == 0 && l.Irregular) parts.Add(Texte.TagAenderung);
            if (parts.Count == 0) return;
            sign = Texte.SymbolAenderung;
            word = string.Join(", ", parts.ToArray());
        }

        public static NextView NextLesson(List<Lesson> lessons, DateTime now) { return NextLesson(lessons, now, false, null); }

        /// Das Widget „Nächste Stunde“ (next_lesson in linux/untis.py): Jetzt, Pause, Dann und Danach aus den Stunden und der Uhrzeit,
        /// ohne neuen Abruf. Nur Tage mit mindestens einer stattfindenden Stunde zählen als Schultag; der heutige endet mit der letzten
        /// stattfindenden Stunde. Dann ist die nächste Stunde in der Zeit, auch wenn sie entfällt; Danach die folgende desselben Tages –
        /// entfällt Dann, die nächste, die stattfindet. fetched: Zeitpunkt des letzten Abrufs (für den Stand).
        public static NextView NextLesson(List<Lesson> lessons, DateTime now, bool shortNames, DateTime? fetched)
        {
            int today = U(now.Date), nowMin = now.Hour * 60 + now.Minute;
            var future = new List<Lesson>();
            foreach (var l in lessons) if (l.Date >= today) future.Add(l);
            var byDate = new SortedDictionary<int, List<Lesson>>();
            foreach (var l in Timetable.Merge(future))
            {
                List<Lesson> list;
                if (!byDate.TryGetValue(l.Date, out list)) { list = new List<Lesson>(); byDate[l.Date] = list; }
                list.Add(l);
            }
            var days = new List<int>();   // Schultage: mindestens eine stattfindende Stunde
            foreach (var kv in byDate)
                foreach (var l in kv.Value) if (!l.Cancelled) { days.Add(kv.Key); break; }
            var todayLessons = days.Contains(today) ? byDate[today] : new List<Lesson>();
            var active = new List<Lesson>();
            foreach (var l in todayLessons) if (!l.Cancelled) active.Add(l);
            int lastEnd = -1, firstStart = int.MaxValue;
            foreach (var l in active) { lastEnd = Math.Max(lastEnd, Timetable.Minutes(l.End)); firstStart = Math.Min(firstStart, Timetable.Minutes(l.Start)); }
            bool over = active.Count > 0 && nowMin >= lastEnd;
            var ahead = new List<Lesson>();   // was noch nicht begonnen hat, in der Zeit
            foreach (int d in days)
            {
                if (d == today && over) continue;
                foreach (var l in byDate[d]) if (d > today || Timetable.Minutes(l.Start) > nowMin) ahead.Add(l);
            }
            var view = new NextView();
            view.Stand = StandText(fetched, now, out view.StandOld);

            Func<string, string, Lesson, string, NextRow> row = delegate (string key, string label, Lesson l, string when)
            {
                var r = new NextRow();
                r.Key = key; r.Label = label;
                r.Subject = Timetable.LessonSubject(l, shortNames);
                r.Teacher = shortNames ? (l.Teacher.Length > 0 ? l.Teacher : l.TeacherLong) : (l.TeacherLong.Length > 0 ? l.TeacherLong : l.Teacher);
                r.Room = l.Room.Length > 0 ? l.Room : l.RoomLong;
                r.RoomAccent = l.RoomChanged && !l.Cancelled ? "change" : "";
                r.Strike = l.Cancelled;
                LessonChange(l, out r.Sign, out r.Change);
                r.When = when; r.Date = l.Date; r.Start = l.Start; r.End = l.End;
                return r;
            };
            // Wann eine kommende Stunde beginnt, wo das nicht aus dem Zusammenhang folgt: an einem anderen Tag und vor der Schule
            Func<Lesson, bool, string> whenAhead = delegate (Lesson l, bool before)
            {
                string nr = LessonPeriod(l);
                if (l.Date != today) return Texte.NaechsteTagBeginn(DayLabel(l.Date, now.Date), Timetable.Hhmm(l.Start));
                if (before) return nr.Length > 0 ? Texte.NaechsteStundeBeginn(nr, Timetable.Hhmm(l.Start)) : Timetable.Hhmm(l.Start);
                return "";
            };
            Func<bool, List<NextRow>> following = delegate (bool before)
            {
                var rows = new List<NextRow>();
                if (ahead.Count == 0) return rows;
                Lesson first = ahead[0];
                rows.Add(row("next", Texte.NaechsteDann, first, whenAhead(first, before)));
                Lesson second = null;
                for (int i = 1; i < ahead.Count; i++)
                {
                    if (ahead[i].Date != first.Date) continue;
                    if (first.Cancelled && ahead[i].Cancelled) continue;   // entfällt Dann, die nächste stattfindende desselben Tages
                    second = ahead[i];
                    break;
                }
                if (second != null) rows.Add(row("after", Texte.NaechsteDanach, second, whenAhead(second, before)));
                return rows;
            };

            if (todayLessons.Count == 0 || over)
            {
                if (todayLessons.Count > 0) { view.State = "after"; view.Head = Texte.NaechsteSchluss; view.Rows = following(false); }   // heute war Schule, nun ist sie aus
                else if (ahead.Count > 0) { view.State = "none"; view.Head = Texte.NaechsteKeineStundenBis(DayLabel(ahead[0].Date, now.Date)); view.Rows = following(false); }
                else { view.State = "none"; view.Head = Texte.LeerStundenplan; }
                return view;
            }
            Lesson current = null;
            foreach (var l in active) if (Timetable.Minutes(l.Start) <= nowMin && nowMin < Timetable.Minutes(l.End)) { current = l; break; }
            if (current != null)
            {
                string nr = LessonPeriod(current), until = Timetable.Hhmm(current.End);
                view.State = "now";
                view.Rows.Add(row("now", Texte.NaechsteJetzt, current, nr.Length > 0 ? Texte.NaechsteStundeBis(nr, until) : Texte.NaechsteBis(until)));
                view.Rows.AddRange(following(false));
                return view;
            }
            if (nowMin < firstStart) { view.State = "before"; view.Rows = following(true); return view; }
            Lesson resume = null;   // heute läuft noch eine, sonst wäre der Tag aus
            foreach (var l in ahead) if (!l.Cancelled) { resume = l; break; }
            var pause = new NextRow();
            pause.Key = "pause"; pause.Label = Texte.NaechstePause; pause.When = Texte.NaechsteBis(Timetable.Hhmm(resume.Start));
            pause.Date = today; pause.Start = resume.Start;
            view.State = "pause";
            view.Rows.Add(pause);
            view.Rows.AddRange(following(false));
            return view;
        }

        /// Wann sich NextLesson das nächste Mal ändert, ohne neue Daten (next_change in linux/untis.py): der erste Beginn oder das Ende
        /// einer Stunde von heute, nach dem Zustand, Überschrift oder Zeilen anders sind, sonst Mitternacht („morgen“ und „Stand gestern“
        /// wechseln dann). Ein Wechsel gilt ab der vollen Minute; Sekunden zählen nicht.
        public static DateTime NextChange(List<Lesson> lessons, DateTime now)
        {
            DateTime today = now.Date, midnight = today.AddDays(1);
            DateTime minute = today.AddHours(now.Hour).AddMinutes(now.Minute);
            int todayU = U(today);
            NextView basis = NextLesson(lessons, now);
            var marks = new List<DateTime>();
            foreach (var l in lessons)
            {
                if (l.Date != todayU) continue;
                foreach (int h in new int[] { l.Start, l.End })
                {
                    DateTime at = today.AddHours(h / 100).AddMinutes(h % 100);
                    if (!marks.Contains(at)) marks.Add(at);
                }
            }
            marks.Sort();
            foreach (var at in marks)
                if (at > minute && at < midnight && !NextLesson(lessons, at).SameShown(basis)) return at;
            return midnight;
        }

        // ------------------------------------------------------------ Kind einer Widget-Einstellung

        /// Zeigt die Einstellung die Auswahl des Kindes? Nicht bei genau einem Kind über alle Zugänge (Schlüssel „konto:schülerId“).
        public static bool KidChoiceShown(List<string> kidKeys) { return kidKeys.Count != 1; }

        /// Kind eines Widgets: bei genau einem Kind dieses, bei jedem Widget (auch mit „alle“ oder anderem Kind gespeichert; beim
        /// Anlegen und bei jeder Anzeige); sonst das gespeicherte (stored) oder alle. "" = alle Kinder (wie WidgetDef.ChildKey).
        public static string KidForWidget(List<string> kidKeys, string stored)
        {
            if (kidKeys.Count == 1) return kidKeys[0];
            return stored ?? "";
        }

        /// Letzter Tag von „dieser Woche“ (Sonntag); am Samstag und Sonntag zählt schon die kommende Woche (docs/DESIGN.md).
        public static DateTime SchoolWeekEnd(DateTime today)
        {
            int wd = ((int)today.DayOfWeek + 6) % 7;   // Montag = 0
            return today.Date.AddDays(wd < 5 ? 6 - wd : 6 - wd + 7);
        }

        /// Der Freitag von „bis Freitag“: der dieser Woche, ab Samstag der der kommenden Woche.
        public static DateTime SchoolFriday(DateTime today)
        {
            int wd = ((int)today.DayOfWeek + 6) % 7;
            return today.Date.AddDays(wd < 5 ? 4 - wd : 4 - wd + 7);
        }

        /// Tests in kleiner Größe: der nächste Test (der erste von ExamsView) oder null, und die Zahl der Tests dieser Woche (der nächste mitgezählt).
        public static Exam ExamsWeek(List<Exam> exams, DateTime today, out int count)
        {
            var view = ExamsView(exams, today);
            int end = U(SchoolWeekEnd(today));
            count = 0;
            foreach (var e in view) if (e.Date <= end) count++;
            return view.Count > 0 ? view[0] : null;
        }

        /// Hausübungen in kleiner Größe: die offenen bis morgen (wie HomeworkView) und die Zahl der offenen danach bis Freitag.
        public static List<Homework> HomeworkSoon(List<Homework> hw, DateTime today, bool overdue, out int untilFriday)
        {
            int tomorrow = U(today.AddDays(1)), friday = U(SchoolFriday(today));
            var soon = new List<Homework>();
            untilFriday = 0;
            foreach (var h in HomeworkView(hw, today, overdue))
            {
                if (h.Completed) continue;
                if (h.DueDate <= tomorrow) soon.Add(h);
                else if (h.DueDate <= friday) untilFriday++;
            }
            return soon;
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

        /// Einstellungen je Widget „Entschuldigte ausblenden“ und „Gelesene ausblenden“: nach so vielen Tagen, 0 = nie.
        public static readonly int[] HideChoices = { 3, 7, 14, 0 };
        public const int HideExcusedDays = 7;   // Vorgabe bei Abwesenheiten, auch wenn die Einstellung fehlt
        public const int HideReadDays = 14;     // Vorgabe bei Mitteilungen, auch wenn die Einstellung fehlt

        /// Gespeicherter Wert einer Einstellung „… ausblenden“; steht er nicht zur Wahl, gilt die Vorgabe.
        public static int HideDays(int value, int fallback) { return Array.IndexOf(HideChoices, value) >= 0 ? value : fallback; }

        /// Klassenbucheinträge (entries = true) oder Abwesenheiten und Verspätungen (entries = false)
        /// der letzten days Tage, neueste zuerst. hideExcused (Einstellung des Widgets, 0 = nie): entschuldigte
        /// Abwesenheiten und Verspätungen, deren Datum vor heute − hideExcused Tagen liegt, fallen weg. Offene, solche
        /// ohne Angabe und Klassenbucheinträge bleiben.
        public static List<ClassregItem> ClassregView(List<ClassregItem> items, DateTime today, int days, bool entries, int hideExcused = 0)
        {
            int t = U(today.AddDays(-days));
            int old = hideExcused > 0 && !entries ? U(today.AddDays(-hideExcused)) : 0;
            var list = new List<ClassregItem>();
            foreach (var c in items)
                if (c.Date >= t && (c.Kind == "entry") == entries && !(c.Excused == true && c.Date < old)) list.Add(c);
            Timetable.StableSort(list, delegate (ClassregItem a, ClassregItem b)
            {
                int c = b.Date.CompareTo(a.Date);
                return c != 0 ? c : b.Start.CompareTo(a.Start);
            });
            return list;
        }

        /// Nachrichten des Tages zuerst, dann Mitteilungen neueste zuerst: ungelesene immer,
        /// gelesene der letzten days Tage; doppelte (Art, Id) nur einmal. hideRead (Einstellung des Widgets, 0 = nie):
        /// gelesene Mitteilungen, deren Datum vor heute − hideRead Tagen liegt, fallen weg (WebUntis nennt kein
        /// Lesedatum). Ungelesene und Nachrichten des Tages bleiben.
        public static List<MessageItem> MessagesView(List<MessageItem> messages, DateTime today, int days, int hideRead = 0)
        {
            int t = U(today.AddDays(-days));
            int old = hideRead > 0 ? U(today.AddDays(-hideRead)) : 0;
            var list = new List<MessageItem>();
            var seen = new HashSet<string>();
            foreach (var m in messages)
            {
                bool hidden = m.Kind == "message" && !m.Unread && m.Date < old;
                if ((m.Kind == "news" || m.Unread || m.Date >= t) && !hidden && seen.Add(m.Kind + ":" + m.Id)) list.Add(m);
            }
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

        /// Abwesenheiten und Verspätungen der letzten 30 Tage; nicht entschuldigte in Rot. hideExcused: Tage, 0 = nie.
        public static List<ListRow> AbsenceRows(List<ClassregItem> items, DateTime today, int limit, int hideExcused = HideExcusedDays)
        {
            var list = new List<ListRow>();
            foreach (var c in ClassregView(items, today, 30, false, hideExcused))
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
        public static List<ListRow> MessageRows(List<MessageItem> messages, DateTime today, int limit, int hideRead = HideReadDays)
        {
            var list = new List<ListRow>();
            foreach (var m in MessagesView(messages, today, 30, hideRead))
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
