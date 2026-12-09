// Abruf gegen den Mock: Konten, Fehlerfälle, Robustheit (RF-2), Sitzung (RF-3)
using System;
using System.Collections.Generic;
using System.IO;
using System.Net;
using System.Text;
using System.Threading;
using StundenplanWidget;

partial class T
{
    // ------------------------------------------------------------ gegen den Mock
    static void StudentAccount()
    {
        Get(Mock + "/_config?examsRest=200");
        var acc = UntisClient.FetchAccount(Mock, "gym-musterstadt", "max", "geheim", "", DateTime.Today);
        Check("ein Kind", acc.Children.Count == 1, acc.Children.Count.ToString());
        var cd = acc.Children[0];
        Check("Kind Max 8b", cd.Child.Id == 1234 && cd.Child.Name == "Max Muster" && cd.Child.ClassId == 71 && cd.Child.ClassName == "8b",
              cd.Child.Id + " " + cd.Child.Name + " " + cd.Child.ClassId + " " + cd.Child.ClassName);
        Check("keine Bereichsfehler", cd.Errors.Count == 0, string.Join("; ", new List<string>(cd.Errors.Values).ToArray()));
        bool periods = cd.Lessons.Count > 0;
        foreach (var l in cd.Lessons) if (l.PeriodFrom.Length == 0) periods = false;
        Check("Stunden mit Stundennummern", periods, cd.Lessons.Count.ToString());
        int done = 0; foreach (var h in cd.Homework) if (h.Completed) done++;
        Check("4 Hausübungen, 1 erledigt", cd.Homework.Count == 4 && done == 1, cd.Homework.Count + "/" + done);
        Check("2 Tests, zuerst Mathematik", cd.Exams.Count == 2 && cd.Exams[0].Subject == "Mathematik" && cd.Exams[0].Start == 800 && cd.Exams[0].Kind == "Schularbeit",
              cd.Exams.Count > 0 ? cd.Exams[0].Subject + " " + cd.Exams[0].Start : "");
        var kinds = new List<string>();
        foreach (var c in cd.Classreg) if (!kinds.Contains(c.Kind)) kinds.Add(c.Kind);
        kinds.Sort();
        Check("Abwesenheit, Verspätung, Klassenbucheintrag", string.Join(",", kinds.ToArray()) == "absence,entry,late", string.Join(",", kinds.ToArray()));
        var mk = new List<string>();
        foreach (var m in acc.Messages) if (!mk.Contains(m.Kind)) mk.Add(m.Kind);
        mk.Sort();
        Check("Nachricht und Mitteilung", string.Join(",", mk.ToArray()) == "message,news", string.Join(",", mk.ToArray()));
        string news = ""; foreach (var m in acc.Messages) if (m.Kind == "news") news = m.Subject;
        Check("Nachricht des Tages", news == "Schulfrei am Freitag", news);
        bool unread = false; foreach (var m in acc.Messages) if (m.Kind == "message" && m.Unread && m.Subject.StartsWith("Elternabend") && m.Sender == "Schmidt") unread = true;
        Check("ungelesene Mitteilung", unread, "");
        Check("kein Kontofehler", acc.Error == "" && acc.MessagesError == "", acc.Error + acc.MessagesError);

        // Header der REST-Aufrufe: Bearer-Token und Tenant-Id (außer app/data), Sitzungs-Cookie
        var log = (object[])Json.Parse(Get(Mock + "/_log"));
        var rest = new List<IDictionary<string, object>>();
        foreach (object o in log)
        {
            var d = (IDictionary<string, object>)o;
            string path = Json.Str(d, "path");
            if (path.Contains("/api/rest/") && !path.EndsWith("app/data")) rest.Add(d);
        }
        bool ok = rest.Count >= 4;
        for (int i = Math.Max(0, rest.Count - 4); i < rest.Count; i++)
        {
            var d = rest[i];
            if (Json.Str(d, "tenant") != "4711" || !Json.Str(d, "auth").StartsWith("Bearer ") || !Json.Str(d, "cookie").Contains("JSESSIONID=")
                || !Json.Str(d, "cookie").Contains("schoolname=")) ok = false;
        }
        Check("REST mit Bearer, Tenant-Id 4711 und Cookie", ok, rest.Count + " REST-Aufrufe");
        bool appData = false;
        foreach (object o in log)
        {
            var d = (IDictionary<string, object>)o;
            if (Json.Str(d, "path").EndsWith("app/data") && Json.Str(d, "auth").StartsWith("Bearer ") && Json.Get(d, "tenant") == null) appData = true;
        }
        Check("app/data ohne Tenant-Id", appData, "");
        IDictionary<string, object> last = null;   // letzter Aufruf vor GET /_log
        foreach (object o in log) { var d = (IDictionary<string, object>)o; if (Json.Str(d, "path") != "/_log") last = d; }
        Check("zum Schluss abgemeldet", Json.Str(last, "method") == "logout", Json.Str(last, "method"));

        // Abwesenheiten und Klassenbucheinträge sind getrennte Abrufe: einer kann scheitern, der andere nicht
        var c2 = new UntisClient(Mock, "gym-musterstadt");
        c2.Login("max", "geheim");
        try
        {
            Check("Klassenbucheinträge allein", Join(c2.GetClassreg(new Child(1234, "Max Muster"), DateTime.Today), delegate (ClassregItem ci) { return ci.Kind; }) == "entry,entry", "");
            Check("Abwesenheiten allein", c2.GetAbsences(new Child(1234, "Max Muster"), DateTime.Today).Count == 2, "");
            try { c2.GetAbsences(new Child(1235, "Mia Muster"), DateTime.Today); Check("Abwesenheiten fremdes Kind: Fehler", false, "kein Fehler"); }
            catch (UntisException ex) { Check("Abwesenheiten fremdes Kind: Fehler", true, ex.Message); }
        }
        finally { c2.Logout(); }
    }

    static void ParentAccount()
    {
        Get(Mock + "/_config?examsRest=200");
        var acc = UntisClient.FetchAccount(Mock, "gym-musterstadt", "eltern", "geheim", "", DateTime.Today);
        string names = Join(acc.Children, delegate (ChildData c) { return c.Child.Name; });
        Check("zwei Kinder", names == "Max Muster,Mia Muster", names);
        if (acc.Children.Count < 2) return;
        var max = acc.Children[0]; var mia = acc.Children[1];
        Check("Mia: Klasse 5a", mia.Child.Id == 1235 && mia.Child.ClassId == 52 && mia.Child.ClassName == "5a", mia.Child.ClassId + " " + mia.Child.ClassName);
        Check("Mia: 2 Hausübungen (nur ihre Klasse)", mia.Homework.Count == 2, mia.Homework.Count.ToString());
        Check("Mia: Test Deutsch", Join(mia.Exams, delegate (Exam e) { return e.Subject; }) == "Deutsch", Join(mia.Exams, delegate (Exam e) { return e.Subject; }));
        Check("Mia: nur Klassenbucheintrag", Join(mia.Classreg, delegate (ClassregItem c) { return c.Kind; }) == "entry", Join(mia.Classreg, delegate (ClassregItem c) { return c.Kind; }));
        bool all5a = mia.Lessons.Count > 0;
        foreach (var l in mia.Lessons) if (l.ClassName != "5a") all5a = false;
        Check("Mia: Stundenplan 5a", all5a, mia.Lessons.Count.ToString());
        Check("Max: 4 Hausübungen, 2 Tests", max.Homework.Count == 4 && max.Exams.Count == 2 && max.Child.ClassName == "8b", max.Homework.Count + "/" + max.Exams.Count);
        Check("keine Bereichsfehler", max.Errors.Count == 0 && mia.Errors.Count == 0, "");
        // Übersicht über beide Kinder
        var items = Views.Overview(new List<ChildData> { max, mia }, null, acc.Messages, DateTime.Now, 12);
        bool both = false, maxSeen = false;
        foreach (var i in items) { if (i.Child == "Mia") both = true; if (i.Child == "Max") maxSeen = true; }
        Check("Übersicht mit Max und Mia", both && maxSeen && items.Count > 0, items.Count + " Einträge");
    }

    static void ClassregMethodMissing()
    {
        Get(Mock + "/_config?classregWeb=404&classreg=0");   // Web-Abruf abgewiesen und JSON-RPC -32601: erst dann „nicht freigegeben“
        AccountData acc;
        try { acc = UntisClient.FetchAccount(Mock, "gym-musterstadt", "eltern", "geheim", "", DateTime.Today); }
        finally { Get(Mock + "/_config?classregWeb=200&classreg=1"); }
        var max = acc.Children[0];
        Check("-32601: ruhiger Hinweis statt Fehler", max.Error("classreg") == Views.ClassregNotOffered, max.Error("classreg"));
        Check("Abwesenheiten trotzdem da", Views.AbsenceRows(max.Classreg, DateTime.Today, 12).Count > 0 && max.Error("absences") == "", max.Error("absences"));

        // ohne JSON-RPC (-32601) kommen die Einträge über den Web-Abruf: kein „nicht freigegeben“
        Get(Mock + "/_config?classreg=0");
        try { acc = UntisClient.FetchAccount(Mock, "gym-musterstadt", "eltern", "geheim", "", DateTime.Today); }
        finally { Get(Mock + "/_config?classreg=1"); }
        max = acc.Children[0]; var mia = acc.Children[1];
        var titles = new List<string>(); var subjects = new List<string>(); var texts = new List<string>(); bool dated = true;
        foreach (var c in max.Classreg) if (c.Kind == "entry") { titles.Add(c.Title); subjects.Add(c.Subject); texts.Add(c.Text); if (c.Date <= 20200101) dated = false; }
        Check("Web-Abruf: Max ohne Fehler, zwei Einträge (Zahlen- und ISO-Format, Kategorie statt Grund)",
              max.Error("classreg") == "" && string.Join("|", titles.ToArray()) == "Hausübung vergessen|Mitarbeit" && string.Join("|", subjects.ToArray()) == "Deutsch|Mathematik"
              && string.Join("|", texts.ToArray()) == "|Sehr gute Mitarbeit bei der Gruppenarbeit" && dated, string.Join("|", titles.ToArray()));
        Check("Web-Abruf: Mia", Kinds(mia.Classreg) == "entry" && mia.Classreg[0].Title == "Turnsachen vergessen" && mia.Classreg[0].Subject == "Sport", Kinds(mia.Classreg));

        // nur Zeilen des Kindes: eine mit fremder studentId fällt weg, eine ohne bleibt
        Get(Mock + "/_config?classregFremd=1");
        try { acc = UntisClient.FetchAccount(Mock, "gym-musterstadt", "max", "geheim", "", DateTime.Today); }
        finally { Get(Mock + "/_config?classregFremd=0"); }
        titles.Clear(); foreach (var c in acc.Children[0].Classreg) if (c.Kind == "entry") titles.Add(c.Title);
        Check("Web-Abruf: nur Zeilen des Kindes", string.Join("|", titles.ToArray()) == "Hausübung vergessen|Mitarbeit|Ohne Kennung", string.Join("|", titles.ToArray()));
    }

    static void ServerVersionTests()
    {
        MockConfig("reset=1");
        try
        {
            var acc = Abruf("max", null);
            Check("Version aus der Startseite", acc.ServerVersion == "2027.5.4", acc.ServerVersion);
            Check("Version im Zwischenspeicher", AccountData.FromDict(acc.ToDict()).ServerVersion == "2027.5.4", "");
            foreach (int seite in new[] { 0, 2 })
            {
                MockConfig("reset=1"); MockConfig("startseite=" + seite);
                acc = Abruf("max", null);
                Check("Startseite " + seite + ": Version unbekannt, kein Fehler", acc.ServerVersion == "" && acc.Error == "" && acc.Children[0].Errors.Count == 0, acc.ServerVersion);
            }
            string[] htmls = { "<script src=\"https://c.example/WebUntis/static/2027.5.4/a.js\">", "static/2026.11.12/x static/2027.1.1/y", "static/abc.1.2/", "static/2027.5/", "", "static/2027.5.4\"><script>alert(1)</script>" };
            string[] expected = { "2027.5.4", "2026.11.12", "", "", "", "2027.5.4" };
            bool all = true; for (int i = 0; i < htmls.Length; i++) if (UntisClient.VersionIn(htmls[i]) != expected[i]) all = false;
            Check("Version nur aus Ziffern und Punkten", all, "");
            MockConfig("reset=1");
            var gut = Abruf("max", null);
            Check("kein Web-Abruf mit Rückfall bei Erfolg: getClassregEvents wird nicht gerufen", Calls("getClassregEvents").Count == 0 && PathCount("classreg/classregevents") == 1, "");
            int startseiten = 0; bool ohneCookie = true;
            foreach (var e in trail) if (Json.Str(e, "path") == "/WebUntis/") { startseiten++; if (Json.Str(e, "cookie").Length > 0 || Json.Str(e, "auth").Length > 0) ohneCookie = false; }
            Check("Startseite: ein Abruf ohne Cookie und Token (SI-4)", startseiten == 1 && ohneCookie, startseiten.ToString());
            foreach (int status in new[] { 400, 403, 404, 405 })
            {
                MockConfig("reset=1&classregWeb=" + status);
                var cd = Abruf("max", null).Children[0];
                int entries = 0; foreach (var c in cd.Classreg) if (c.Kind == "entry") entries++;
                Check("Web-Abruf " + status + ": Rückfall auf JSON-RPC", entries == 2 && cd.Errors.Count == 0 && Calls("getClassregEvents").Count > 0, status.ToString());
            }
            MockConfig("reset=1"); gut = Abruf("max", null);
            var zeitraum = new List<string>();
            foreach (var e in trail) if (Json.Str(e, "path").EndsWith("classreg/classregevents")) zeitraum.Add(Json.Int(e, "von") + "-" + Json.Int(e, "bis"));
            Check("Web-Abruf fragt 60 Tage bis heute", string.Join(",", zeitraum.ToArray()) == "60-0", string.Join(",", zeitraum.ToArray()));
            MockConfig("reset=1"); MockConfig("startseite=3");
            var umgeleitet = Abruf("max", null);
            int startseiten302 = 0, ziele = 0;
            foreach (var e in trail) { string pfad = Json.Str(e, "path"); if (pfad == "/WebUntis/") startseiten302++; if (pfad.StartsWith("/WebUntis/static/")) ziele++; }
            Check("Startseite mit Weiterleitung wird nicht verfolgt (SI-5): Version unbekannt, kein Fehler, ein Abruf, nie das Ziel",
                  umgeleitet.ServerVersion == "" && umgeleitet.Error == "" && umgeleitet.Children[0].Errors.Count == 0 && startseiten302 == 1 && ziele == 0, umgeleitet.ServerVersion + " " + startseiten302 + " " + ziele);
            MockConfig("reset=1"); MockConfig("classregWeb=404&fehler=getClassregEvents:abbruch");
            var rpcAus = Abruf("max", gut);
            Check("Web-Abruf 404, Rückfall bricht ab: Verbindungsfehler statt „nicht freigegeben“, letzte Daten bleiben",
                  Keys(rpcAus.Children[0].Errors) == "classreg" && rpcAus.Children[0].Errors["classreg"].StartsWith("Keine Verbindung")
                  && rpcAus.Children[0].Errors["classreg"] != Views.ClassregNotOffered && Kinds(rpcAus.Children[0].Classreg) == Kinds(gut.Children[0].Classreg), Keys(rpcAus.Children[0].Errors));
            MockConfig("reset=1"); MockConfig("fehler=classreg/classregevents:503");
            var withError = Abruf("max", gut);
            Check("Web-Abruf 503: Verbindungsfehler, letzte Daten bleiben, kein Rückfall",
                  Keys(withError.Children[0].Errors) == "classreg" && Kinds(withError.Children[0].Classreg) == Kinds(gut.Children[0].Classreg) && Calls("getClassregEvents").Count == 0, Keys(withError.Children[0].Errors));
        }
        finally { MockConfig("reset=1"); }
    }

    static void ExamFallback()
    {
        Get(Mock + "/_config?examsRest=403");
        AccountData acc;
        try { acc = UntisClient.FetchAccount(Mock, "gym-musterstadt", "eltern", "geheim", "", DateTime.Today); }
        finally { Get(Mock + "/_config?examsRest=200"); }
        Check("Mia: Test über alten Endpunkt", Join(acc.Children[1].Exams, delegate (Exam e) { return e.Subject; }) == "Deutsch", Join(acc.Children[1].Exams, delegate (Exam e) { return e.Subject; }));
        Check("Max: 2 Tests über alten Endpunkt", acc.Children[0].Exams.Count == 2 && acc.Children[0].Exams[0].Start == 800, acc.Children[0].Exams.Count.ToString());
        Check("kein Fehler für Tests", acc.Children[0].Error("exams") == "", acc.Children[0].Error("exams"));
    }

    static void Errors()
    {
        try { UntisClient.FetchAccount(Mock, "gym-musterstadt", "eltern", "falsch", "", DateTime.Today); Check("falsches Passwort", false, ""); }
        catch (UntisException e) { Check("falsches Passwort -8504", e.Code == -8504, e.Message); }
        try { var x = new UntisClient(Mock, "gym-musterstadt"); x.Login("max", "falsch"); Check("bad pw", false, ""); } catch (UntisException e) { Check("bad pw", e.Code == -8504, e.Message); }
        try { var x = new UntisClient(Mock, "falsch"); x.Login("max", "geheim"); Check("bad school", false, ""); } catch (UntisException e) { Check("bad school", e.Code == -8500, e.Message); }
        try { var x = new UntisClient("http://127.0.0.1:1", "x"); x.Login("max", "geheim"); Check("no conn", false, ""); } catch (UntisException e) { Check("no conn", e.Code == 0, e.Message); }
        // Verbindung bricht beim Lesen der Antwort ab (Kopf kommt, der Rumpf nicht): Verbindungsfehler, nicht „leere Antwort“ (RFE-1)
        var listener = new System.Net.Sockets.TcpListener(IPAddress.Loopback, 0);
        listener.Start();
        int cutPort = ((IPEndPoint)listener.LocalEndpoint).Port;
        var cutServer = new Thread(delegate ()
        {
            try
            {
                using (var cl = listener.AcceptTcpClient())
                {
                    var st = cl.GetStream();
                    var buf = new byte[8192];
                    st.Read(buf, 0, buf.Length);
                    var head = Encoding.ASCII.GetBytes("HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: 500\r\n\r\n{\"result\":");
                    st.Write(head, 0, head.Length);
                    st.Flush();
                }
            }
            catch { }
        });
        cutServer.Start();
        try { var x = new UntisClient("http://127.0.0.1:" + cutPort, "x"); x.Login("max", "geheim"); Check("Abbruch beim Lesen der Antwort", false, "kein Fehler"); }
        catch (UntisException e) { Check("Abbruch beim Lesen der Antwort: Verbindungsfehler, nicht „kein JSON“", e.Code == 0 && e.Connection && !e.Message.Contains("kein JSON"), e.Code + " " + e.Connection + " " + e.Message); }
        cutServer.Join(2000);
        listener.Stop();
        var s = UntisClient.SearchSchools("Muster", Mock + "/schoolquery2"); Check("Schulsuche", s.Count == 1 && s[0].LoginName == "gym-musterstadt", s.Count > 0 ? s[0].ToString() : "");
        try { UntisClient.SearchSchools("ab"); Check("Suche zu kurz", false, ""); } catch (UntisException e) { Check("Suche zu kurz", true, e.Message); }
    }

    /// Kennungen im Bericht des Mock: lückenlos ab 1, gleiche Kennung = gleiche Nummer in beiden Zugängen.
    // ------------------------------------------------------------ RF-3: eine Sitzung, sicher speichern
    static void Session()
    {
        // Schlüssel: derselbe WebUntis-Zugang, auch noch nicht gespeichert und in anderer Schreibweise
        var acc = Acc("Max", "geheim");
        Check("Sperre: Schlüssel gleich für denselben Zugang", SessionLock.Key(acc) == SessionLock.Key(Mock + "/", " Gym-Musterstadt", "max ")
              && SessionLock.Key(acc) == SessionLock.Key(Acc("max", "anderes")), SessionLock.Key(acc));
        Check("Sperre: anderer Benutzer, andere Schule = anderer Schlüssel", SessionLock.Key(acc) != SessionLock.Key(Acc("eltern", "x"))
              && SessionLock.Key(acc) != SessionLock.Key(acc.Server, "andere-schule", "max"), "");

        // vier gleichzeitige Aufrufe (Abruf, Verbindungstest, Diagnose …) laufen nacheinander
        int running = 0, peak = 0; object gate = new object();
        var threads = new List<Thread>();
        for (int i = 0; i < 4; i++)
        {
            var t = new Thread(delegate ()
            {
                SessionLock.Run(acc, delegate ()
                {
                    lock (gate) { running++; if (running > peak) peak = running; }
                    Thread.Sleep(40);
                    lock (gate) running--;
                    return 0;
                });
            });
            threads.Add(t); t.Start();
        }
        foreach (var t in threads) t.Join(10000);
        Check("Sperre: höchstens ein Aufruf je Zugang zugleich", peak == 1, peak.ToString());

        // ein anderer Zugang wartet nicht
        var holding = new ManualResetEvent(false); var release = new ManualResetEvent(false);
        var holder = new Thread(delegate () { SessionLock.Run(acc, delegate () { holding.Set(); release.WaitOne(10000); return 0; }); });
        holder.Start(); holding.WaitOne(5000);
        int other = SessionLock.Run(Acc("eltern", "x"), delegate () { return 7; });
        Check("Sperre: ein anderer Zugang läuft sofort", other == 7, "");

        // Verbindungstest und Diagnose warten auf den laufenden Abruf (RFB-7)
        bool testDone = false, diagDone = false;
        var test = new Thread(delegate () { SessionLock.Run(acc, delegate () { testDone = true; return 0; }); });
        var diag = new Thread(delegate ()
        {
            var ids = new Dictionary<string, int>();
            Diagnose.AccountEntry(1, acc, DateTime.Today, ids);
            diagDone = true;
        });
        test.Start(); diag.Start();
        Thread.Sleep(300);
        Check("Sperre: Test und Diagnose warten auf den Abruf", !testDone && !diagDone, testDone + "/" + diagDone);
        release.Set();
        holder.Join(5000); test.Join(5000); diag.Join(20000);
        Check("Sperre: danach laufen beide", testDone && diagDone, testDone + "/" + diagDone);
        try { SessionLock.Run<int>(acc, delegate () { throw new InvalidOperationException("Abruf scheitert"); }); } catch (InvalidOperationException) { }
        Check("Sperre: nach einem Fehler wieder frei", SessionLock.Run(acc, delegate () { return 1; }) == 1, "");
    }

    // ------------------------------------------------------------ Abruf robust (Konzept review.md, Inhalt 2, RF-2)
    // Dieselben Fälle prüfen Linux (AbrufRobust), Android (AbrufTest) und iPhone/Mac (AbrufTests); die Fälle schaltet
    // /_config?fehler=… am Mock ein (Kopf von tools/mock_untis.py).
    const string RestPath = "rest/view/v1/";
    static List<IDictionary<string, object>> trail;

    static List<IDictionary<string, object>> MockLog()
    {
        var list = new List<IDictionary<string, object>>();
        foreach (object o in Json.Arr(Json.Parse(Get(Mock + "/_log")))) list.Add(Json.Obj(o));
        return list;
    }

    static void MockConfig(string query) { Get(Mock + "/_config?" + query); }

    /// Ein Abruf mit festem „heute“ (ein Montag vor den Ferien des Mocks); trail ist danach der Verlauf dieses Abrufs.
    static AccountData Abruf(string user, AccountData previous)
    {
        MockConfig("heute=20261207");
        int n = MockLog().Count;
        try { return UntisClient.FetchAccount(Mock, "gym-musterstadt", user, "geheim", "", new DateTime(2026, 12, 7), null, previous); }
        finally { var all = MockLog(); trail = all.GetRange(Math.Min(n, all.Count), all.Count - Math.Min(n, all.Count)); }
    }

    static List<IDictionary<string, object>> Calls(string method)
    {
        var list = new List<IDictionary<string, object>>();
        foreach (var e in trail) if (Json.Str(e, "method") == method) list.Add(e);
        return list;
    }

    static int PathCount(string ending)
    {
        int n = 0;
        foreach (var e in trail) if (Json.Str(e, "path").EndsWith(ending, StringComparison.Ordinal)) n++;
        return n;
    }

    static string Logins()
    {
        var parts = new List<string>();
        foreach (var e in trail) { string m = Json.Str(e, "method"); if (m == "authenticate" || m == "logout") parts.Add(m); }
        return string.Join(",", parts.ToArray());
    }

    static string Keys(IDictionary<string, string> d) { return string.Join(",", new List<string>(d.Keys).ToArray()); }

    static string Snapshot<X>(List<X> list)
    {
        var parts = new List<string>();
        foreach (X x in list) parts.Add(Json.Write(Json.Fields(x)));
        return string.Join("|", parts.ToArray());
    }

    static UntisException Fault(Action a)
    {
        try { a(); }
        catch (UntisException e) { return e; }
        return null;
    }

    static string Kinds(List<ClassregItem> list)
    {
        var kinds = new List<string>();
        foreach (var c in list) kinds.Add(c.Kind);
        kinds.Sort(StringComparer.Ordinal);
        return string.Join(",", kinds.ToArray());
    }

    static void AbrufRobust()
    {
        MockConfig("reset=1");
        try
        {
            // 401: einmal je Sitzung abmelden und neu anmelden
            MockConfig("fehler=" + RestPath + "exams:401:1");
            var acc = Abruf("eltern", null);
            Check("401 einmal: abmelden und neu anmelden", Logins() == "authenticate,logout,authenticate,logout", Logins());
            Check("401 einmal: Tests da, keine Fehler", acc.Children.Count == 2 && acc.Children[0].Exams.Count == 2 && acc.Children[0].Errors.Count == 0 && acc.Children[1].Errors.Count == 0, "");
            MockConfig("reset=1"); MockConfig("fehler=" + RestPath + "exams:401");
            acc = Abruf("eltern", null);
            int anmeldungen = 0; foreach (var e in trail) if (Json.Str(e, "method") == "authenticate") anmeldungen++;
            Check("401 danach: nur eine weitere Anmeldung", anmeldungen == 2, anmeldungen.ToString());
            bool ok = acc.Children.Count == 2 && acc.Error == "";
            foreach (var cd in acc.Children)
                ok = ok && cd.Errors.ContainsKey("exams") && cd.Errors["exams"].StartsWith("HTTP-Fehler 401") && Keys(cd.Errors) == "exams" && cd.Homework.Count > 0;
            Check("401 danach: Fehler des Bereichs, Rest bleibt", ok, "");
            MockConfig("reset=1"); MockConfig("fehler=" + RestPath + "exams:401:1,authenticate:rpc-8504:-1:1");
            var fail = Fault(delegate { Abruf("eltern", null); });
            Check("Neuanmeldung gescheitert: Fehler des Zugangs", fail != null && fail.Code == -8504 && fail.Account && !fail.Connection, fail == null ? "kein Fehler" : fail.Report());
            Check("Neuanmeldung gescheitert: nur eine Wiederholung", Logins() == "authenticate,logout,authenticate", Logins());

            // Kinderliste ohne Antwort: Fehler des Zugangs, die alten Daten bleiben
            foreach (string art in new[] { "abbruch", "503" })
            {
                MockConfig("reset=1"); MockConfig("fehler=" + RestPath + "timetable/menu:" + art);
                fail = Fault(delegate { Abruf("eltern", null); });
                Check("Kinderliste " + art + ": Fehler des Zugangs", fail != null && fail.Connection && !fail.Account && Logins() == "authenticate,logout", fail == null ? "kein Fehler" : fail.Report() + " " + Logins());
            }
            // 401 bleibt auch nach der einen Neuanmeldung: Fehler des Zugangs, nicht eine leere Kinderliste
            foreach (string fehler in new[] { RestPath + "timetable/menu:401", RestPath + "timetable/menu:401," + RestPath + "app/data:401" })
            {
                MockConfig("reset=1"); MockConfig("fehler=" + fehler);
                fail = Fault(delegate { Abruf("eltern", null); });
                Check("Kinderliste 401 danach: Fehler des Zugangs", fail != null && fail.Code == 401 && fail.Account && Logins() == "authenticate,logout,authenticate,logout",
                      fail == null ? "kein Fehler" : fail.Report() + " " + Logins());
            }
            MockConfig("reset=1"); MockConfig("fehler=" + RestPath + "timetable/menu:403");
            acc = Abruf("eltern", null);
            Check("Kinderliste 403: nächste Quelle", Join(acc.Children, delegate (ChildData c) { return c.Child.Name; }) == "Max Muster,Mia Muster", "");

            // unerwartete Antworten: fester Text, nur dieser Bereich
            MockConfig("reset=1"); MockConfig("fehler=rest/view/v1/classreg/homework/list:kaputt");
            acc = Abruf("eltern", null);
            ok = acc.Error == "";
            foreach (var cd in acc.Children)
                ok = ok && Keys(cd.Errors) == "homework" && cd.Errors["homework"] == "Unerwartete Antwort – mit WebUntis 2027.5.4 nicht geprüft."
                     && cd.ErrorsReport["homework"] == "0: Unerwartete Antwort."   // Anzeige mit Version, Diagnose: fester Text (SI-7)
                     && cd.Lessons.Count > 0 && cd.Exams.Count > 0;
            Check("kaputte Antwort: „… mit WebUntis 2027.5.4 nicht geprüft“ nur im Bereich", ok, "");
            MockConfig("reset=1"); MockConfig("startseite=0"); MockConfig("fehler=rest/view/v1/classreg/homework/list:kaputt");
            acc = Abruf("max", null);
            Check("kaputte Antwort, Version unbekannt: kein Hinweis", acc.Children[0].Errors["homework"] == "Unerwartete Antwort." && acc.ServerVersion == "", acc.Children[0].Errors["homework"]);
            MockConfig("reset=1"); MockConfig("fehler=" + RestPath + "messages:403,classreg/absences:503");
            acc = Abruf("max", null);
            Check("403 und Verbindungsfehler nennen die Version nicht", Keys(acc.Children[0].Errors) == "absences" && !acc.Children[0].Errors["absences"].Contains("nicht geprüft")
                  && acc.MessagesError.Length > 0 && !acc.MessagesError.Contains("nicht geprüft"), "");
            MockConfig("reset=1"); MockConfig("fehler=" + RestPath + "exams:keinjson");
            var cd0 = Abruf("eltern", null).Children[0];
            Check("HTML statt JSON: Fehler des Bereichs", Keys(cd0.Errors) == "exams" && cd0.Homework.Count > 0, Keys(cd0.Errors));
            Check("HTML statt JSON (REST): Anzeige mit Version, fester Text der Diagnose „kein JSON“ ohne Hinweis (RFE-2)",
                  cd0.Errors["exams"] == "Unerwartete Antwort – mit WebUntis 2027.5.4 nicht geprüft." && cd0.ErrorsReport["exams"] == "0: " + UntisClient.NoJsonFixed && !UntisClient.NoJsonFixed.Contains("Adresse"), cd0.Errors["exams"]);
            MockConfig("reset=1"); MockConfig("startseite=0"); MockConfig("fehler=" + RestPath + "exams:keinjson");
            string ohneVersion = Abruf("eltern", null).Children[0].Errors["exams"];
            Check("HTML statt JSON, Version unbekannt: der alte Text mit Hinweis",
                  ohneVersion.StartsWith("Unerwartete Antwort (") && ohneVersion.Contains("kein JSON") && ohneVersion.EndsWith("Server-Adresse prüfen.") && !ohneVersion.Contains("nicht geprüft"), ohneVersion);
            MockConfig("reset=1"); MockConfig("fehler=classreg/classregevents:keinjson");
            cd0 = Abruf("eltern", null).Children[0];
            Check("HTML statt JSON im Web-Abruf des Klassenbuchs: mit Version, kein Rückfall",
                  Keys(cd0.Errors) == "classreg" && cd0.Errors["classreg"] == "Unerwartete Antwort – mit WebUntis 2027.5.4 nicht geprüft." && Calls("getClassregEvents").Count == 0, Keys(cd0.Errors));
            Check("-8509: Hinweis auf die Klasse im Abruf, nicht im festen Text (RFE-2)",
                  UntisClient.ErrorText(-8509, "x").EndsWith("Klasse eintragen.") && !UntisClient.ErrorFixed(-8509).Contains("eintragen"), UntisClient.ErrorText(-8509, "x"));
            MockConfig("reset=1"); MockConfig("fehler=getTimetable:rpc-8509");
            cd0 = Abruf("max", null).Children[0];
            Check("-8509 vom Server im Abruf: Meldung mit Hinweis", cd0.Errors.ContainsKey("timetable") && cd0.Errors["timetable"].Contains("Klasse"), Keys(cd0.Errors) + " " + (cd0.Errors.ContainsKey("timetable") ? cd0.Errors["timetable"] : ""));
            MockConfig("reset=1"); MockConfig("classregWeb=404&fehler=getClassregEvents:kaputt");
            cd0 = Abruf("eltern", null).Children[0];
            Check("Text statt Liste im RPC: Fehler des Bereichs", Keys(cd0.Errors) == "classreg" && cd0.Lessons.Count > 0, Keys(cd0.Errors));
            MockConfig("reset=1"); MockConfig("fehler=classreg/classregevents:kaputt");
            cd0 = Abruf("eltern", null).Children[0];
            Check("Text statt Zeilen im Web-Abruf: Fehler des Bereichs mit Version, kein Rückfall",
                  Keys(cd0.Errors) == "classreg" && cd0.Errors["classreg"] == "Unerwartete Antwort – mit WebUntis 2027.5.4 nicht geprüft." && Calls("getClassregEvents").Count == 0 && cd0.Lessons.Count > 0, Keys(cd0.Errors));
            UntisException err;
            int nichts = UntisClient.Guarded<int>(delegate { throw new InvalidOperationException("x"); }, out err);
            Check("Ausnahme beim Auslesen: fester Text", nichts == 0 && err != null && err.Message == "Unerwartete Antwort." && err.Report() == "0: Unerwartete Antwort.", "");
            var abschnitt = new ChildData(new Child(1, "Max"));   // dieselbe Stelle wie im Abruf (Section): Anzeige mit Version, Diagnose fest
            string version = new UntisClient(Mock, "gym-musterstadt").ServerVersion();
            UntisClient.Section<int>(abschnitt, "exams", false, version, delegate { throw new InvalidOperationException("x"); }, delegate { return new List<int>(); });
            Check("Ausnahme beim Auslesen im Abruf: Anzeige mit Version, Diagnose fester Text",
                  version == "2027.5.4" && abschnitt.Errors["exams"] == "Unerwartete Antwort – mit WebUntis 2027.5.4 nicht geprüft." && abschnitt.ErrorsReport["exams"] == "0: Unerwartete Antwort.", version);
            abschnitt = new ChildData(new Child(1, "Max"));
            UntisClient.Section<int>(abschnitt, "exams", false, "", delegate { throw new InvalidOperationException("x"); }, delegate { return new List<int>(); });
            Check("Ausnahme beim Auslesen ohne Version: der feste Text", abschnitt.Errors["exams"] == "Unerwartete Antwort.", abschnitt.Errors["exams"]);
            var account = new UntisException(-8504, "x"); account.Account = true;
            Check("Guarded: Fehler des Zugangs geht weiter", Fault(delegate { UntisClient.Guarded<int>(delegate { throw account; }, out err); }) == account, "");

            // Tage, die es nicht gibt
            MockConfig("reset=1"); MockConfig("ungueltigesDatum=1");
            cd0 = Abruf("max", null).Children[0];
            bool bad = false; foreach (var l in cd0.Lessons) if (l.Date == 20261345) bad = true;
            Check("unmögliche Tage zählen nicht", cd0.Errors.Count == 0 && cd0.Homework.Count == 4 && !bad, Keys(cd0.Errors) + " " + cd0.Homework.Count);
            Check("Parse.Date: Kalender, Schalttag, Überlauf", Parse.Date("2026-02-30") == 0 && Parse.Date(20261345) == 0 && Parse.Date("20261301") == 0
                  && Parse.Date(double.NaN) == 0 && Parse.Date(1e19) == 0 && Parse.Date("2024-02-29") == 20240229, "");
            Check("Parse.Time: Überlauf", Parse.Time(double.NaN) == 0 && Parse.Time(1e19) == 0, "");

            // Verbindungsfehler im Bereich: die letzten Daten bleiben
            MockConfig("reset=1");
            var gut = Abruf("eltern", null);
            string[][] faelle = {
                new[] { RestPath + "exams", "abbruch", "exams" },
                new[] { "rest/view/v1/classreg/homework/list", "503", "homework" },
                new[] { "getTimetable", "503", "timetable" },
                new[] { "rest/view/v1/classreg/homework/list", "502", "homework" } };
            foreach (string[] f in faelle)
            {
                MockConfig("reset=1"); MockConfig("fehler=" + f[0] + ":" + f[1]);
                acc = Abruf("eltern", gut);
                ok = acc.Children.Count == gut.Children.Count && acc.Error == "";
                for (int i = 0; ok && i < acc.Children.Count; i++)
                {
                    ChildData neu = acc.Children[i], alt = gut.Children[i];
                    string a = f[2] == "exams" ? Snapshot(alt.Exams) : f[2] == "homework" ? Snapshot(alt.Homework) : Snapshot(alt.Lessons);
                    string b = f[2] == "exams" ? Snapshot(neu.Exams) : f[2] == "homework" ? Snapshot(neu.Homework) : Snapshot(neu.Lessons);
                    ok = a == b && a.Length > 0 && Keys(neu.Errors) == f[2] && neu.Child.ClassId == alt.Child.ClassId && neu.Child.ClassName == alt.Child.ClassName;
                }
                string text = acc.Children[0].Errors.ContainsKey(f[2]) ? acc.Children[0].Errors[f[2]] : "";
                Check("Verbindungsfehler " + f[1] + " bei " + f[2] + ": letzte Daten bleiben, Fehler dabei", ok && (text.StartsWith("Keine Verbindung") || text.StartsWith("HTTP-Fehler 50")), text);
                var leer = Abruf("eltern", null).Children[0];
                int n = f[2] == "exams" ? leer.Exams.Count : f[2] == "homework" ? leer.Homework.Count : leer.Lessons.Count;
                Check("  ohne letzte Daten: leer, dazu der Fehler", n == 0 && leer.Errors.ContainsKey(f[2]), f[2] + " " + n);
            }
            MockConfig("reset=1"); MockConfig("fehler=classreg/absences:abbruch");
            acc = Abruf("eltern", gut);
            Check("Abwesenheiten ohne Antwort: Klassenbuch und Abwesenheiten bleiben", Kinds(acc.Children[0].Classreg) == Kinds(gut.Children[0].Classreg) && Keys(acc.Children[0].Errors) == "absences", Keys(acc.Children[0].Errors));
            MockConfig("reset=1"); MockConfig("fehler=classreg/classregevents:abbruch");
            acc = Abruf("eltern", gut);
            Check("Klassenbuch ohne Antwort: beide Arten bleiben", Kinds(acc.Children[0].Classreg) == Kinds(gut.Children[0].Classreg) && Keys(acc.Children[0].Errors) == "classreg", Keys(acc.Children[0].Errors));
            MockConfig("reset=1"); MockConfig("fehler=classreg/absences:403");
            cd0 = Abruf("eltern", gut).Children[0];
            Check("Absage des Servers leert den Bereich wie bisher", Keys(cd0.Errors) == "absences" && Kinds(cd0.Classreg) == "entry,entry", Keys(cd0.Errors) + " " + Kinds(cd0.Classreg));

            // Mitteilungen
            MockConfig("reset=1"); MockConfig("messagesRest=403");
            acc = Abruf("max", null);
            Check("Mitteilungen gescheitert: Nachrichten des Tages kommen", acc.MessagesError == "Keine Berechtigung (von der Schule nicht freigegeben)." && Join(acc.Messages, delegate (MessageItem m) { return m.Kind; }) == "news", acc.MessagesError);
            MockConfig("reset=1"); MockConfig("news=404");
            acc = Abruf("max", null);
            Check("Nachrichten des Tages fehlen: kein Fehler", acc.MessagesError == "" && Join(acc.Messages, delegate (MessageItem m) { return m.Kind; }) == "message,message", acc.MessagesError);
            MockConfig("reset=1"); MockConfig("messagesRest=403&news=403");
            acc = Abruf("max", null);
            Check("beide Quellen gescheitert: Fehler, keine Einträge", acc.MessagesError.Length > 0 && acc.Messages.Count == 0, acc.MessagesError);
            MockConfig("reset=1");
            var gutMax = Abruf("max", null);
            MockConfig("fehler=" + RestPath + "messages:abbruch");
            acc = Abruf("max", gutMax);
            var kept = new List<string>(); foreach (var m in acc.Messages) if (m.Kind == "message") kept.Add(m.Subject);
            var before = new List<string>(); foreach (var m in gutMax.Messages) if (m.Kind == "message") before.Add(m.Subject);
            Check("Mitteilungen ohne Antwort: letzte bleiben, Nachrichten des Tages frisch",
                  acc.MessagesError.StartsWith("Keine Verbindung") && kept.Count > 0 && string.Join("|", kept.ToArray()) == string.Join("|", before.ToArray())
                  && Join(acc.Messages, delegate (MessageItem m) { return m.Kind; }).StartsWith("news"), acc.MessagesError);

            // leere Namen
            MockConfig("reset=1"); MockConfig("namenLeer=1");
            acc = Abruf("eltern", null);
            Check("leerer Name: „Kind“ mit Nummer", Join(acc.Children, delegate (ChildData c) { return c.Child.Name; }) == "Kind 1234,Kind 1235", "");
            Check("Vorname: leer, ein Wort, Leerzeichen am Rand", Views.FirstName("") == "" && Views.FirstName("Max Muster") == "Max" && Views.FirstName("  Max  ") == "Max", "");
            Views.Overview(new List<ChildData> { new ChildData(new Child(1, "")), new ChildData(new Child(2, "  ")) }, null, new List<MessageItem>(), new DateTime(2026, 12, 7, 8, 0, 0), 12);
            Check("Übersicht mit leerem Namen stürzt nicht ab", true, "");

            // Rückfälle
            foreach (int status in new[] { 400, 403, 404, 405 })
            {
                MockConfig("reset=1"); MockConfig("homeworkRest=" + status);
                cd0 = Abruf("max", null).Children[0];
                Check("Hausübungen: Rückfall bei " + status, cd0.Errors.Count == 0 && cd0.Homework.Count == 4 && PathCount("api/homeworks/lessons") > 0, Keys(cd0.Errors));
            }
            MockConfig("reset=1"); MockConfig("homeworkRest=500");
            cd0 = Abruf("max", null).Children[0];
            Check("Hausübungen: kein Rückfall bei 500", cd0.Errors.ContainsKey("homework") && cd0.Errors["homework"].StartsWith("HTTP-Fehler 500") && PathCount("api/homeworks/lessons") == 0, "");

            // Zeitraum bei -7004 und -8507
            MockConfig("reset=1"); MockConfig("fehler=getTimetable:rpc-7004:1");
            cd0 = Abruf("max", null).Children[0];
            Check("-7004: Zeitraum 13, dann 6", cd0.Lessons.Count > 0 && Spans() == "13,6", Spans());
            MockConfig("reset=1"); MockConfig("fehler=getTimetable:rpc-8507:2");
            cd0 = Abruf("max", null).Children[0];
            Check("-8507: Zeitraum 13, 6, dann 2", cd0.Lessons.Count > 0 && Spans() == "13,6,2", Spans());
            MockConfig("reset=1"); MockConfig("fehler=getTimetable:rpc-7004");
            cd0 = Abruf("max", null).Children[0];
            Check("-7004 immer: 13, 6, 2, 0, dann Ferien ohne Fehler", cd0.Lessons.Count == 0 && cd0.Errors.Count == 0 && Spans() == "13,6,2,0", Spans());

            // Klassenbuch ohne Element bei -32602, gelöschte Tests, Reihenfolge
            MockConfig("reset=1"); MockConfig("classregWeb=404&classregElement=0");
            cd0 = Abruf("max", null).Children[0];
            var elements = new List<string>(); foreach (var e in Calls("getClassregEvents")) elements.Add(Json.Bool(e, "element") ? "mit" : "ohne");
            int entries = 0; foreach (var c in cd0.Classreg) if (c.Kind == "entry") entries++;
            Check("getClassregEvents: -32602 mit Element, dann ohne", string.Join(",", elements.ToArray()) == "mit,ohne" && entries == 2 && cd0.Errors.Count == 0, string.Join(",", elements.ToArray()));
            MockConfig("reset=1"); MockConfig("examsDeleted=1");
            cd0 = Abruf("max", null).Children[0];
            bool geloescht = false; foreach (var x in cd0.Exams) if (x.Name == "Gelöscht") geloescht = true;
            Check("gelöschte Tests bleiben weg", cd0.Exams.Count == 2 && !geloescht, cd0.Exams.Count.ToString());
            MockConfig("reset=1");
            Abruf("max", null);
            int ixClass = -1, ixAbs = -1;
            for (int i = 0; i < trail.Count; i++)
            {
                if (ixClass < 0 && Json.Str(trail[i], "path").EndsWith("classreg/classregevents", StringComparison.Ordinal)) ixClass = i;
                if (ixAbs < 0 && Json.Str(trail[i], "path").EndsWith("absences/students", StringComparison.Ordinal)) ixAbs = i;
            }
            Check("Klassenbucheinträge vor den Abwesenheiten", ixClass >= 0 && ixAbs > ixClass, ixClass + " " + ixAbs);
        }
        finally { MockConfig("reset=1"); }
    }

    static string Spans()
    {
        var parts = new List<string>();
        foreach (var e in Calls("getTimetable")) parts.Add(Json.Int(e, "span").ToString());
        return string.Join(",", parts.ToArray());
    }
}
