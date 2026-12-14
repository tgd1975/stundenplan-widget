// Konfiguration, Zwischenspeicher, Sicherheit, Speichern (SI-1 bis SI-12, RF-3)
using System;
using System.Collections.Generic;
using System.IO;
using System.Net;
using System.Text;
using System.Threading;
using StundenplanWidget;

partial class T
{
    // ------------------------------------------------------------ Konfiguration
    static void ConfigAndCache()
    {
        string dir = Path.Combine(Path.GetTempPath(), "spw-test-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(dir);
        Config.DirOverride = dir;
        try
        {
            File.WriteAllText(Path.Combine(dir, "config.txt"),
                "server=127.0.0.1:8765\r\nschool=gym-musterstadt\r\nuser=max\r\npassword=b64:" + Convert.ToBase64String(Encoding.UTF8.GetBytes("geheim"))
                + "\r\nclass=\r\nshortNames=1\r\nshowTeacher=0\r\nrefreshMinutes=20\r\ntheme=light\r\nmode=top\r\nwidth=340\r\nopacity=80\r\nx=100\r\ny=200\r\n",
                new UTF8Encoding(false));
            File.WriteAllText(Path.Combine(dir, "cache.json"), "{}");
            var c = Config.Load();
            Check("v1: übernommen", c.Accounts.Count == 1 && c.Widgets.Count == 1, c.Accounts.Count + "/" + c.Widgets.Count);
            var a = c.Accounts[0]; var w = c.Widgets[0];
            Check("v1: Zugang", a.Server == "127.0.0.1:8765" && a.School == "gym-musterstadt" && a.User == "max" && a.Password == "geheim" && a.Id.Length == 6, a.Label);
            Check("v1: Widget an alter Position", w.Kind == "timetable" && w.X == 100 && w.Y == 200 && w.Width == 340 && w.TopMost && w.ChildKey == "", w.X + "," + w.Y + " " + w.Width);
            Check("v1: Anzeige", c.ShortNames && !c.ShowTeacher && c.RefreshMinutes == 20 && c.Theme == "light" && c.OpacityPercent == 80, "");
            Check("v1: Sicherung und alter Cache", File.Exists(Path.Combine(dir, "config-v1.txt")) && !File.Exists(Path.Combine(dir, "cache.json")), "");
            Check("v1: Sicherung ohne Passwort", !File.ReadAllText(Path.Combine(dir, "config-v1.txt")).Contains("password"), "");
            string saved = File.ReadAllText(Path.Combine(dir, "config.txt"));
            Check("Passwort nur mit DPAPI gespeichert", saved.Contains(".password=dpapi:") && !saved.Contains("b64:") && !saved.Contains("geheim"), "");
            Check("v1: als Version 2 gespeichert", File.ReadAllText(Path.Combine(dir, "config.txt")).Contains("version=2"), "");

            var c2 = Config.Load();
            Check("v2: neu geladen gleich", c2.Accounts.Count == 1 && c2.Accounts[0].Id == a.Id && c2.Accounts[0].Password == "geheim"
                  && c2.Widgets.Count == 1 && c2.Widgets[0].X == 100 && c2.Widgets[0].TopMost, "");
            // zweiter Zugang, weitere Widgets, Namen, Geburtstag, Design
            var b = new Account(); b.Id = c2.NewAccountId(); b.Server = "127.0.0.1:8765"; b.School = "gym-musterstadt"; b.User = "eltern"; b.Password = "ge=heim;ä";
            c2.Accounts.Add(b);
            var w2 = new WidgetDef(); w2.Id = c2.NewWidgetId(); w2.Kind = "all"; w2.ChildKey = b.Id + ":1235"; w2.X = -1200; w2.Y = 5; w2.Width = 900;
            w2.Sections = new List<string> { "messages", "exams" };
            c2.Widgets.Add(w2);
            c2.Aliases[b.Id + ":1235"] = "Mia";
            c2.Birthdays[b.Id + ":1235"] = "06.12.";
            c2.Design = "saisonal"; c2.Festival = "chanukka"; c2.IslamicOffset = -1;
            c2.Save();
            var c3 = Config.Load();
            Check("v2: zwei Zugänge in Reihenfolge", c3.Accounts.Count == 2 && c3.Accounts[1].User == "eltern" && c3.Accounts[1].Password == "ge=heim;ä", c3.Accounts.Count.ToString());
            var w3 = c3.Widgets.Count == 2 ? c3.Widgets[1] : new WidgetDef();
            Check("v2: Widget Sammel mit Kind", w3.Kind == "all" && w3.ChildKey == b.Id + ":1235" && w3.X == -1200 && w3.Width == Config.MaxWidth,
                  w3.Kind + " " + w3.ChildKey + " " + w3.Width);
            Check("v2: gewählte Bereiche", string.Join(",", w3.Sections.ToArray()) == "exams,messages" && c3.Widgets[0].Sections.Count == 0, string.Join(",", w3.Sections.ToArray()));
            Check("v2: Kompakt und Überfällige: Standard aus, gespeichert", !w3.Compact && !w3.Overdue && !c3.Widgets[0].Compact, "");
            w3.Compact = true; w3.Overdue = true;
            c3.Save();
            var c3b = Config.Load();
            Check("v2: Kompakt und Überfällige bleiben gespeichert, nur beim betroffenen Widget", c3b.Widgets[1].Compact && c3b.Widgets[1].Overdue && !c3b.Widgets[0].Compact && !c3b.Widgets[0].Overdue
                  && c3.Clone().Widgets[1].Compact, "");
            w3.Compact = false; w3.Overdue = false;
            Check("v2: Ausblenden: Vorgabe 7 und 14 Tage", w3.HideExcused == 7 && w3.HideRead == 14, w3.HideExcused + " " + w3.HideRead);
            w3.HideExcused = 0; w3.HideRead = 3;
            c3.Save();
            var c3h = Config.Load();
            Check("v2: Ausblenden bleibt gespeichert, nur beim betroffenen Widget", c3h.Widgets[1].HideExcused == 0 && c3h.Widgets[1].HideRead == 3
                  && c3h.Widgets[0].HideExcused == 7 && c3h.Widgets[0].HideRead == 14 && c3h.Clone().Widgets[1].HideRead == 3, "");
            w3.HideExcused = 7; w3.HideRead = 14;
            c3.Save();
            Check("v2: Kopie mit eigener Bereichsliste", c3.Clone().Widgets[1].Sections != w3.Sections, "");
            Check("v2: Anzeigename und Geburtstag", c3.Aliases[b.Id + ":1235"] == "Mia" && c3.Birthdays[b.Id + ":1235"] == "06.12.", "");
            Check("v2: Design", c3.Design == "saisonal" && c3.Festival == "chanukka" && c3.IslamicOffset == -1, c3.Festival);
            // bis 2.0.0-beta: Liste mehrerer Feste → das erste, Zuckerfest zählt als Ramadan und Zuckerfest
            string cfgFile = Path.Combine(dir, "config.txt");
            File.WriteAllText(cfgFile, File.ReadAllText(cfgFile).Replace("festival=chanukka", "festivals=zuckerfest,weihnachten"), new UTF8Encoding(false));
            var c4 = Config.Load();
            Check("v2: alte Festliste übernommen", c4.Festival == "ramadan", c4.Festival);
            // Einstellungen älterer Versionen ohne sections-Zeile (auch mit den alten Zeilen section, tabs, presentation): Sammelwidget zeigt alle Bereiche
            File.WriteAllText(cfgFile, "version=2\r\nwidget.w1.kind=all\r\nwidget.w1.section=absences\r\nwidget.w1.presentation=list\r\nwidget.w2.kind=messages\r\nwidget.w3.kind=all\r\nwidget.w3.sections=quatsch\r\nwidget.w3.tabs=exams\r\n",
                              new UTF8Encoding(false));
            var c5 = Config.Load();
            Check("ohne sections: alle Bereiche, alte Zeilen ignoriert", c5.Widgets.Count == 3 && c5.Widgets[0].Sections.Count == 0 && Views.ShownSections(c5.Widgets[0].Sections).Count == 6
                  && c5.Widgets[1].Kind == "messages" && c5.Widgets[2].Sections.Count == 0, c5.Widgets.Count.ToString());
            // Kompakt ohne gespeicherten Wert: beim Sammelwidget an (die Vorgabe wie bei App.NewWidgetDef), sonst aus; ein gespeichertes Aus bleibt aus
            Check("Kompakt: Vorgabe der Art", WidgetDef.CompactDefault("all") && !WidgetDef.CompactDefault("timetable") && !WidgetDef.CompactDefault("overview"), "");
            Check("Kompakt ohne gespeicherten Wert: Sammel an, sonst aus", c5.Widgets[0].Compact && !c5.Widgets[1].Compact && c5.Widgets[2].Compact,
                  c5.Widgets[0].Compact + " " + c5.Widgets[1].Compact + " " + c5.Widgets[2].Compact);
            File.WriteAllText(cfgFile, "version=2\r\nwidget.w1.kind=all\r\nwidget.w1.compact=0\r\nwidget.w2.kind=all\r\nwidget.w2.compact=1\r\nwidget.w3.compact=1\r\nwidget.w3.kind=timetable\r\n",
                              new UTF8Encoding(false));
            var c6 = Config.Load();
            Check("Kompakt gespeichert: Aus bleibt aus, Ein bleibt ein", !c6.Widgets[0].Compact && c6.Widgets[1].Compact && c6.Widgets[2].Compact,
                  c6.Widgets[0].Compact + " " + c6.Widgets[1].Compact + " " + c6.Widgets[2].Compact);

            // Zwischenspeicher je Zugang
            var data = UntisClient.FetchAccount(Mock, "gym-musterstadt", "eltern", "geheim", "", DateTime.Today);
            Cache.Save(b, data);
            var back = Cache.Load(b);
            Check("Cache: Kinder und Bereiche", back.Children.Count == 2 && back.Children[1].Child.ClassName == "5a" && back.Children[0].Homework.Count == data.Children[0].Homework.Count
                  && back.Children[0].Classreg.Count == data.Children[0].Classreg.Count && back.Messages.Count == data.Messages.Count
                  && Math.Abs((back.FetchedAt - data.FetchedAt).TotalSeconds) < 1, back.Children.Count.ToString());
            bool excused = false, open = false;
            foreach (var x in back.Children[0].Classreg) { if (x.Excused == true) excused = true; if (x.Excused == false) open = true; }
            bool nullEntry = false;
            foreach (var x in back.Children[0].Classreg) if (x.Kind == "entry" && x.Excused == null) nullEntry = true;
            Check("Cache: Entschuldigt ja/nein/unbekannt", excused && open && nullEntry, "");
            var l0 = back.Children[1].Lessons[0];
            Check("Cache: Stunde vollständig", l0.ClassName == "5a" && l0.PeriodFrom.Length > 0 && l0.Subject.Length > 0, l0.Subject + " " + l0.PeriodFrom);
            var other = b.Clone(); other.User = "jemand";
            Check("Cache: anderer Zugang passt nicht", !Cache.Load(other).HasData, "");
            data.Error = "Benutzername oder Passwort falsch."; data.ErrorCode = -8504;
            Cache.Save(b, data);
            Check("Cache: Fehlercode bleibt (keine Wiederholung nach Neustart)", Cache.Load(b).ErrorCode == -8504, "");
        }
        finally
        {
            Config.DirOverride = null;
            try { Directory.Delete(dir, true); } catch { }
        }
    }

    // ------------------------------------------------------------ Sicherheit (docs/entwicklung/sicherheit.md)
    static void Rejected(string name, Action body, string expected)
    {
        try { body(); Check(name, false, "nicht abgelehnt"); }
        catch (UntisException e) { Check(name, e.Code == 0 && e.Message.Contains(expected), e.Message); }
    }

    /// SI-5: genau TLS 1.2 und 1.3, ausdrücklich am echten Handler gesetzt (nicht der Systemstandard), nichts Älteres,
    /// keine eigene Zertifikatsprüfung; SI-4: keine Weiterleitung, kein Cookie-Speicher, keine wiederverwendete Verbindung.
    static bool TlsOk()
    {
        var o = UntisClient.NewHandler();
        var p = o.SslOptions.EnabledSslProtocols;
#pragma warning disable SYSLIB0039
        var alt = System.Security.Authentication.SslProtocols.Ssl2 | System.Security.Authentication.SslProtocols.Ssl3
                | System.Security.Authentication.SslProtocols.Tls | System.Security.Authentication.SslProtocols.Tls11;
#pragma warning restore SYSLIB0039
        return (p & alt) == 0 && p == (System.Security.Authentication.SslProtocols.Tls12 | System.Security.Authentication.SslProtocols.Tls13)
            && p == UntisClient.TlsProtocols
            && o.SslOptions.RemoteCertificateValidationCallback == null
            && !o.AllowAutoRedirect && !o.UseCookies;
    }

    static void Security()
    {
        foreach (bool local in new bool[] { false, true })   // auch mit Mock-Schalter nur der eigene Rechner
        {
            UntisClient.AllowLocalHttp = local;
            foreach (string server in new string[] { "http://" + Server, "HTTP://" + Server, "ftp://" + Server,
                                                     "http://127.0.0.1@" + Server, "http://10.0.2.2:8765" })
                Rejected("http abgelehnt (SI-5) " + server, delegate { new UntisClient(server, "gym-musterstadt"); }, "https://");
        }
        UntisClient.AllowLocalHttp = false;
        Rejected("Mock-Adresse ohne Testschalter", delegate { new UntisClient(Mock, "gym-musterstadt"); }, "https://");
        Check("https bleibt", new UntisClient(Server, "gym-musterstadt").BaseUrl == "https://" + Server, "");
        Check("mindestens TLS 1.2, Handler: keine Zertifikatsausnahme, keine Weiterleitung, keine Cookies", TlsOk(), UntisClient.TlsProtocols.ToString());
        UntisClient.AllowLocalHttp = true;
        Rejected("keine Anmeldung ohne Passwort (SI-2)", delegate { new UntisClient(Mock, "gym-musterstadt").Login("max", ""); }, "Kein Passwort");

        string dir = Path.Combine(Path.GetTempPath(), "spw-test-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(dir);
        Config.DirOverride = dir;
        try
        {
            string cfg = Path.Combine(dir, "config.txt"), backup = Path.Combine(dir, "config-v1.txt");
            string b64 = "b64:" + Convert.ToBase64String(Encoding.UTF8.GetBytes("geheim"));
            string v2 = "version=2\r\naccount.a1.server=" + Server + "\r\naccount.a1.school=gym-musterstadt\r\naccount.a1.user=max\r\naccount.a1.password=" + b64 + "\r\n";
            File.WriteAllText(cfg, v2);
            File.WriteAllText(backup, "server=x\r\npassword=" + b64 + "\r\nclass=\r\n");
            var c = Config.Load();
            Check("Altdaten: Base64 wird DPAPI (SI-11)", c.Accounts[0].Password == "geheim" && File.ReadAllText(cfg).Contains(".password=dpapi:")
                  && !File.ReadAllText(cfg).Contains("b64:"), "");
            Check("Altdaten: Sicherung ohne Passwort", File.ReadAllText(backup).Contains("server=x") && !File.ReadAllText(backup).Contains("password"), "");

            Secrets.Unavailable = true;
            Check("ohne DPAPI: Meldung", Secrets.Problem("geheim").Contains("nichts gespeichert"), Secrets.Problem("geheim"));
            string before = File.ReadAllText(cfg);
            c.Accounts[0].Password = "neu";
            try { c.Save(); Check("ohne DPAPI: nichts gespeichert (SI-2)", false, "gespeichert"); }
            catch (System.Security.Cryptography.CryptographicException) { Check("ohne DPAPI: nichts gespeichert (SI-2)", File.ReadAllText(cfg) == before, ""); }
            File.WriteAllText(cfg, v2);
            var d = Config.Load();
            Check("ohne DPAPI: Altdaten verworfen", d.Accounts[0].Password == "" && !File.ReadAllText(cfg).Contains("b64:"), "");
        }
        finally
        {
            Secrets.Unavailable = false;
            Config.DirOverride = null;
            try { Directory.Delete(dir, true); } catch { }
        }
    }

    static void SavingSafely()
    {
        string dir = Path.Combine(Path.GetTempPath(), "spw-test-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(dir);
        Config.DirOverride = dir;
        try
        {
            string cfg = Path.Combine(dir, "config.txt"), tmp = cfg + ".tmp";
            var c = new Config();
            var a = new Account(); a.Id = "a1"; a.Server = Server; a.School = "gym-musterstadt"; a.User = "max"; a.Password = "geheim";
            c.Accounts.Add(a);
            c.Save();
            Check("Speichern: Datei da, keine Zwischendatei", File.Exists(cfg) && !File.Exists(tmp), "");
            c.Accounts[0].User = "moritz";
            c.Save();
            Check("Speichern über eine vorhandene Datei (File.Replace)", File.Exists(cfg) && !File.Exists(tmp) && Config.Load().Accounts[0].User == "moritz", "");
            Check("Speichern: Passwort nur mit DPAPI", File.ReadAllText(cfg).Contains(".password=dpapi:") && !File.ReadAllText(cfg).Contains("geheim"), "");

            // Absturz älterer Versionen: nur die Zwischendatei ist übrig
            string whole = File.ReadAllText(cfg);
            File.Delete(cfg);
            File.WriteAllText(tmp, whole, new UTF8Encoding(false));
            var adopted = Config.Load();
            Check("liegengebliebene .tmp wird übernommen", adopted.Accounts.Count == 1 && adopted.Accounts[0].User == "moritz" && File.Exists(cfg) && !File.Exists(tmp), adopted.Accounts.Count.ToString());

            // halb geschriebene Zwischendatei (kein Zeilenende am Schluss): nicht übernehmen
            File.Delete(cfg);
            File.WriteAllText(tmp, whole.Substring(0, whole.Length - 4), new UTF8Encoding(false));
            var half = Config.Load();
            Check("halb geschriebene .tmp wird nicht übernommen", half.Accounts.Count == 0 && !File.Exists(cfg), half.Accounts.Count.ToString());
            Check("halb geschriebene .tmp ohne config.txt: gelöscht", !File.Exists(tmp), "");

            // SI-11: alte Passwörter (b64:) in einer Zwischendatei bleiben nicht liegen – weder neben noch ohne config.txt
            c.Save();
            foreach (bool withConfig in new bool[] { true, false })
            {
                if (!withConfig) File.Delete(cfg);
                string alt = "version=2\r\naccount.zz.user=fremd\r\naccount.zz.password=b64:" + Convert.ToBase64String(Encoding.UTF8.GetBytes("altesGeheimnis"));
                File.WriteAllText(tmp, alt, new UTF8Encoding(false));   // ohne Zeilenende am Schluss: unfertig
                byte[] left;
                using (var held = new FileStream(tmp, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete))   // sieht, was in die Datei geschrieben wird
                {
                    Config.Load();
                    held.Position = 0;
                    left = new byte[held.Length];
                    int got = held.Read(left, 0, left.Length);
                    Array.Resize(ref left, got);
                }
                string rest = Encoding.UTF8.GetString(left);
                Check("Zwischendatei mit b64-Passwort " + (withConfig ? "neben config.txt" : "ohne config.txt") + ": weg, vorher überschrieben (SI-11)",
                      !File.Exists(tmp) && !rest.Contains("altesGeheimnis") && !rest.Contains("b64:") && (!File.Exists(cfg) || !File.ReadAllText(cfg).Contains("b64:")), rest.Length.ToString());
                if (!withConfig) c.Save();
            }

            // eine vorhandene Datei gilt; die Zwischendatei daneben ist ein unfertiger Versuch
            c.Save();
            File.WriteAllText(tmp, "version=2\r\naccount.zz.user=fremd\r\n", new UTF8Encoding(false));
            var keep = Config.Load();
            Check("Zwischendatei neben config.txt wird verworfen", keep.Accounts.Count == 1 && keep.Accounts[0].Id == "a1" && !File.Exists(tmp), "");

            // Zwischenspeicher je Zugang: ebenso
            var data = new AccountData();
            Cache.Save(a, data);
            Cache.Save(a, data);
            Check("Zwischenspeicher: kein .tmp zurück", Directory.GetFiles(dir, "cache-*.tmp").Length == 0 && Directory.GetFiles(dir, "cache-*.json").Length == 1, "");

            // Laden abfangen (RFB-11): gesperrte Datei -> Meldung statt Absturz, nie eine leere Konfiguration
            using (var held = new FileStream(cfg, FileMode.Open, FileAccess.Read, FileShare.None))
            {
                string error;
                var started = DateTime.Now;
                var failed = Config.TryLoad(out error);
                Check("gesperrte Einstellungen: Meldung, keine leere Konfiguration", failed == null && error == Config.LoadFailed && error.Length > 0, error);
            }
            string ok;
            Check("entsperrt: lädt wieder", Config.TryLoad(out ok) != null && ok == "", ok);
        }
        finally
        {
            Config.DirOverride = null;
            try { Directory.Delete(dir, true); } catch { }
        }

        // Speichern ohne Passwort ablehnen (RFB-16, SI-2)
        var none = Acc("max", ""); none.Server = Server;
        Check("Zugang ohne Passwort wird abgelehnt", Config.Refusal(none) == Config.NoPassword, Config.Refusal(none));
        var good = Acc("max", "geheim"); good.Server = Server;
        Check("Zugang mit Passwort wird nicht abgelehnt", Config.Refusal(good) == "", Config.Refusal(good));
        var plain = Acc("max", "geheim"); plain.Server = "http://" + Server;
        Check("http:// wird weiter abgelehnt", Config.Refusal(plain) == Texte.FehlerNurHttps, Config.Refusal(plain));
    }

    static void TestBuildOnly()
    {
        // Dieses Programm ist der Test-Build (MOCK): nur hier gibt es die Ausnahme für den Mock-Server (RFB-15).
        Check("Test-Build hat den Schalter für den Mock", typeof(UntisClient).GetField("AllowLocalHttp") != null, "");
        UntisClient.AllowLocalHttp = false;
        Check("ohne Schalter nur https://", !UntisClient.UrlAllowed("http://127.0.0.1:8765") && !UntisClient.UrlAllowed("http://localhost:8765")
              && UntisClient.UrlAllowed("https://" + Server), "");
        UntisClient.AllowLocalHttp = true;
        Check("mit Schalter nur der eigene Rechner", UntisClient.UrlAllowed("http://127.0.0.1:8765") && UntisClient.UrlAllowed("http://localhost:1")
              && !UntisClient.UrlAllowed("http://" + Server) && !UntisClient.UrlAllowed("http://127.0.0.1@" + Server), "");
        Check("TLS: Untergrenze 1.2 (ohne SSL 3, 1.0, 1.1)", TlsOk(), UntisClient.TlsProtocols.ToString());
    }
}
