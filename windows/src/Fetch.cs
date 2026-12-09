// Stundenplan-Widget für Windows – Abruf eines ganzen Zugangs (Anmeldung, Kinder, alle Bereiche, Abmeldung).
// Dieselbe Klasse wie in UntisSession.cs; Fehler je Bereich: docs/DESIGN.md.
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
    public partial class UntisClient
    {
        // ------------------------------------------------------------ Abruf eines Zugangs
        /// Klasse des Kindes = häufigste kl-Angabe im Stundenplan.
        public static void MostCommonClass(List<Lesson> lessons, out int classId, out string className)
        {
            var counts = new Dictionary<string, int>();
            var order = new List<Lesson>();
            foreach (var l in lessons)
            {
                if (l.ClassId == 0) continue;
                string k = l.ClassId + "|" + l.ClassName;
                int n;
                if (!counts.TryGetValue(k, out n)) { order.Add(l); n = 0; }
                counts[k] = n + 1;
            }
            classId = 0; className = "";
            int best = 0;
            foreach (var l in order)
            {
                int n = counts[l.ClassId + "|" + l.ClassName];
                if (n > best) { best = n; classId = l.ClassId; className = l.ClassName; }
            }
        }

        /// Alles für einen Zugang holen. Fehler einzelner Bereiche landen in ChildData.Errors, jede unerwartete Antwort
        /// als „Unerwartete Antwort.“ (RFB-3). Anmeldefehler und Fehler des ganzen Zugangs (keine Antwort bei der
        /// Kinderliste, Neuanmeldung gescheitert) werden als UntisException geworfen; der Aufrufer behält dann seine
        /// alten Daten.
        public static AccountData FetchAccount(string server, string school, string user, string password, string className, DateTime today)
        {
            return FetchAccount(server, school, user, password, className, today, null);
        }

        /// trace: Mitschnitt für die Diagnose (null = keiner).
        public static AccountData FetchAccount(string server, string school, string user, string password, string className, DateTime today, List<TraceEntry> trace)
        {
            return FetchAccount(server, school, user, password, className, today, trace, null);
        }

        /// previous: die letzten Daten – bei einem Verbindungsfehler (keine Antwort, Zeitüberschreitung, 5xx) bleiben die
        /// letzten Daten dieses Bereichs stehen, dazu der Fehler (RFE-1). Eine Absage des Servers (403, nicht freigegeben)
        /// leert den Bereich wie bisher.
        public static AccountData FetchAccount(string server, string school, string user, string password, string className, DateTime today,
                                               List<TraceEntry> trace, AccountData previous)
        {
            var s = new UntisClient(server, school);
            s.Trace = trace;
            s.Login(user, password);
            var acc = new AccountData();
            acc.FetchedAt = DateTime.Now;
            try
            {
                acc.ServerVersion = s.ServerVersion();
                var kids = s.Children();
                UntisException ignored;
                var grid = Guarded<List<TimeUnit>>(s.GetTimegrid, out ignored) ?? new List<TimeUnit>();
                foreach (var kid in kids)
                {
                    var cd = new ChildData(kid);
                    ChildData old = null;
                    if (previous != null)
                        foreach (var c in previous.Children) if (c.Child.Id == kid.Id) { old = c; break; }
                    Child k = kid;
                    ChildData old2 = old;
                    string version = acc.ServerVersion;
                    cd.Lessons = Section(cd, "timetable", old != null, version, delegate
                    {
                        List<Lesson> lessons;
                        try { lessons = s.GetUpcoming(k.Id, 5, today); }
                        catch (UntisException ex)
                        {
                            if (ex.Account || (className ?? "").Trim().Length == 0) throw;
                            lessons = s.GetUpcoming(s.FindClassId(className), 1, today);
                        }
                        Timetable.ApplyTimegrid(lessons, grid);
                        if (lessons.Count > 0)
                        {
                            int id; string name;
                            MostCommonClass(lessons, out id, out name);
                            k.ClassId = id; k.ClassName = name;
                        }
                        return lessons;
                    }, delegate
                    {
                        k.ClassId = old2.Child.ClassId; k.ClassName = old2.Child.ClassName;
                        return old2.Lessons;
                    });
                    cd.Homework = Section(cd, "homework", old != null, version, delegate { return s.GetHomework(k, today); }, delegate { return old2.Homework; });
                    cd.Exams = Section(cd, "exams", old != null, version, delegate { return s.GetExams(k, today); }, delegate { return old2.Exams; });
                    // Klassenbucheinträge und Abwesenheiten: zwei Abrufe mit eigenem Fehler, eine Liste (Zwischenspeicher)
                    cd.Classreg.AddRange(Section(cd, "classreg", old != null, version, delegate { return s.GetClassreg(k, today); },
                                                 delegate { return ClassregOf(old2, true); }));
                    cd.Classreg.AddRange(Section(cd, "absences", old != null, version, delegate { return s.GetAbsences(k, today); },
                                                 delegate { return ClassregOf(old2, false); }));
                    acc.Children.Add(cd);
                }
                UntisException messagesError;
                var kept = new List<MessageItem>();
                if (previous != null) foreach (var m in previous.Messages) if (m.Kind == "message") kept.Add(m);
                acc.Messages = s.GetMessages(today, previous != null ? kept : null, out messagesError);
                if (messagesError != null)
                {
                    messagesError = WithVersion(messagesError, acc.ServerVersion);
                    acc.MessagesError = messagesError.Message; acc.MessagesErrorReport = messagesError.Report();
                }
                if (kids.Count == 0) acc.Error = Texte.FehlerKeineSchueler;
            }
            finally { s.Logout(); }
            return acc;
        }

        /// Einen Bereich abrufen; bei einem Verbindungsfehler bleiben die letzten Daten (last) stehen (RFE-1).
        public static List<T> Section<T>(ChildData cd, string section, bool hasOld, string version, Func<List<T>> fn, Func<List<T>> last)
        {
            UntisException err;
            var value = Guarded<List<T>>(fn, out err);
            if (err == null) return value ?? new List<T>();
            err = WithVersion(err, version);
            cd.Errors[section] = err.Message; cd.ErrorsReport[section] = err.Report();
            return err.Connection && hasOld ? last() : new List<T>();
        }

        /// Klassenbucheinträge (entries) oder Abwesenheiten und Verspätungen aus den letzten Daten.
        static List<ClassregItem> ClassregOf(ChildData old, bool entries)
        {
            var list = new List<ClassregItem>();
            foreach (var c in old.Classreg) if ((c.Kind == "entry") == entries) list.Add(c);
            return list;
        }
    }
}
