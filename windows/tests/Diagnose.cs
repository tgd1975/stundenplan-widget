// Diagnose (SI-7): Regeln, Mock, gemeinsame Fälle, Kennungen, feste Fehlertexte
using System;
using System.Collections.Generic;
using System.IO;
using System.Net;
using System.Text;
using System.Threading;
using StundenplanWidget;

partial class T
{
    static void DiagnoseRules()
    {
        var kv = new Dictionary<string, object>();
        kv["displayName"] = "Mia Muster"; kv["status"] = "CONFIRMED"; kv["day"] = "2026-12-07"; kv["start"] = "2026-12-07T08:00:00+01:00";
        kv["time"] = "08:15"; kv["empty"] = ""; kv["yes"] = "true"; kv["no"] = "false"; kv["n"] = 7; kv["flag"] = true; kv["none"] = null; kv["ratio"] = 1.5m;
        var r = (IDictionary<string, object>)Diagnose.Anonymize(kv);
        Check("Text → Platzhalter mit Länge", (string)r["displayName"] == "<Text, 10 Zeichen>", (string)r["displayName"]);
        Check("behaltener Schlüssel (status)", (string)r["status"] == "CONFIRMED", (string)r["status"]);
        Check("Datum, Zeitstempel, Uhrzeit bleiben", (string)r["day"] == "2026-12-07" && (string)r["start"] == "2026-12-07T08:00:00+01:00" && (string)r["time"] == "08:15", "");
        Check("leer, true, false bleiben", (string)r["empty"] == "" && (string)r["yes"] == "true" && (string)r["no"] == "false", "");
        Check("Zahlen, Wahrheitswerte, null bleiben", (int)r["n"] == 7 && (bool)r["flag"] && r["none"] == null && (decimal)r["ratio"] == 1.5m, "");
        Check("Zeichen wie in Python gezählt (Umlaut, Emoji)", (string)Diagnose.Anonymize("Größe") == "<Text, 5 Zeichen>" && (string)Diagnose.Anonymize("a\U0001F600b") == "<Text, 3 Zeichen>", (string)Diagnose.Anonymize("a\U0001F600b"));
        Check("Datum nur ganz, nicht als Teil", (string)Diagnose.Anonymize("am 2026-12-07 war es") == "<Text, 20 Zeichen>" && (string)Diagnose.Anonymize("2026-12-07x") == "<Text, 11 Zeichen>", (string)Diagnose.Anonymize("2026-12-07x"));

        var five = FiktivTeachers();   // die fünf Lehrernamen aus gemeinsam/fiktiv.json
        var cut = (System.Collections.IList)Diagnose.Anonymize(five);
        Check("Liste auf 3 Einträge plus Hinweis", five.Count == 5 && cut.Count == 4 && (string)cut[0] == "<Text, " + ((string)five[0]).Length + " Zeichen>" && (string)cut[3] == "… 5 Einträge insgesamt", cut.Count + " " + cut[cut.Count - 1]);
        var three = (System.Collections.IList)Diagnose.Anonymize(new List<object> { 1, 2, 3 });
        Check("drei Einträge bleiben, ohne Hinweis", three.Count == 3, three.Count.ToString());
        var roles = new Dictionary<string, object>();
        roles["roles"] = new List<object> { "STUDENT", "PARENT" }; roles["names"] = new List<object> { "Max" };
        var ar = (IDictionary<string, object>)Diagnose.Anonymize(roles);
        Check("Liste unter behaltenem Schlüssel bleibt, sonst Platzhalter", ((System.Collections.IList)ar["roles"])[1].Equals("PARENT") && ((System.Collections.IList)ar["names"])[0].Equals("<Text, 3 Zeichen>"), "");
        object deep = "geheim";
        for (int i = 0; i < 14; i++) { var d = new Dictionary<string, object>(); d["k"] = deep; deep = d; }
        string flat = Json2(Diagnose.Anonymize(deep));
        Check("Tiefe 12, danach „…“", flat.Contains("\"…\"") && !flat.Contains("geheim") && !flat.Contains("<Text"), flat.Length + " Zeichen");
        object d12 = "x";
        for (int i = 0; i < 12; i++) { var d = new Dictionary<string, object>(); d["k"] = d12; d12 = d; }
        Check("Tiefe 12 noch erlaubt", Json2(Diagnose.Anonymize(d12)).Contains("<Text, 1 Zeichen>"), "");
        Check("Schlüssel wie unter Linux", Diagnose.KeepStringKeys.Length == 20 && Array.IndexOf(Diagnose.KeepStringKeys, "messageKey") >= 0 && Array.IndexOf(Diagnose.KeepStringKeys, "layout") >= 0
              && Array.IndexOf(Diagnose.KeepStringKeys, "displayName") < 0 && Array.IndexOf(Diagnose.KeepStringKeys, "sessionId") < 0, Diagnose.KeepStringKeys.Length.ToString());

        // Format wie Python json.dumps(indent=1, ensure_ascii=False)
        var o = new Dictionary<string, object>();
        o["a"] = new List<object> { 1, "x\"y\\z\n", null, true };
        o["b"] = new Dictionary<string, object>(); o["c"] = new List<object>(); o["ü"] = "Größe";
        string expected = "{\n \"a\": [\n  1,\n  \"x\\\"y\\\\z\\n\",\n  null,\n  true\n ],\n \"b\": {},\n \"c\": [],\n \"ü\": \"Größe\"\n}";
        Check("JSON-Format wie Python (Einzug 1, ohne ASCII-Zwang)", Json2(o) == expected, Json2(o).Replace("\n", "|"));
        Check("Hinweis nach dem Speichern wie unter Linux", Diagnose.SavedNote("x.json").Contains("Namen und Texte sind durch Platzhalter ersetzt, Kennungen durch fortlaufende Nummern. Bitte vor dem Weitergeben kurz durchsehen.")
              && Diagnose.SavedNote(Path.Combine(Path.Combine("Users", "max"), "x.json")).StartsWith("Gespeichert: x.json. Enthalten sind") && !Diagnose.SavedNote(Path.Combine(Path.Combine("Users", "max"), "x.json")).Contains("max"), "");
        Check("Dateiname", Diagnose.DefaultFileName == "stundenplan-diagnose.json", "");
    }

    static Account Acc(string user, string pass)
    {
        var a = new Account(); a.Id = "t1"; a.Server = Mock; a.School = "gym-musterstadt"; a.User = user; a.Password = pass;
        return a;
    }

    /// Alle Texte eines Baums, die nicht unter einem behaltenen Schlüssel stehen, kein Datum sind und nicht leer.
    static void CollectTexts(object v, string key, List<string> into)
    {
        var d = v as IDictionary<string, object>;
        if (d != null) { foreach (var kv in d) CollectTexts(kv.Value, kv.Key, into); return; }
        var l = v as System.Collections.IList;
        if (l != null) { foreach (object x in l) CollectTexts(x, key, into); return; }
        string s = v as string;
        if (s != null && s.Length >= 4 && Array.IndexOf(Diagnose.KeepStringKeys, key) < 0 && s != "true" && s != "false"
            && !System.Text.RegularExpressions.Regex.IsMatch(s, @"^[\d\-T :.Z+]+$")) into.Add(s);
    }

    static void DiagnoseMock()
    {
        Get(Mock + "/_config?examsRest=200");
        var accounts = new List<Account> { Acc("max", "geheim"), Acc("eltern", "geheim") };
        accounts[1].Id = "t2";
        var bad = Acc("max", "falsch"); bad.Id = "t3";
        accounts.Add(bad);
        var incomplete = new Account(); incomplete.Id = "t4";
        accounts.Add(incomplete);
        string json = Diagnose.Report(accounts, new DateTime(2026, 12, 7, 21, 45, 0), DateTime.Today);

        var root = Json.Obj(Json.Parse(json));
        Check("Version 2, created", Json.Int(root, "version") == 2 && Json.Str(root, "created") == "2026-12-07T21:45", Json.Str(root, "created"));
        var accs = Json.Arr(Json.Get(root, "accounts"));
        Check("drei Zugänge (der unvollständige fehlt)", accs != null && accs.Count == 3, accs == null ? "null" : accs.Count.ToString());
        if (accs == null || accs.Count < 3) return;
        var a1 = Json.Obj(accs[0]); var a2 = Json.Obj(accs[1]); var a3 = Json.Obj(accs[2]);
        Check("Zugang 1: ein Kind, Format", Json.Int(a1, "account") == 1 && Json.Get(a1, "error") == null && Json.Int(a1, "children") == 1
              && Json.Arr(Json.Get(a1, "sectionErrors")).Count == 1 && Json.Get(a1, "messagesError") is string && Json.Str(a1, "messagesError") == "", json.Substring(0, Math.Min(200, json.Length)).Replace("\n", "|"));
        Check("Zugang 2 (Eltern): zwei Kinder", Json.Int(a2, "account") == 2 && Json.Int(a2, "children") == 2 && Json.Arr(Json.Get(a2, "sectionErrors")).Count == 2, Json.Int(a2, "children").ToString());
        Check("Zugang 3: Anmeldefehler im Eintrag, ohne Kinder", Json.Str(a3, "error") == "-8504: Benutzername oder Passwort falsch." && !a3.ContainsKey("children"), Json.Str(a3, "error"));
        var calls = Json.Arr(Json.Get(a1, "calls"));
        bool shape = calls != null && calls.Count > 5;
        var whats = new List<string>();
        if (shape) foreach (object c in calls)
        {
            var cd = Json.Obj(c);
            if (cd == null || !cd.ContainsKey("what") || !cd.ContainsKey("status") || !cd.ContainsKey("body") || cd.Count != 3) shape = false;
            else whats.Add(Json.Str(cd, "what"));
        }
        Check("calls: what, status, body", shape, calls == null ? "null" : calls.Count + " Aufrufe");
        Check("Aufrufe der Sitzung aufgezeichnet", whats.Contains("rpc:authenticate") && whats.Contains("api/rest/view/v1/app/data") && whats.Contains("rpc:logout")
              && whats.Exists(delegate (string w) { return w.EndsWith("/exams"); }), string.Join(",", whats.ToArray()));
        Check("Version der Schule im Eintrag (Zugang 1) und unbekannt bei Anmeldefehler (Zugang 3)", Json.Str(a1, "serverVersion") == "2027.5.4" && Json.Str(a3, "serverVersion") == "", Json.Str(a1, "serverVersion"));
        Check("Reihenfolge der Schlüssel wie unter Linux", json.IndexOf("\"account\"") < json.IndexOf("\"error\"") && json.IndexOf("\"error\"") < json.IndexOf("\"serverVersion\"") && json.IndexOf("\"serverVersion\"") < json.IndexOf("\"children\"")
              && json.IndexOf("\"children\"") < json.IndexOf("\"sectionErrors\"") && json.IndexOf("\"sectionErrors\"") < json.IndexOf("\"messagesError\"")
              && json.IndexOf("\"messagesError\"") < json.IndexOf("\"calls\""), "");

        // SI-7: kein Name, kein Text, kein Passwort, kein Token, kein Sitzungsschlüssel
        var log = (object[])Json.Parse(Get(Mock + "/_log"));
        var secrets = new List<string>();
        foreach (object o in log)
        {
            var d = (IDictionary<string, object>)o;
            string auth = Json.Str(d, "auth"), cookie = Json.Str(d, "cookie");
            if (auth.StartsWith("Bearer ") && auth.Length > 20) secrets.Add(auth.Substring(7));
            int at = cookie.IndexOf("JSESSIONID=");
            if (at >= 0) { string sid = cookie.Substring(at + 11).Split(';')[0]; if (sid.Length > 8) secrets.Add(sid); }
        }
        Check("Token und Sitzungsschlüssel im Mitschnitt des Mock gefunden", secrets.Count > 4, secrets.Count.ToString());
        bool leak = false; string leaked = "";
        foreach (string sec in secrets) if (json.Contains(sec)) { leak = true; leaked = sec.Substring(0, 6) + "…"; }
        Check("kein Token und kein Sitzungsschlüssel in der Datei", !leak, leaked);
        string[] mockTexts = { "geheim", "\"falsch\"", "Max Muster", "Mia Muster", "Eltern Muster", "MusMax", "MusMia", "Gymnasium Musterstadt", "gym-musterstadt", "Musterstr", "Musterstadt",
                               "Schulfrei am Freitag", "Elternabend", "Schmidt", "Mathematik", "Deutsch", "Schularbeit", "Fortbildung", "Hausübung", "4711" };
        var found = new List<string>();
        foreach (string t in mockTexts) if (json.Contains(t)) found.Add(t);
        Check("keine Namen und Texte aus dem Mock-Server", found.Count == 0, string.Join(", ", found.ToArray()));
        Check("kein Benutzername als Wert", !json.Contains("\"max\"") && !json.Contains("\"eltern\""), "");

        // jeder Text der echten Antworten, der nicht zu den behaltenen Werten zählt, fehlt in der Datei
        var texts = new List<string>();
        foreach (var acct in new[] { Acc("max", "geheim"), Acc("eltern", "geheim") })
        {
            var trace = new List<TraceEntry>();
            UntisClient.FetchAccount(acct.Server, acct.School, acct.User, acct.Password, "", DateTime.Today, trace);
            foreach (var t in trace) CollectTexts(t.Body, "", texts);
        }
        var missed = new List<string>();
        foreach (string t in texts) if (json.Contains(t)) missed.Add(t);
        Check("alle Texte der Antworten ersetzt (" + texts.Count + " geprüft)", texts.Count > 40 && missed.Count == 0, string.Join(" | ", missed.ToArray()));

        // Fehlertexte ohne Server
        var down = Acc("max", "geheim"); down.Server = "http://127.0.0.1:1";
        var entry = Diagnose.AccountEntry(1, down, DateTime.Today, new Dictionary<string, int>());
        string err = (string)entry["error"];
        Check("Verbindungsfehler: fester Text mit Typname, ohne Servername", System.Text.RegularExpressions.Regex.IsMatch(err, @"^0: Keine Verbindung \([A-Za-z0-9_]+\)$"), err);
        Check("kein Passwort im Fehlerbericht", !Json2(entry).Contains("geheim"), "");
        string path = Path.Combine(Path.GetTempPath(), "stundenplan-diagnose-test-" + Guid.NewGuid().ToString("N") + ".json");
        try
        {
            Diagnose.Write(path, json);
            byte[] bytes = File.ReadAllBytes(path);
            Check("Datei ohne BOM, wieder lesbar", bytes.Length > 3 && bytes[0] == (byte)'{' && Json.Obj(Json.Parse(File.ReadAllText(path, Encoding.UTF8))) != null, bytes.Length + " Bytes");
        }
        finally { try { File.Delete(path); } catch { } }
    }
    // ------------------------------------------------------------ Diagnose: gemeinsame Fälle und feste Fehlertexte (SI-7)
    const string DiagnoseFile = "gemeinsam/faelle/diagnose.json";

    static bool IsNum(object o) { return Diagnose.NumberKey(o) != null; }

    /// Mathematisch gleich, ohne Rundung (Vergleichsschlüssel der Diagnose: 1.5 = 1.50, 0.0 = 0, 1234 = 1.234e3).
    static bool NumEq(object a, object b) { return Diagnose.NumberKey(a) == Diagnose.NumberKey(b); }

    /// Gleich als JSON: Zahlen numerisch (1.5 = 1.5, 0.0 = 0), Objekte ohne Rücksicht auf die Reihenfolge.
    static bool JsonEq(object a, object b, string path, out string diff)
    {
        diff = "";
        if (a == null || b == null) { if (a == b) return true; diff = path + ": " + (a ?? "null") + " / " + (b ?? "null"); return false; }
        if (a is bool || b is bool) { if (a is bool && b is bool && (bool)a == (bool)b) return true; diff = path + ": bool"; return false; }
        if (IsNum(a) && IsNum(b)) { if (NumEq(a, b)) return true; diff = path + ": " + a + " / " + b; return false; }
        string sa = a as string, sb = b as string;
        if (sa != null || sb != null) { if (sa == sb) return true; diff = path + ": " + sa + " / " + sb; return false; }
        var da = a as IDictionary<string, object>; var db = b as IDictionary<string, object>;
        if (da != null || db != null)
        {
            if (da == null || db == null || da.Count != db.Count) { diff = path + ": Objekt, " + (da == null ? "-" : da.Count.ToString()) + " / " + (db == null ? "-" : db.Count.ToString()); return false; }
            foreach (var kv in da)
            {
                if (!db.ContainsKey(kv.Key)) { diff = path + "/" + kv.Key + ": fehlt in erwartet"; return false; }
                if (!JsonEq(kv.Value, db[kv.Key], path + "/" + kv.Key, out diff)) return false;
            }
            return true;
        }
        var la = a as System.Collections.IList; var lb = b as System.Collections.IList;
        if (la == null || lb == null || la.Count != lb.Count) { diff = path + ": Liste"; return false; }
        for (int i = 0; i < la.Count; i++) if (!JsonEq(la[i], lb[i], path + "[" + i + "]", out diff)) return false;
        return true;
    }

    static IDictionary<string, object> LoadDiagnoseFile()
    {
        string file = FindInRepo(DiagnoseFile);
        if (file == null) return null;
        // Zahlen als Rohtext (RawJson): die Fälle enthalten Zahlen außerhalb von double, decimal und Int64. Der Leser kürzt
        // keine Schlüssel und nimmt den leeren Schlüssel (anders als der frühere JavaScriptSerializer).
        return Json.Obj(RawJson.Parse(File.ReadAllText(file, Encoding.UTF8)));
    }

    static void DiagnoseCases()
    {
        var root = LoadDiagnoseFile();
        if (root == null) { Check("Testfälle der Diagnose gefunden (" + DiagnoseFile + "; STUNDENPLAN_REPO setzen)", false, ""); return; }
        var cases = Json.Arr(Json.Get(root, "faelle"));
        Check("Testfälle gelesen", Json.Int(root, "version") == 1 && cases != null && cases.Count >= 54, cases == null ? "null" : cases.Count.ToString());
        if (cases == null) return;
        foreach (object co in cases)
        {
            var c = Json.Obj(co);
            var input = Json.Arr(Json.Get(c, "eingabe")); var expected = Json.Arr(Json.Get(c, "erwartet"));
            var ids = new Dictionary<string, int>();   // je Fall eine leere Tabelle, alle Antworten des Falls teilen sie
            string diff = "";
            bool ok = input != null && expected != null && input.Count == expected.Count;
            for (int i = 0; ok && i < input.Count; i++)
                ok = JsonEq(Diagnose.Anonymize(input[i], ids), expected[i], "[" + i + "]", out diff);
            Check("Fall " + Json.Str(c, "name"), ok, diff);
        }
    }

    /// Anonymisiert JSON-Text (Zahlen als Rohtext) mit einer Tabelle und gibt das JSON zurück.
    static string AnonText(string json, Dictionary<string, int> ids)
    {
        return Json2(Diagnose.Anonymize(RawJson.Parse(json), ids));
    }

    /// Kennungen in jeder Schreibweise und Größe (Regel des Besitzers, SI-7): jede Zahl > 0 unter einem Kennungsschlüssel
    /// wird zur Ersatznummer, gleiche Nummer genau bei mathematisch gleichem Wert, nie der Rohtext.
    static void DiagnoseNumbers()
    {
        string big = "1" + new string('0', 399), big2 = "9" + new string('8', 399);
        var ids = new Dictionary<string, int>();
        // 1234 in allen Schreibweisen: eine Nummer
        string json = AnonText("{\"a\":1234,\"b\":1234.0,\"c\":1234e0,\"d\":1.234e3,\"e\":12340e-1,\"f\":1234e0000000,\"g\":0.1234e4,\"h\":1234E+0,\"i\":1234.000e000,\"j\":123400e-2}", ids);
        var r = Json.Obj(RawJson.Parse(json));
        Check("ohne Kennungsschlüssel bleiben Zahlen unverändert stehen", json.Contains("\"f\": 1234e0000000") && r.Count == 10, json.Replace("\n", "|"));
        ids = new Dictionary<string, int>();
        json = AnonText("{\"aId\":1234,\"bId\":1234.0,\"cId\":1234e0,\"dId\":1.234e3,\"eId\":12340e-1,\"fId\":1234e0000000,\"gId\":0.1234e4,\"hId\":1234E+0,\"iId\":1234.000e000,\"jId\":123400e-2,\"kId\":1234e-0,\"lId\":[1234, 1.234e3]}", ids);
        r = Json.Obj(RawJson.Parse(json));
        bool all1 = true;
        foreach (var kv in r) if (!(kv.Key == "lId" ? Is(((System.Collections.IList)kv.Value)[0], 1) && Is(((System.Collections.IList)kv.Value)[1], 1) : Is(kv.Value, 1))) all1 = false;
        Check("1234 in jeder Schreibweise = eine Nummer", all1 && ids.Count == 1, json.Replace("\n", "|"));
        Check("Ziffern-Schlüssel \"01234\" teilt die Nummer", Json2(Diagnose.Anonymize(RawJson.Parse("{\"01234\":{\"x\":1},\"qId\":1.234e3}"), ids)).Replace("\n", "").Replace(" ", "") == "{\"1\":{\"x\":1},\"qId\":1}", "");

        // verschiedene Werte: verschiedene Nummern, auch wenn sie als double oder decimal gleich wären
        ids = new Dictionary<string, int>();
        json = AnonText("{\"aId\":1.5,\"bId\":1.50000000000000000001,\"cId\":1.50,\"dId\":1500e-3,\"eId\":0.15e1,\"fId\":12345678901234567890,\"gId\":12345678901234567891,\"hId\":123456789e400,\"iId\":1.23456789e408,"
                        + "\"jId\":1e-400,\"kId\":0.1e-399,\"lId\":" + big + ",\"mId\":1e399,\"nId\":" + big2 + ",\"oId\":1e99999999999999999999,\"pId\":10e99999999999999999998,\"qId\":1e99999999999999999998,\"rId\":1e-99999999999999999999,\"sId\":0.1e-99999999999999999998}", ids);
        r = Json.Obj(RawJson.Parse(json));
        var expect = new Dictionary<string, int> { { "aId", 1 }, { "bId", 2 }, { "cId", 1 }, { "dId", 1 }, { "eId", 1 }, { "fId", 3 }, { "gId", 4 }, { "hId", 5 }, { "iId", 5 },
            { "jId", 6 }, { "kId", 6 }, { "lId", 7 }, { "mId", 7 }, { "nId", 8 }, { "oId", 9 }, { "pId", 9 }, { "qId", 10 }, { "rId", 11 }, { "sId", 11 } };
        var wrong = new List<string>();
        foreach (var kv in expect) if (!r.ContainsKey(kv.Key) || !Is(r[kv.Key], kv.Value)) wrong.Add(kv.Key + "=" + (r.ContainsKey(kv.Key) ? r[kv.Key] : "fehlt") + " statt " + kv.Value);
        Check("verschiedene Werte, gleiche Werte (ohne Rundung, beliebig groß)", wrong.Count == 0, string.Join(", ", wrong.ToArray()));
        Check("nie der Rohtext", !json.Contains("e400") && !json.Contains("e-400") && !json.Contains("e408") && !json.Contains("0000000000") && !json.Contains("12345678901234567890"), json.Length + " Zeichen");

        // Ziffern-Schlüssel in beliebiger Länge teilen die Nummer mit der Zahl
        ids = new Dictionary<string, int>();
        json = AnonText("{\"" + big + "\":{\"x\":1},\"personId\":" + big + ",\"" + big2 + "\":2,\"studentId\":1e399,\"000" + big2 + "\":3,\"1000\":4,\"kId\":1e3}", ids);
        r = Json.Obj(RawJson.Parse(json));
        Check("400-stellige Ziffern-Schlüssel und Zahlen teilen die Nummer", r.ContainsKey("1") && Is(r["personId"], 1) && r.ContainsKey("2") && Is(r["studentId"], 1) && Is(r["kId"], 3) && r.ContainsKey("3") && !json.Contains(big), json.Length + " Zeichen, " + r.Count + " Schlüssel");

        // null, negativ und Null bleiben (in der Schreibweise der Antwort), keine Nummer verbraucht
        ids = new Dictionary<string, int>();
        json = AnonText("{\"aId\":0,\"bId\":0.0,\"cId\":-1,\"dId\":-1234e0,\"eId\":0e5,\"fId\":-0,\"gId\":[0,-1],\"hId\":1e-400}", ids);
        r = Json.Obj(RawJson.Parse(json));
        Check("0, negative und 0e5 bleiben; die nächste Kennung ist 1", json.Contains("\"dId\": -1234e0") && json.Contains("\"eId\": 0e5") && Is(r["hId"], 1) && ids.Count == 1, json.Replace("\n", "|"));
        Check("Zahlenvergleich: 1.5 ≠ 1.50000000000000000001, 0.0 = 0, -0 = 0",
              !NumEq(new RawNumber("1.5"), new RawNumber("1.50000000000000000001")) && NumEq(new RawNumber("0.0"), new RawNumber("0")) && NumEq(new RawNumber("-0"), new RawNumber("0")) && NumEq(1234, new RawNumber("1.234e3"))
              && NumEq(1234.0, 1234m) && NumEq(new RawNumber("1e0"), 1), "");
        // der Mitschnitt einer echten Antwort (UntisClient): Zahlen als Rohtext, nicht über double oder decimal (was der Leser der App
        // selbst nicht mehr liest, etwa 123456789e400, kommt gar nicht erst in den Mitschnitt: dann „Unerwartete Antwort – kein JSON.“)
        using (var fake = new FakeServer())
        {
            fake.Handler = delegate (string path, string body)
            {
                return new Reply(200, "{\"jsonrpc\":\"2.0\",\"id\":\"x\",\"result\":{\"personId\":1.234e3,\"klasseId\":1234,\"studentIds\":[12340e-1,1234567890123456789012345678901234567890],\"n\":1e300}}");
            };
            var cl = new UntisClient(fake.Url, "gym-musterstadt");
            cl.Trace = new List<TraceEntry>();
            cl.Rpc("getPerson", null);
            string tj = Json2(Diagnose.Anonymize(cl.Trace[0].Body, new Dictionary<string, int>()));
            Check("Antwort mit Zahlen in jeder Form: Kennungen zu Nummern", tj.Replace("\n", "").Replace(" ", "") == "{\"personId\":1,\"klasseId\":1,\"studentIds\":[1,2],\"n\":1e300}", tj.Replace("\n", "|"));
        }
        Check("Leser: ungültiges JSON wird abgelehnt", Thrown2("{\"a\":01}") && Thrown2("{\"a\":1.}") && Thrown2("{\"a\":1e}") && Thrown2("[1,]") && Thrown2("{\"a\":1} x") && !Thrown2("[1e400,-0,\"\\u00e4\\ud83d\\ude00\"]"), "");
    }

    static bool Is(object v, int n) { return NumEq(v, n); }

    static bool Thrown2(string json)
    {
        try { RawJson.Parse(json); return false; } catch (FormatException) { return true; }
    }

    /// Ein kleiner Server auf dem eigenen Rechner, der je Anfrage eine feste Antwort gibt (für Fehlerfälle, die der Mock nicht kennt).
    class Reply
    {
        public int Status; public string Body;
        public Reply(int status, string body) { Status = status; Body = body; }
    }

    class FakeServer : IDisposable
    {
        readonly System.Net.Sockets.TcpListener listener;
        readonly System.Threading.Thread thread;
        public Func<string, string, Reply> Handler;   // (Pfad mit Query, Inhalt) → Antwort
        public string Url { get { return "http://127.0.0.1:" + ((IPEndPoint)listener.LocalEndpoint).Port; } }

        public FakeServer()
        {
            listener = new System.Net.Sockets.TcpListener(IPAddress.Loopback, 0);
            listener.Start();
            thread = new System.Threading.Thread(Loop);
            thread.IsBackground = true;
            thread.Start();
        }

        void Loop()
        {
            while (true)
            {
                System.Net.Sockets.TcpClient cl;
                try { cl = listener.AcceptTcpClient(); } catch { return; }
                try { Serve(cl); } catch { }
                finally { try { cl.Close(); } catch { } }
            }
        }

        void Serve(System.Net.Sockets.TcpClient cl)
        {
            var st = cl.GetStream();
            var buf = new List<byte>();
            var one = new byte[4096];
            int head = -1;
            while (head < 0)
            {
                int n = st.Read(one, 0, one.Length);
                if (n <= 0) return;
                for (int i = 0; i < n; i++) buf.Add(one[i]);
                string t = Encoding.ASCII.GetString(buf.ToArray());
                head = t.IndexOf("\r\n\r\n", StringComparison.Ordinal);
            }
            string header = Encoding.ASCII.GetString(buf.ToArray(), 0, head);
            int length = 0;
            foreach (string line in header.Split('\n'))
                if (line.StartsWith("Content-Length:", StringComparison.OrdinalIgnoreCase)) int.TryParse(line.Substring(15).Trim(), out length);
            while (buf.Count - (head + 4) < length)
            {
                int n = st.Read(one, 0, one.Length);
                if (n <= 0) break;
                for (int i = 0; i < n; i++) buf.Add(one[i]);
            }
            string body = Encoding.UTF8.GetString(buf.ToArray(), head + 4, Math.Max(0, buf.Count - (head + 4)));
            string[] first = header.Split('\r')[0].Split(' ');
            Reply r = Handler(first.Length > 1 ? first[1] : "", body);
            byte[] data = Encoding.UTF8.GetBytes(r.Body);
            byte[] h = Encoding.ASCII.GetBytes("HTTP/1.1 " + r.Status + " X\r\nContent-Type: application/json; charset=utf-8\r\nContent-Length: " + data.Length + "\r\nConnection: close\r\n\r\n");
            st.Write(h, 0, h.Length);
            st.Write(data, 0, data.Length);
            st.Flush();
        }

        public void Dispose() { try { listener.Stop(); } catch { } }
    }

    /// Der feste Text der Diagnose zu dem, was die Aktion wirft.
    static string Thrown(Action a)
    {
        try { a(); }
        catch (Exception e) { return UntisException.ReportOf(e); }
        return "(kein Fehler)";
    }

    static System.Text.RegularExpressions.Regex TemplateRe(string vorlage)
    {
        string r = System.Text.RegularExpressions.Regex.Escape(vorlage);
        r = r.Replace("<Typname>", "[A-Za-z0-9_]+").Replace("<Status>", "-?[0-9]+").Replace("<Code>", "-?[0-9]+")
             .Replace("<errorCode>", "[A-Za-z0-9_-]{1,40}").Replace("<messageKey>", "[A-Za-z0-9_-]{1,40}");
        return new System.Text.RegularExpressions.Regex("^" + r + "\\z", System.Text.RegularExpressions.RegexOptions.CultureInvariant);
    }

    static void DiagnoseErrorTexts()
    {
        var root = LoadDiagnoseFile();
        if (root == null) { Check("Fehlertexte gefunden (" + DiagnoseFile + "; STUNDENPLAN_REPO setzen)", false, ""); return; }
        var texts = Json.Arr(Json.Get(root, "fehlertexte"));
        Check("Fehlertexte gelesen", texts != null && texts.Count >= 28, texts == null ? "null" : texts.Count.ToString());
        if (texts == null) return;

        // Was Windows je Art erzeugt. Die Diagnose zeigt nur diese festen Texte: nichts vom Server, Zugang oder System.
        var made = new Dictionary<string, string>();
        const string Leak = "Max Muster";   // Text, der nirgends im Bericht stehen darf (kommt vom „Server“ oder aus der Ausnahme)
        using (var fake = new FakeServer())
        {
            string mode = "";
            fake.Handler = delegate (string path, string body)
            {
                if (mode == "kein_token") return new Reply(200, "<html>" + Leak + "</html>");
                if (path.Contains("api/token/new")) return new Reply(200, "tok");
                switch (mode)
                {
                    case "http_status": return new Reply(500, "{}");
                    case "http_status_mit_errorcode": return new Reply(500, "{\"errorCode\":\"ERR_X\"}");
                    case "http_status_errorcode_ungueltig": return new Reply(500, "{\"errorCode\":\"" + Leak + "\"}");
                    case "http_status_errorcode_zahl": return new Reply(500, "{\"errorCode\":123}");
                    case "http_403": return new Reply(403, "{\"errorCode\":\"FORBIDDEN\"}");
                    case "http_404": return new Reply(404, "");
                    case "http_umleitung": return new Reply(302, "");
                    case "rpc_code_bekannt": return new Reply(200, "{\"jsonrpc\":\"2.0\",\"id\":\"x\",\"error\":{\"code\":-8504,\"message\":\"" + Leak + "\"}}");
                    case "rpc_code_unbekannt": return new Reply(200, "{\"jsonrpc\":\"2.0\",\"id\":\"x\",\"error\":{\"code\":-9999,\"message\":\"" + Leak + "\"}}");
                    case "kein_json": return new Reply(200, "<html>" + Leak + "</html>");
                    case "unerwartete_antwort": return new Reply(200, "[\"" + Leak + "\"]");
                    case "keine_sitzung": return new Reply(200, "{\"jsonrpc\":\"2.0\",\"id\":\"x\",\"result\":{}}");
                    case "klasse_nicht_gefunden": return new Reply(200, "{\"jsonrpc\":\"2.0\",\"id\":\"x\",\"result\":[{\"id\":1,\"name\":\"5a\"}]}");
                    case "messagekey_gueltig": return new Reply(200, "{\"data\":{\"error\":{\"message\":\"" + Leak + "\",\"data\":{\"messageKey\":\"not_allowed\"}}}}");
                    case "messagekey_ungueltig": return new Reply(200, "{\"data\":{\"error\":{\"message\":\"" + Leak + "\",\"data\":{\"messageKey\":\"Fehler: " + Leak + "\"}}}}");
                    case "messagekey_zahl": return new Reply(200, "{\"data\":{\"error\":{\"data\":{\"messageKey\":123}}}}");
                    case "fehler_kein_objekt": return new Reply(200, "{\"data\":{\"error\":\"" + Leak + "\"}}");
                    case "legacy_ohne_data": return new Reply(200, "{\"x\":\"" + Leak + "\"}");
                }
                return new Reply(200, "{}");
            };
            Func<string, UntisClient> client = delegate (string m) { mode = m; return new UntisClient(fake.Url, "gym-musterstadt"); };
            Action<string> rest = delegate (string m) { client(m).Rest("GET", "api/rest/view/v1/exams", null, null, false); };
            Action<string> rpc = delegate (string m) { client(m).Rpc("getKlassen", null); };
            Action<string> legacy = delegate (string m) { client(m).Legacy("api/exams", "startDate", 20261207); };
            foreach (string m in new[] { "http_status", "http_status_mit_errorcode", "http_status_errorcode_ungueltig", "http_status_errorcode_zahl", "http_403", "http_404", "http_umleitung" })
                made[m] = Thrown(delegate { rest(m); });
            foreach (string m in new[] { "rpc_code_bekannt", "rpc_code_unbekannt", "kein_json", "unerwartete_antwort" })
                made[m] = Thrown(delegate { rpc(m); });
            foreach (string m in new[] { "messagekey_gueltig", "messagekey_ungueltig", "messagekey_zahl", "fehler_kein_objekt", "legacy_ohne_data" })
                made[m] = Thrown(delegate { legacy(m); });
            made["kein_token"] = Thrown(delegate { rest("kein_token"); });
            made["keine_sitzung"] = Thrown(delegate { client("keine_sitzung").Login("max", "geheim"); });
            made["klasse_nicht_gefunden"] = Thrown(delegate { client("klasse_nicht_gefunden").FindClassId("9z"); });
            made["kein_passwort"] = Thrown(delegate { client("").Login("max", ""); });
        }
        made["https_erforderlich"] = Thrown(delegate { new UntisClient("http://" + Server, "gym-musterstadt"); });
        made["fremde_ausnahme"] = UntisException.ReportOf(new InvalidOperationException(Leak + " in C:\\Users\\max\\geheim.txt"));
        var down = Acc("max", "geheim"); down.Server = "http://127.0.0.1:1";   // nichts hört dort: Verbindung abgelehnt
        made["verbindung"] = (string)Diagnose.AccountEntry(1, down, DateTime.Today, new Dictionary<string, int>())["error"];
        Get(Mock + "/_config?classregWeb=404&classreg=0");
        try
        {
            var entry = Diagnose.AccountEntry(1, Acc("max", "geheim"), DateTime.Today, new Dictionary<string, int>());
            var secs = (List<object>)entry["sectionErrors"];
            string c = ((Dictionary<string, object>)secs[0]).ContainsKey("classreg") ? (string)((Dictionary<string, object>)secs[0])["classreg"] : "(kein Fehler)";
            made["klassenbuch_nicht_freigegeben"] = c;
        }
        finally { Get(Mock + "/_config?classregWeb=200&classreg=1"); }

        // Art → was gilt. Verbindungsfehler: Windows kennt eine Art („Keine Verbindung (<Typname der inneren Ausnahme>)“),
        // Zertifikat und Zeitüberschreitung haben dort keinen eigenen Text. Schlüsselbund: gibt es unter Windows nicht
        // (siehe DPAPI unten); „kein_passwort“ heißt hier wie in der Oberfläche „Kein Passwort gespeichert“.
        var alias = new Dictionary<string, string> { { "zertifikat", "verbindung" }, { "zeitueberschreitung", "verbindung" } };
        var noCounterpart = new List<string> { "schluesselbund_nicht_erreichbar", "schluesselbund_lesen", "schluesselbund_speichern", "schluesselbund_zugriff", "schluesselbund_werkzeug_fehlt" };
        var ownWording = new Dictionary<string, string> { { "kein_passwort", "0: Kein Passwort gespeichert – beim Zugang neu eingeben." } };
        var seen = new List<string>();
        foreach (object o in texts)
        {
            var t = Json.Obj(o);
            string art = Json.Str(t, "art"), vorlage = Json.Str(t, "vorlage");
            seen.Add(art);
            if (noCounterpart.Contains(art)) { Check("Fehlertext " + art + ": unter Windows nicht vorhanden", true, ""); continue; }
            string key = alias.ContainsKey(art) ? alias[art] : art;
            string text;
            if (!made.TryGetValue(key, out text)) { Check("Fehlertext " + art + ": hat einen Test", false, "Art fehlt in den Windows-Tests"); continue; }
            if (ownWording.ContainsKey(art)) { Check("Fehlertext " + art + ": eigener Wortlaut der Oberfläche", text == ownWording[art], text); continue; }
            Check("Fehlertext " + art + ": " + text, TemplateRe(vorlage).IsMatch(text), "Vorlage " + vorlage);
            string shown = art == "messagekey_gueltig" ? text.Replace("not_allowed", "") : text;   // der gültige Aufzählungswert darf stehen
            Check("Fehlertext " + art + ": nichts vom Server oder aus der Ausnahme", !shown.Contains(Leak) && !shown.Contains("9z") && !shown.Contains("127.0.0.1")
                  && !shown.Contains("gym-musterstadt") && !shown.Contains("geheim") && !shown.Contains("not_allowed"), text);
        }
        Check("Zahl als errorCode/messageKey wird nicht übernommen", made["http_status_errorcode_zahl"] == "500: HTTP-Fehler 500" && made["messagekey_zahl"] == "-1: WebUntis meldet einen Fehler",
              made["http_status_errorcode_zahl"] + " | " + made["messagekey_zahl"]);
        Check("Legacy ohne Feld data: feste Antwort", made["legacy_ohne_data"] == "0: Unerwartete Antwort.", made["legacy_ohne_data"]);

        // RPC mit HTTP 500 und Antwort ohne JSON: wie unter Linux „kein JSON“; Fehlerantwort im Mitschnitt auf 500 Codepunkte gekürzt
        using (var fake = new FakeServer())
        {
            string emoji = "\U0001F600";
            string longBody = new string('x', 499) + emoji + "Rest";   // das Ersatzpaar beginnt bei Zeichen 500 (Codepunkt 500)
            fake.Handler = delegate (string path, string body)
            {
                if (path.Contains("api/token/new")) return new Reply(200, "tok");
                return path.Contains("jsonrpc") ? new Reply(500, "<html>" + Leak + "</html>") : new Reply(500, longBody);
            };
            var cl = new UntisClient(fake.Url, "gym-musterstadt");
            cl.Trace = new List<TraceEntry>();
            Check("RPC mit HTTP 500 ohne JSON: HTTP-Fehler (Seite des Servers)", Thrown(delegate { cl.Rpc("getKlassen", null); }) == "500: HTTP-Fehler 500", "");
            Thrown(delegate { cl.Rest("GET", "api/rest/view/v1/exams", null, null, false); });
            string head = cl.Trace.Count > 0 ? cl.Trace[cl.Trace.Count - 1].Body as string : null;
            Check("Fehlerantwort im Mitschnitt: 500 Codepunkte, Ersatzpaar ganz", head != null && Diagnose.CodePoints(head) == 500 && head.EndsWith(emoji), head == null ? "null" : head.Length + " Einheiten");
        }

        // Wortlaut der Anzeige bleibt ausführlich (nur die Diagnose ist fest)
        var ex = new UntisException(0, "Klasse \"9z\" nicht gefunden.", "Klasse nicht gefunden.");
        Check("Anzeige und Diagnose getrennt", ex.Message.Contains("9z") && ex.Report() == "0: Klasse nicht gefunden.", ex.Report());
        Check("ohne eigenen Text gilt die Meldung", new UntisException(0, "Fest.").Report() == "0: Fest.", "");

        // Windows-Verschlüsselung (DPAPI): fester Text ohne Meldung von Windows
        var unreadable = Acc("max", ""); unreadable.PasswordUnreadable = true;
        var de = Diagnose.AccountEntry(1, unreadable, DateTime.Today, new Dictionary<string, int>());
        Check("Passwort nicht lesbar (DPAPI): fester Text, keine Anfrage", (string)de["error"] == "0: Windows-Verschlüsselung (DPAPI): Lesen fehlgeschlagen" && ((List<object>)de["calls"]).Count == 0, (string)de["error"]);
        string dir = Path.Combine(Path.GetTempPath(), "spw-test-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(dir);
        Config.DirOverride = dir;
        try
        {
            File.WriteAllText(Path.Combine(dir, "config.txt"), "version=2\r\naccount.a1.server=" + FiktivText("server_2") + "\r\naccount.a1.school=s\r\naccount.a1.user=u\r\naccount.a1.password=dpapi:AAAA\r\n"
                              + "account.a2.server=" + FiktivText("server_2") + "\r\naccount.a2.school=s\r\naccount.a2.user=u\r\naccount.a2.password=\r\n", new UTF8Encoding(false));
            var cfg = Config.Load();
            Check("Passwort nicht entschlüsselbar: vermerkt, leer", cfg.Accounts.Count == 2 && cfg.Accounts[0].PasswordUnreadable && cfg.Accounts[0].Password == ""
                  && !cfg.Accounts[1].PasswordUnreadable && cfg.Accounts[0].Clone().PasswordUnreadable, cfg.Accounts.Count.ToString());
        }
        finally { Config.DirOverride = null; try { Directory.Delete(dir, true); } catch { } }
    }

    /// Werte aus gemeinsam/fiktiv.json (keine eigenen erfundenen): fiktive Geburtstage und die unbekannte Klasse.
    static void DiagnoseMockValues()
    {
        var births = new List<string>();
        foreach (string group in new string[] { "schueler", "eltern" })
        {
            var people = Json.Obj(Json.Get(Fiktiv(), group));
            if (people != null) foreach (var kv in people) births.Add(Json.Str(Json.Obj(kv.Value), "geburtstag"));
        }
        string unknown = Json.Str(Fiktiv(), "klasse_unbekannt");
        Check("Geburtstage und unbekannte Klasse aus fiktiv.json gelesen", births.Count >= 3 && unknown.Length > 0, births.Count + " / " + unknown);
        if (births.Count < 3 || unknown.Length == 0) return;
        string birth = births[0];
        string number = birth.Replace("-", ""), dotted = birth.Substring(8, 2) + "." + birth.Substring(5, 2) + "." + birth.Substring(0, 4);

        // Geburtstag in einer Serverantwort: weder Text noch Zahl noch Punktform bleibt stehen
        using (var fake = new FakeServer())
        {
            fake.Handler = delegate (string path, string body)
            {
                return new Reply(200, "{\"jsonrpc\":\"2.0\",\"id\":\"x\",\"result\":{\"birthDate\":\"" + birth + "\",\"Birth\":" + number + ",\"geburtstag\":\"" + dotted
                                      + "\",\"dateOfBirth\":null,\"person\":{\"id\":1234,\"birthdate\":\"" + birth + "T00:00:00\"}}}");
            };
            var c = new UntisClient(fake.Url, "gym-musterstadt");
            c.Trace = new List<TraceEntry>();
            c.Rpc("getPerson", null);
            string json = Json2(Diagnose.Anonymize(c.Trace[0].Body));
            Check("Geburtstag als Text und als Zahl: <Datum>", json.Contains("\"birthDate\": \"<Datum>\"") && json.Contains("\"Birth\": \"<Datum>\"") && json.Contains("\"birthdate\": \"<Datum>\"")
                  && json.Contains("\"dateOfBirth\": null"), json.Replace("\n", "|"));
            Check("Geburtstag steht nirgends", !json.Contains(birth) && !json.Contains(number) && !json.Contains(FiktivBirth(1234, ".").Substring(6)), json.Replace("\n", "|"));
        }

        // eine unbekannte Klasse: im Widget ausführlich, in der Diagnose nur „Klasse nicht gefunden.“
        UntisClient s = new UntisClient(Mock, "gym-musterstadt");
        s.Login("max", "geheim");
        UntisException e = null;
        try { s.FindClassId(unknown); } catch (UntisException x) { e = x; }
        s.Logout();
        Check("Klasse nicht gefunden: Anzeige nennt die Klasse, Diagnose nicht", e != null && e.Message.Contains(unknown) && e.Report() == "0: Klasse nicht gefunden.", e == null ? "kein Fehler" : e.Message + " | " + e.Report());
        var acc = Acc("max", "geheim"); acc.ClassName = unknown;
        string report = Diagnose.Report(new List<Account> { acc }, new DateTime(2026, 12, 7, 21, 45, 0), DateTime.Today);
        Check("unbekannte Klasse steht nicht im Bericht", !report.Contains(unknown), "");
    }

    static bool IsIdKeyT(string key)
    {
        return key == "id" || key.EndsWith("Id") || key.EndsWith("id") || key.EndsWith("ID") || key.EndsWith("Ids") || key.EndsWith("ids") || key.EndsWith("IDs");
    }

    static void WalkIds(object v, string key, List<long> numbers, List<string> keys)
    {
        var d = v as IDictionary<string, object>;
        if (d != null) { foreach (var kv in d) { keys.Add(kv.Key); WalkIds(kv.Value, kv.Key, numbers, keys); } return; }
        var l = v as System.Collections.IList;
        if (l != null) { foreach (object x in l) WalkIds(x, key, numbers, keys); return; }
        if (IsNum(v) && IsIdKeyT(key) && Convert.ToDecimal(v) > 0) numbers.Add(Convert.ToInt64(v));
    }

    static void DiagnoseIds()
    {
        var accounts = new List<Account> { Acc("max", "geheim"), Acc("eltern", "geheim") };
        accounts[1].Id = "t2";
        string json = Diagnose.Report(accounts, new DateTime(2026, 12, 7, 21, 45, 0), DateTime.Today);
        var accs = Json.Arr(Json.Get(Json.Obj(Json.Parse(json)), "accounts"));
        var numbers = new List<long>(); var keys = new List<string>();
        foreach (object a in accs) foreach (object c in Json.Arr(Json.Get(Json.Obj(a), "calls"))) WalkIds(Json.Get(Json.Obj(c), "body"), "", numbers, keys);
        Check("Kennungen unter id-Schlüsseln gefunden", numbers.Count > 10, numbers.Count.ToString());
        long max = 0; var distinct = new List<long>();
        foreach (long n in numbers) { if (n > max) max = n; if (!distinct.Contains(n)) distinct.Add(n); }
        bool gapless = distinct.Count == max;
        Check("Ersatznummern lückenlos ab 1", gapless, distinct.Count + " verschieden, größte " + max);
        bool raw = false;
        foreach (long n in numbers) if (n == 1234 || n == 1235 || n == 900 || n == 4711) raw = true;
        Check("keine echte Kennung als Nummer", !raw, "");
        bool rawKey = false;
        foreach (string k in keys) if (k == "1234" || k == "1235" || k == "900" || k == "71" || k == "52" || k == "4711") rawKey = true;
        Check("keine echte Kennung als Schlüssel", !rawKey, "");
        // das erste Kind des Elternkontos ist im Schülerkonto die eigene personId: dieselbe Nummer
        long child = 0, own = 0;
        foreach (object c in Json.Arr(Json.Get(Json.Obj(accs[0]), "calls")))
        {
            var cd = Json.Obj(c);
            if (Json.Str(cd, "what") == "rpc:authenticate") own = Json.Int(Json.Obj(Json.Get(cd, "body")), "personId");
        }
        foreach (object c in Json.Arr(Json.Get(Json.Obj(accs[1]), "calls")))
        {
            var cd = Json.Obj(c);
            if (Json.Str(cd, "what") != "api/rest/view/v1/timetable/menu") continue;
            var deps = Json.Arr(Json.Get(Json.Obj(Json.Get(cd, "body")), "dependents"));
            if (deps != null && deps.Count > 0) child = Json.Int(Json.Obj(Json.Get(Json.Obj(deps[0]), "resource")), "id");
        }
        Check("gleiche Kennung = gleiche Nummer über beide Zugänge", own > 0 && own == child, own + " / " + child);
    }
    // ------------------------------------------------------------ Anordnung (Layout.cs, wie arrange() unter Linux)
    static string Pts(List<Box> p)
    {
        if (p == null) return "null";
        var parts = new List<string>();
        foreach (var x in p) parts.Add(x.X + "," + x.Y);
        return string.Join(" ", parts.ToArray());
    }
}
