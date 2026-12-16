// Stundenplan-Widget für Windows – was ein Widget zeigt, unabhängig von WinForms (wie Present.kt und Present.swift).
using System;
using System.Collections.Generic;

namespace StundenplanWidget
{
    /// Ein Kind aus einem Zugang, mit Anzeigename.
    public class Kid
    {
        public Account Acc;
        public ChildData Data;
        public string Name = "";
        public string Key { get { return Acc.Id + ":" + Data.Child.Id; } }
        public string FirstName { get { string f = Views.FirstName(Name); return f.Length > 0 ? f : Name; } }
    }

    /// Was alle Widgets zusammen wissen: die Einstellungen, die letzten Daten je Zugang und ob gerade geladen wird.
    public class Board
    {
        public Config Cfg;
        public readonly Dictionary<string, AccountData> States = new Dictionary<string, AccountData>();
        public bool Loading;

        public Board(Config cfg) { Cfg = cfg; }

        public AccountData State(Account a)
        {
            AccountData d;
            if (!States.TryGetValue(a.Id, out d)) { d = new AccountData(); States[a.Id] = d; }
            return d;
        }

        public List<Kid> AllKids()
        {
            var list = new List<Kid>();
            foreach (var a in Cfg.Accounts)
                foreach (var cd in State(a).Children)
                {
                    var k = new Kid();
                    k.Acc = a; k.Data = cd;
                    string alias;
                    k.Name = Cfg.Aliases.TryGetValue(a.Id + ":" + cd.Child.Id, out alias) && alias.Length > 0 ? alias : cd.Child.Name;
                    list.Add(k);
                }
            return list;
        }

        /// "" = alle Kinder, sonst das eine gewählte (leer, wenn es nicht/noch nicht da ist).
        public List<Kid> KidsFor(WidgetDef w)
        {
            var all = AllKids();
            if (all.Count == 1) return all;   // genau ein Kind: dieses, was auch gespeichert ist (Views.KidForWidget)
            if (w.ChildKey.Length == 0) return all;
            var list = new List<Kid>();
            foreach (var k in all) if (k.Key == w.ChildKey) list.Add(k);
            return list;
        }

        /// Design „Jahreszeiten & Feste“ für die angezeigten Kinder.
        public ThemeState ThemeFor(List<Kid> shown, DateTime now)
        {
            var bdays = new List<KeyValuePair<string, string>>();
            foreach (var k in shown)
            {
                string b;
                if (Cfg.Birthdays.TryGetValue(k.Key, out b) && b.Length > 0) bdays.Add(new KeyValuePair<string, string>(k.Name, b));
            }
            return Feste.ThemeFor(now, Cfg.ThemeSettings(), bdays);
        }
    }

    // ------------------------------------------------------------ Was ein Widget zeigt (ohne Farben, Schriften, Pixel)

    /// Farbe nach ihrem Zweck (tokens.json); der Painter setzt die Palette des Designs ein.
    public enum Tone { None, Ink, Muted, Accent, Cancel, Change, Exam }

    /// Ein Eintrag einer Liste: Markierung (Balken) | links | Symbol Titel …… rechts / Detail.
    public class Entry
    {
        public Tone Bar = Tone.None;
        public string Left = "", Symbol = "", Title = "", Right = "", Detail = "";
        public Tone LeftTone = Tone.Muted, SymbolTone = Tone.Muted, TitleTone = Tone.Ink, RightTone = Tone.Muted, DetailTone = Tone.Muted;
        public bool Faded;   // erledigt: alles zurückgenommen
        /// Drei Zeilen untereinander statt einer: links (der Tag), Titel (das Fach, ungekürzt), Detail (die Art, wenn Platz ist). Tests in der kleinen Karte.
        public bool Stacked;
    }

    /// Eine Stunde im Stundenplan. Compact (Einstellung „Kompakt – eine Zeile je Stunde“): eine einzige Zeile, Start trägt
    /// „von–bis“, End und Detail sind leer.
    public class LessonLine
    {
        public bool Compact;
        public string Period = "", Start = "", End = "", Room = "", Subject = "", Detail = "", Pill = "";
        public bool IsNow, Dim, Strike;   // läuft jetzt; vorbei oder entfallen (zurückgenommen); Fach durchgestrichen
        public Tone Bar = Tone.None, RoomTone = Tone.Muted, DetailTone = Tone.Muted, PillTone = Tone.Change;
        public Tone SubjectTone = Tone.Ink;   // Entfall: das Fach in cancel, auch bei einer vergangenen Stunde (RFE-3, wie Linux)
    }

    /// Eine Zeile von „Nächste Stunde“: Jetzt, Pause, Dann oder Danach. Zeile 1: Name | Fach Lehrkraft …… Raum; darunter Zeit und
    /// Änderung (Zeichen immer mit Wort, Grundsatz 3). Die Pause hat nur ihren Zeitraum in der ersten Zeile.
    public class NextLine
    {
        public string Label = "", Subject = "", Teacher = "", Room = "", When = "", Change = "";
        /// Zeit in Kürze für die kleine Karte (wie `whenShort` am iPhone): bei „Jetzt“ „bis 10:35“, sonst wie When.
        public string WhenShort = "";
        public bool IsNow, Strike, IsPause;
        public Tone Bar = Tone.None, LabelTone = Tone.Muted, SubjectTone = Tone.Ink, RoomTone = Tone.Muted, ChangeTone = Tone.Change;
    }

    /// Ein Abschnitt unter dem Kopf: Stunden, Einträge oder nur ein Hinweis.
    public class Block
    {
        public string Heading = "";       // nur beim Sammelwidget als Liste
        public List<LessonLine> Lessons;  // Stundenplan, sonst null
        public List<Entry> Entries;       // Liste, sonst null
        public List<NextLine> Next;       // Nächste Stunde, sonst null
        public string NextHead = "";      // Überschrift über den Zeilen („Schluss für heute“, „Keine Stunden bis morgen“)
        public bool Grid;                 // Stundennummer-Spalte
        public int Focus = -1;            // Stundenplan von heute: Index der Stunde, die bei knappem Platz oben stehen soll (Timetable.LessonFocus)
        public int Total;                 // Zahl der Einträge vor dem Kürzen (Sammelwidget als Liste)
        public int More;                  // so viele weitere fielen weg: „+ N weitere“ (Sammelwidget als Liste)
        public string Footer = "";        // Zeile unter der Liste, die nie wegfällt (kleine Karte: „2 diese Woche“, „1 bis Freitag“)
        public string Empty = "";         // Hinweis, wenn nichts da ist ("" = keiner)
        public Tone EmptyTone = Tone.Muted;
        public string Error = "";         // Fehlerzeile unter dem Hinweis bzw. der Liste des Abschnitts (TD-54)
    }

    /// Alles, was ein Widget zu einem Zeitpunkt zeigt (Name nicht Screen: das gibt es in WinForms). Der Painter zeichnet es, Present.Build rechnet es.
    public class Shown
    {
        public string Title = "", Right = "";
        public bool TitleVivid;          // Titel in der Akzentfarbe (Farbvorlage, Jahreszeit)
        public bool Decorated;           // Jahreszeit, Fest oder Vorlage ist aktiv
        public string Ornament = "";
        public int KidIndex;             // das gezeigte Kind (auf die Zahl der Kinder umgerechnet)
        public bool ShowKid, Switchable;
        public string KidName = "";
        public int KidPos, KidCount;     // „n/m“ mit Pfeilen, wenn Switchable
        public string NamesLine = "";    // Übersicht und Mitteilungen: Vornamen der gezeigten Kinder
        public bool ListMode;            // Sammelwidget als Liste
        public List<Block> Blocks = new List<Block>();
        public List<string> Errors = new List<string>();   // Fehler der Zugänge (höchstens zwei)
        public string Status = "";
        public bool StatusOld;           // der Stand ist von gestern oder älter (die kleine Karte zeigt ihn nur dann)
    }

    /// Rechnet aus Daten, Einstellungen und Zeit, was ein Widget zeigt (wie Present.kt und Present.swift).
    public static class Present
    {
        static int Mod(int a, int n) { return ((a % n) + n) % n; }

        /// Übersicht und Mitteilungen: alle gewählten Kinder bzw. Zugänge in einer Liste, ohne Wechsel.
        public static bool Together(WidgetDef def) { return def.Kind == "overview" || def.Kind == "messages"; }

        /// Die Kinder, die das Widget gerade zeigt (für Design und Geburtstage).
        public static List<Kid> ShownKids(Board board, WidgetDef def, int kidIndex)
        {
            var kids = board.KidsFor(def);
            if (Together(def) || kids.Count <= 1) return kids;
            var one = new List<Kid>();
            one.Add(kids[Mod(kidIndex, kids.Count)]);
            return one;
        }

        /// Zugänge, deren Stand im Fuß steht: der des gewählten Kindes, sonst alle vollständigen (die Fehler stehen für alle Zugänge).
        public static List<Account> RelevantAccounts(Board board, WidgetDef def)
        {
            var list = new List<Account>();
            if (def.ChildKey.Length > 0)
            {
                var a = board.Cfg.FindAccount(def.ChildKey.Split(':')[0]);
                if (a != null) { list.Add(a); return list; }
            }
            foreach (var a in board.Cfg.Accounts) if (a.IsComplete) list.Add(a);
            return list;
        }

        public static Shown Build(Board board, WidgetDef def, int kidIndex, DateTime now, ThemeState theme)
        {
            var s = new Shown();
            var cfg = board.Cfg;
            DateTime today = now.Date;
            bool overview = def.Kind == "overview", messages = def.Kind == "messages", combined = def.Kind == "all";
            bool together = Together(def);
            s.ListMode = combined;
            string section = def.Kind;
            var kids = cfg.IsComplete ? board.KidsFor(def) : new List<Kid>();
            int total = board.AllKids().Count;
            Kid kid = null;
            if (!together && kids.Count > 0) { kidIndex = Mod(kidIndex, kids.Count); kid = kids[kidIndex]; }
            s.KidIndex = kidIndex;
            s.Switchable = !together && kids.Count > 1;
            s.Ornament = theme.Ornament;
            s.Decorated = theme.Key != "standard";
            s.TitleVivid = Feste.IsVivid(theme.Key);

            // ---- Kopf
            DayView view = null;
            if (overview) { s.Title = Texte.BereichUebersicht; s.Right = Views.DateShort(today); }
            else if (s.ListMode)
            {
                // Mit Kinderzeile (◀ 1/2 ▶) steht im Kopf „Heute“, der Name nur dort; sonst der Vorname
                s.Title = kid == null ? Texte.WidgetSammel : Views.ListTitle(total > 1 || s.Switchable, kid.FirstName);
                s.Right = Views.DateShort(today);
            }
            else if (section == "timetable")
            {
                view = kid != null ? Timetable.PickDay(kid.Data.Lessons, now) : null;
                s.Title = view != null && view.HasDay ? view.Title : Texte.BereichStundenplan;
                s.Right = view != null && view.HasDay ? view.DateText : "";
            }
            else { s.Title = Views.SectionTitle(section); s.Right = Views.DateShort(today); }
            if (!cfg.IsComplete) s.Right = "";

            if (kid != null && (total > 1 || s.Switchable))
            {
                s.ShowKid = true;
                s.KidName = kid.Name;
                s.KidPos = kidIndex + 1; s.KidCount = kids.Count;
            }
            else if ((overview || (messages && def.ChildKey.Length > 0)) && total > 1 && kids.Count > 0 && kids.Count <= 3)
            {
                var names = new List<string>();
                foreach (var k in kids) names.Add(k.FirstName);
                s.NamesLine = string.Join(", ", names.ToArray());
            }

            // ---- Inhalt
            if (!cfg.IsComplete)
                s.Blocks.Add(Note(def.Karte.Length > 0 ? Texte.KarteNichtEingerichtet : Texte.LeerNichtEingerichtet + " " + Texte.HinweisNichtEingerichtet, Tone.Muted));
            else if (overview) s.Blocks.Add(OverviewBlock(board, def, kids, now));
            else if (messages) s.Blocks.Add(MessagesBlock(board, def, kids, today));
            else if (kid == null)
            {
                bool anyData = false;
                foreach (var a in cfg.Accounts) if (board.State(a).HasData) anyData = true;
                s.Blocks.Add(Note(def.ChildKey.Length > 0 && anyData ? KeinKind(def) : Texte.LeerKeineDaten, Tone.Muted));
            }
            else if (s.ListMode) ListBlocks(s, board, def, kid, now, today);
            else s.Blocks.Add(SectionBlock(board, def, section, kid, view, now, today, 12));

            // ---- Fuß: Fehler der Zugänge und Stand
            DateTime oldest = DateTime.MaxValue;
            foreach (var a in RelevantAccounts(board, def))
            {
                var st = board.State(a);
                if (st.HasData && st.FetchedAt < oldest) oldest = st.FetchedAt;
            }
            // Die Fehler stammen von allen Zugängen, nicht nur von den gezeigten: ein kaputter Zugang fällt in jedem Widget auf (TD-54)
            foreach (var a in cfg.Accounts)
            {
                var st = board.State(a);
                if (st.Error.Length == 0 || s.Errors.Count >= 2) continue;
                s.Errors.Add(cfg.Accounts.Count > 1 ? Texte.FehlerKontoZeile(a.User, st.Error) : Texte.FehlerZeile(st.Error));
            }
            bool old = false;
            s.Status = board.Loading ? Texte.StatusAktualisiere : oldest == DateTime.MaxValue ? "" : Views.StandText(oldest, now, out old);   // „Stand gestern 16:30“ in allen Widgets
            s.StatusOld = old;
            return s;
        }

        /// „Kein passendes Kind gefunden.“, im Fenster mit dem Hinweis auf das Menü; auf der Karte im Board gibt es kein Menü mit Rechtsklick.
        static string KeinKind(WidgetDef def)
        {
            return def.Karte.Length > 0 ? Texte.LeerKeinKind : Texte.LeerKeinKind + " " + Texte.HinweisKind;
        }

        static Block Note(string text, Tone tone)
        {
            var b = new Block(); b.Empty = text; b.EmptyTone = tone;
            return b;
        }

        // ------------------------------------------------------------ Bereiche
        /// Texte ohne Einträge: wird etwas ausgeblendet, behaupten sie nicht „in den letzten 30 Tagen“.
        static string EmptyAbsences(WidgetDef def) { return def.HideExcused > 0 ? Texte.LeerAbwesenheitenAktuell : Texte.LeerAbwesenheiten; }
        static string EmptyMessages(WidgetDef def) { return def.HideRead > 0 ? Texte.LeerMitteilungenNeu : Texte.LeerMitteilungen; }

        /// Ein Bereich eines Kindes (einzelnes Widget).
        static Block SectionBlock(Board board, WidgetDef def, string section, Kid kid, DayView view, DateTime now, DateTime today, int limit)
        {
            var b = new Block();
            switch (section)
            {
                case "timetable": Timetable_(b, board, def, kid, view, now); break;
                case "next": NextBlock(b, board, kid, now); break;
                case "homework":
                    if (def.Karte == Karten.Klein) HomeworkSmall(b, kid, today, def.Overdue);
                    else { b.Entries = HomeworkEntries(kid, today, limit, def.Overdue); b.Empty = Texte.LeerHausuebungen; }
                    break;
                case "exams":
                    if (def.Karte == Karten.Klein) ExamsSmall(b, kid, today);
                    else { b.Entries = ExamEntries(kid, today, limit, def.Karte == Karten.Mittel); b.Empty = Texte.LeerTests; }
                    break;
                case "classreg":
                    if (kid.Data.Error(section) == Views.ClassregNotOffered)   // kein Fehler, „keine Einträge“ wüssten wir nicht
                        b.Empty = Views.ClassregNotOffered;
                    else { b.Entries = Entries(Views.ClassregRows(kid.Data.Classreg, today, limit)); b.Empty = Texte.LeerKlassenbuch; }
                    break;
                case "absences": b.Entries = Entries(Views.AbsenceRows(kid.Data.Classreg, today, limit, def.HideExcused)); b.Empty = EmptyAbsences(def); break;
                case "messages": b.Entries = Entries(Views.MessageRows(board.State(kid.Acc).Messages, today, limit, def.HideRead)); b.Empty = EmptyMessages(def); break;
            }
            b.Total = b.Entries != null ? b.Entries.Count : b.Lessons != null ? b.Lessons.Count : b.Next != null ? b.Next.Count : 0;
            // Mitteilungen gehören zum Zugang des Kindes, die anderen Bereiche zum Kind; „Nächste Stunde“ liest den Stundenplan
            string errSection = section == "next" ? "timetable" : section;
            string err = section == "messages" ? board.State(kid.Acc).MessagesError : kid.Data.Error(errSection);
            if (err.Length > 0 && err != Views.ClassregNotOffered) b.Error = Texte.FehlerBereichZeile(Views.SectionTitle(errSection), err);
            return b;
        }

        /// „Nächste Stunde“ (Views.NextLesson): Jetzt, Pause, Dann, Danach. Ohne Stunden und mit Fehler des Stundenplans steht nur der Fehler.
        static void NextBlock(Block b, Board board, Kid kid, DateTime now)
        {
            var cfg = board.Cfg;
            NextView v = Views.NextLesson(kid.Data.Lessons, now, cfg.ShortNames, null);
            if (v.State == "none" && kid.Data.Lessons.Count == 0 && kid.Data.Error("timetable").Length > 0) return;
            // Ohne Zeilen („Schluss für heute“, „Keine Stunden in den nächsten zwei Wochen.“) steht nur die fette Überschrift, wie auf allen Plattformen
            b.NextHead = v.Head;
            b.Next = new List<NextLine>();
            foreach (var r in v.Rows)
            {
                var l = new NextLine();
                l.Label = r.Label;
                l.IsNow = r.Key == "now";
                l.LabelTone = Tone.Muted;   // „Jetzt“ gedämpft wie „Dann“, „Danach“ und „Pause“
                if (r.Key == "pause") { l.IsPause = true; l.Subject = r.When; l.SubjectTone = Tone.Muted; b.Next.Add(l); continue; }   // die Pause: nur „bis 09:50“ in der ersten Zeile
                bool changed = r.Sign.Length > 0 && !r.Strike;
                l.Subject = r.Subject;
                l.Strike = r.Strike;
                l.SubjectTone = r.Strike ? Tone.Cancel : Tone.Ink;
                l.Teacher = cfg.ShowTeacher && !r.Strike ? r.Teacher : "";
                l.When = r.When;
                l.WhenShort = r.Key == "now" ? Texte.NaechsteBis(Timetable.Hhmm(r.End)) : r.When;
                l.ChangeTone = Tone.Change;
                if (r.Strike)
                {
                    // Entfall wie bei Android und iPhone: „✗ Entfall“ in Rot statt des Raums, keine Unterzeile dafür
                    l.Room = r.Sign + " " + r.Change;
                    l.RoomTone = Tone.Cancel;
                }
                else
                {
                    l.Room = r.Room;
                    l.RoomTone = r.RoomAccent == "change" ? Tone.Change : Tone.Muted;
                    l.Change = r.Sign.Length > 0 ? r.Sign + " " + r.Change : "";
                }
                l.Bar = r.Strike ? Tone.Cancel : changed ? Tone.Change : l.IsNow ? Tone.Accent : Tone.None;
                b.Next.Add(l);
            }
        }

        static void Timetable_(Block b, Board board, WidgetDef def, Kid kid, DayView view, DateTime now)
        {
            if (view != null && view.HasDay)
            {
                b.Lessons = Lines(board.Cfg, view, now, def.Compact);
                if (view.IsToday) b.Focus = Timetable.LessonFocus(view.Lessons, now);
                foreach (var l in view.Lessons) if (l.PeriodFrom.Length > 0) b.Grid = true;
                return;
            }
            if (kid.Data.Lessons.Count > 0 || kid.Data.Error("timetable").Length == 0) b.Empty = Texte.LeerStundenplan;
        }

        /// Sammelwidget als Liste: die gewählten Bereiche untereinander, je mit Überschrift. Der Stundenplan ganz, jeder andere
        /// Bereich höchstens Views.ListLimit Einträge, dazu die Zahl der weiteren (Views.ListCut).
        static void ListBlocks(Shown s, Board board, WidgetDef def, Kid kid, DateTime now, DateTime today)
        {
            foreach (string sec in Views.ShownSections(def.Sections))
            {
                DayView view = sec == "timetable" ? Timetable.PickDay(kid.Data.Lessons, now) : null;
                Block b = SectionBlock(board, def, sec, kid, view, now, today, int.MaxValue);
                int more;
                int shown = Views.ListCut(sec, b.Total, out more);
                if (b.Entries != null && b.Entries.Count > shown) b.Entries.RemoveRange(shown, b.Entries.Count - shown);
                b.More = more;
                b.Heading = Views.ListHeading(sec, view != null && view.HasDay ? view.Title : "", view != null && view.HasDay ? view.DateText : "");
                s.Blocks.Add(b);
            }
        }

        // ------------------------------------------------------------ Stundenplan
        static List<LessonLine> Lines(Config cfg, DayView view, DateTime now, bool compact)
        {
            var list = new List<LessonLine>();
            int nowMin = now.Hour * 60 + now.Minute;
            bool grid = false;
            foreach (var l in view.Lessons) if (l.PeriodFrom.Length > 0) grid = true;
            foreach (var l in view.Lessons)
            {
                if (compact)
                {
                    var c = Timetable.Compact(l, now, cfg.ShortNames, grid);
                    var line = new LessonLine();
                    line.Compact = true;
                    line.Period = c.Period; line.Start = c.Time; line.Subject = c.Subject; line.SubjectTone = c.SubjectTone == Tone.None ? Tone.Ink : c.SubjectTone;
                    line.Strike = c.Strike; line.Room = c.Room; line.RoomTone = c.RoomTone == Tone.None ? Tone.Muted : c.RoomTone;
                    line.Pill = c.Pill; line.PillTone = c.PillTone == Tone.None ? Tone.Change : c.PillTone;
                    line.Bar = c.Bar; line.IsNow = c.Current; line.Dim = c.Faded;
                    list.Add(line);
                    continue;
                }
                var r = new LessonLine();
                bool isNow = view.IsToday && nowMin >= Timetable.Minutes(l.Start) && nowMin < Timetable.Minutes(l.End);
                bool past = view.IsToday && nowMin >= Timetable.Minutes(l.End);
                bool changed = l.Changed;
                r.IsNow = isNow;
                r.Dim = past || l.Cancelled;
                r.Strike = l.Cancelled;
                r.SubjectTone = l.Cancelled ? Tone.Cancel : Tone.Ink;
                r.Bar = l.Cancelled ? Tone.Cancel : l.Exam ? Tone.Exam : changed ? Tone.Change : isNow ? Tone.Accent : Tone.None;
                if (l.PeriodFrom.Length > 0)
                    r.Period = l.PeriodFrom == l.PeriodTo || l.PeriodTo.Length == 0 ? l.PeriodFrom : Texte.VonBis(l.PeriodFrom, l.PeriodTo);
                r.Start = Timetable.Hhmm(l.Start);
                r.End = Timetable.Hhmm(l.End);
                r.Room = l.Room.Length > 0 ? l.Room : l.RoomLong;
                r.RoomTone = l.RoomChanged && !l.Cancelled ? Tone.Change : Tone.Muted;
                r.Subject = cfg.ShortNames ? (l.Subject.Length > 0 ? l.Subject : l.SubjectLong)
                                           : (l.SubjectLong.Length > 0 ? l.SubjectLong : l.Subject);
                r.Pill = Timetable.LessonTag(l, Texte.StundeMarkeRaumKurz);
                r.PillTone = l.Cancelled ? Tone.Cancel : l.Exam ? Tone.Exam : Tone.Change;
                var parts = new List<string>();
                if (cfg.ShowTeacher)
                {
                    string t = cfg.ShortNames ? (l.Teacher.Length > 0 ? l.Teacher : l.TeacherLong) : (l.TeacherLong.Length > 0 ? l.TeacherLong : l.Teacher);
                    if (l.TeacherChanged && l.TeacherOrg.Length > 0) t = (t.Length > 0 ? t + " " : "") + Texte.StundeLehrkraftStatt(l.TeacherOrg);
                    if (t.Length > 0) parts.Add(t);
                }
                if (l.RoomChanged && l.RoomOrg.Length > 0 && l.RoomOrg != l.Room) parts.Add(Texte.StundeRaumStatt(l.RoomOrg));
                if (l.Info.Length > 0) parts.Add(l.Info);
                r.Detail = string.Join(" · ", parts.ToArray());
                r.DetailTone = changed && !l.Cancelled && !past ? Tone.Change : Tone.Muted;
                list.Add(r);
            }
            return list;
        }

        // ------------------------------------------------------------ Listen
        static Tone ToneOf(string accent)
        {
            switch (accent)
            {
                case "red": return Tone.Cancel;
                case "orange": return Tone.Change;
                case "purple": return Tone.Exam;
                case "accent": return Tone.Accent;
            }
            return Tone.None;
        }

        /// Zeilen aus Views (ohne Farben) in Einträge: die Markierung färbt den Balken und die genannten Felder.
        public static List<Entry> Entries(List<ListRow> rows)
        {
            var list = new List<Entry>();
            foreach (var r in rows)
            {
                var it = new Entry();
                Tone c = ToneOf(r.Accent);
                if (c != Tone.None)
                {
                    it.Bar = c;
                    if (r.LeftMarked) it.LeftTone = c;
                    if (r.SymbolMarked) it.SymbolTone = c;
                    if (r.RightMarked) it.RightTone = c;
                }
                it.Left = r.Left; it.Symbol = r.Symbol; it.Title = r.Title; it.Right = r.Right; it.Detail = r.Detail;
                list.Add(it);
            }
            return list;
        }

        public static List<Entry> HomeworkEntries(Kid kid, DateTime today, int limit) { return HomeworkEntries(kid, today, limit, false); }

        /// overdue (Einstellung des Widgets): auch die überfälligen, zuerst und in Rot.
        public static List<Entry> HomeworkEntries(Kid kid, DateTime today, int limit, bool overdue)
        {
            var list = new List<Entry>();
            foreach (var h in Views.HomeworkView(kid.Data.Homework, today, overdue))
            {
                if (list.Count >= limit) break;
                list.Add(HomeworkEntry(h, today));
            }
            return list;
        }

        static Entry HomeworkEntry(Homework h, DateTime today)
        {
            Tone accent = ToneOf(Views.HomeworkAccent(h, today));
            var it = new Entry();
            if (accent != Tone.None) { it.Bar = accent; it.LeftTone = accent; }
            it.Left = Views.DayLabel(h.DueDate, today);
            it.Title = h.Completed ? Texte.HausuebungErledigt(h.Subject) : h.Subject;
            it.Detail = h.Remark.Length > 0 ? Texte.HausuebungTextMitBemerkung(h.Text, h.Remark) : h.Text;
            it.Faded = h.Completed;
            return it;
        }

        /// Hausübungen in kleiner Größe (Views.HomeworkSoon): die offenen bis morgen (was nicht hineinpasst, kürzt der Painter mit „+ N weitere“),
        /// darunter die Zahl bis Freitag; ist nichts bis morgen fällig, steht das da.
        static void HomeworkSmall(Block b, Kid kid, DateTime today, bool overdue)
        {
            int untilFriday;
            var soon = Views.HomeworkSoon(kid.Data.Homework, today, overdue, out untilFriday);
            b.Entries = new List<Entry>();
            foreach (var h in soon) { var e = HomeworkEntry(h, today); e.Detail = ""; b.Entries.Add(e); }
            b.Empty = Texte.HausuebungenNichtsBisMorgen;
            if (untilFriday > 0) b.Footer = Texte.HausuebungenBisFreitag(untilFriday);
        }

        /// Tests in kleiner Größe (Views.ExamsWeek, am iPhone Lock.exams): der nächste mit Tag und Fach, die Art, wenn Platz ist, keine Uhrzeit, darunter
        /// die Zahl dieser Woche; ohne Tests bleibt der Hinweis. Das Fach steht ungekürzt in einer eigenen Zeile (Entry.Stacked).
        static void ExamsSmall(Block b, Kid kid, DateTime today)
        {
            int week;
            var next = Views.ExamsWeek(kid.Data.Exams, today, out week);
            b.Entries = ExamEntries(kid, today, 1);
            b.Empty = Texte.LeerTests;
            if (next == null) return;
            b.Entries[0].Detail = next.Kind;
            b.Entries[0].Right = "";
            b.Entries[0].Stacked = true;
            if (week > 0) b.Footer = Texte.TestsDieseWoche(week);
        }

        /// nurArt: in der Karte „mittel“ steht in der zweiten Zeile nur die Art („Schularbeit“), Stoff und Räume zeigt „groß“.
        public static List<Entry> ExamEntries(Kid kid, DateTime today, int limit, bool nurArt = false)
        {
            var list = new List<Entry>();
            int soonLimit = UntisClient.ToUntisDate(today.AddDays(3));
            foreach (var e in Views.ExamsView(kid.Data.Exams, today))
            {
                if (list.Count >= limit) break;
                bool soon = e.Date <= soonLimit;
                var it = new Entry();
                if (soon) { it.Bar = Tone.Exam; it.LeftTone = Tone.Exam; }
                it.Left = Views.DayLabel(e.Date, today);
                it.Title = e.Subject;
                it.Right = e.Start != 0 ? Timetable.Hhmm(e.Start) : "";
                it.Detail = nurArt ? e.Kind : Views.JoinParts(e.Kind, e.Text.Length > 0 ? e.Text : e.Name, e.Rooms);
                list.Add(it);
            }
            return list;
        }

        static readonly Dictionary<string, string> Icons = new Dictionary<string, string>
        {
            { "news", Texte.SymbolNachrichtDesTages }, { "message", Texte.SymbolMitteilung }, { "cancel", Texte.SymbolEntfall },
            { "change", Texte.SymbolAenderung }, { "exam", Texte.SymbolTest }, { "homework", Texte.SymbolHausuebung },
            { "absence", Texte.SymbolAbwesenheit }, { "entry", Texte.SymbolEintrag },
        };

        /// Zugänge, aus denen Übersicht und Mitteilungen ihre Mitteilungen nehmen: bei „alle“ alle, sonst die der gewählten Kinder.
        static List<Account> AccountsFor(Board board, WidgetDef def, List<Kid> kids)
        {
            var accounts = new List<Account>();
            if (def.ChildKey.Length == 0) { foreach (var a in board.Cfg.Accounts) accounts.Add(a); }
            else foreach (var k in kids) if (!accounts.Contains(k.Acc)) accounts.Add(k.Acc);
            return accounts;
        }

        static Block OverviewBlock(Board board, WidgetDef def, List<Kid> kids, DateTime now)
        {
            var data = new List<ChildData>();
            var names = new List<string>();
            foreach (var k in kids) { data.Add(k.Data); names.Add(k.Name); }
            var accounts = AccountsFor(board, def, kids);
            var msgs = new List<MessageItem>();
            var seen = new HashSet<string>();
            foreach (var a in accounts)
                foreach (var m in board.State(a).Messages)
                    if (seen.Add(m.Kind + ":" + m.Id)) msgs.Add(m);
            var b = new Block();
            b.Entries = new List<Entry>();
            foreach (var o in Views.Overview(data, names, msgs, now, 12))
            {
                Tone t;
                switch (o.Kind)
                {
                    case "news": case "message": t = Tone.Accent; break;
                    case "cancel": case "absence": t = Tone.Cancel; break;
                    case "change": case "homework": t = Tone.Change; break;
                    case "exam": t = Tone.Exam; break;
                    default: t = Tone.Muted; break;
                }
                var it = new Entry();
                it.Bar = t; it.SymbolTone = t;
                string sym;
                it.Symbol = Icons.TryGetValue(o.Kind, out sym) ? sym : Texte.SymbolStandard;
                it.Title = o.Title; it.Detail = o.Detail;
                it.Left = Views.Cut(o.Child, 7); it.LeftTone = t;   // der Kindname links in der Statusfarbe, auf 7 Zeichen gekürzt (wie Linux)
                b.Entries.Add(it);
            }
            bool anyData = false;
            foreach (var a in accounts) if (board.State(a).HasData) anyData = true;
            b.Empty = !anyData ? Texte.LeerKeineDaten : Texte.LeerUebersicht;
            return b;
        }

        /// Widget „Mitteilungen“: gehört zum Zugang, nicht zum Kind – bei „alle“ die Mitteilungen aller Zugänge zusammen,
        /// sonst die des Zugangs des gewählten Kindes. Ein Ladefehler steht statt der Liste oder über ihr.
        static Block MessagesBlock(Board board, WidgetDef def, List<Kid> kids, DateTime today)
        {
            var cfg = board.Cfg;
            if (def.ChildKey.Length > 0 && kids.Count == 0)
            {
                bool known = false;
                foreach (var a in cfg.Accounts) if (board.State(a).HasData) known = true;
                return Note(known ? KeinKind(def) : Texte.LeerKeineDaten, Tone.Muted);
            }
            var accounts = AccountsFor(board, def, kids);
            var msgs = new List<MessageItem>();
            var users = new List<string>();
            var data = new List<AccountData>();
            bool anyData = false;
            foreach (var a in accounts)
            {
                var st = board.State(a);
                if (st.HasData) anyData = true;
                msgs.AddRange(st.Messages);
                users.Add(a.User); data.Add(st);
            }
            string err = Views.MessagesError(users, data, cfg.Accounts.Count > 1);
            // Hinweis (oder die Liste), darunter die rote Zeile (TD-54)
            var b = new Block();
            b.Entries = Entries(Views.MessageRows(msgs, today, 12, def.HideRead));
            b.Empty = !anyData && err.Length == 0 ? Texte.LeerKeineDaten : EmptyMessages(def);
            b.Error = err;
            return b;
        }
    }
}
