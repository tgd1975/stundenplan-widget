using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using Microsoft.Win32;

namespace StundenplanWidget
{
    /// Ein WebUntis-Zugang (Schüler- oder Eltern-Konto).
    public class Account
    {
        public string Id = "", Server = "", School = "", User = "", Password = "", ClassName = "";
        /// Ein gespeichertes Passwort ließ sich nicht entschlüsseln (DPAPI): neu eingeben. Nur für die Diagnose.
        public bool PasswordUnreadable;

        public bool IsComplete { get { return Server.Length > 0 && School.Length > 0 && User.Length > 0; } }
        public string Label { get { return User + " @ " + School; } }
        /// Ändert sich einer dieser Werte, passt der Zwischenspeicher nicht mehr.
        public string CacheKey { get { return Server + "|" + School + "|" + User + "|" + ClassName; } }
        public Account Clone() { return (Account)MemberwiseClone(); }
    }

    /// Ein Widget-Fenster.
    public class WidgetDef
    {
        public string Id = "";
        public string Kind = "timetable";      // timetable | next (Nächste Stunde) | homework | exams | classreg | absences | messages | all (Sammel) | overview
        public string ChildKey = "";           // "<Zugang>:<Schüler-ID>", "" = alle
        public List<string> Sections = new List<string>();   // Sammel: gewählte Bereiche, leer = alle
        public bool Compact;                   // Stundenplan und Sammel: „Kompakt – eine Zeile je Stunde“
        public bool Overdue;                   // Hausübungen und Sammel: auch überfällige zeigen
        public int HideExcused = Views.HideExcusedDays;   // Abwesenheiten und Sammel: entschuldigte nach … Tagen ausblenden, 0 = nie
        public int HideRead = Views.HideReadDays;         // Mitteilungen und Sammel: gelesene nach … Tagen ausblenden, 0 = nie
        public int X = int.MinValue, Y = int.MinValue, Width = 300;
        public int Height;                     // 0 = so hoch wie der Inhalt, sonst fest (kürzt ganze Einträge)
        /// Größe in Prozent (70 bis 130 in Schritten von 5, Vorgabe 100): Schrift, Zeilen, Abstände, Rundung und Breite wachsen gemeinsam (Groesse.cs).
        public int Scale = Groesse.Standard;
        public bool TopMost;
        /// Nur für die Karte im Widget-Board, nie gespeichert: ihre Größe (Karten.Klein, Mittel, Gross); "" = Fenster am Schreibtisch.
        public string Karte = "";
        /// Vorgabe von „Kompakt“ für ein neues Widget und für eines ohne gespeicherten Wert: beim Sammelwidget an.
        public static bool CompactDefault(string kind) { return kind == "all"; }
        public WidgetDef Clone()
        {
            var w = (WidgetDef)MemberwiseClone();
            w.Sections = new List<string>(Sections);
            return w;
        }
    }

    /// Einstellungen in %APPDATA%\StundenplanWidget\config.txt (Passwörter per DPAPI verschlüsselt).
    /// Format: Zeilen "schlüssel=wert"; Zugänge als account.<id>.<feld>, Widgets als widget.<id>.<feld>
    /// (sections: Bereiche des Sammelwidgets, kommagetrennt, leer = alle;
    /// compact und overdue: 1 = ein, 0 = aus; fehlt die Zeile, gilt bei overdue aus und bei compact die Vorgabe der Art:
    /// beim Sammelwidget ein, sonst aus;
    /// hideExcused und hideRead: Tage, nach denen entschuldigte Abwesenheiten bzw. gelesene Mitteilungen ausgeblendet
    /// werden, 0 = nie; fehlt die Zeile, gilt 7 bzw. 14),
    /// scale: Größe in Prozent, fehlt die Zeile 100 (Groesse.Norm);
    /// Anzeigenamen als alias.<zugang>:<schüler-id>, Geburtstage als birthday.<zugang>:<schüler-id>.
    public class Config
    {
        public const int MinWidth = 220, MaxWidth = 700, MinHeight = 120, MaxHeight = 1600, DefaultFixedHeight = 420;
        public static readonly string[] Kinds = { "timetable", "next", "homework", "exams", "classreg", "absences", "messages", "all", "overview" };

        public List<Account> Accounts = new List<Account>();
        public List<WidgetDef> Widgets = new List<WidgetDef>();
        public Dictionary<string, string> Aliases = new Dictionary<string, string>();     // Kind → Anzeigename
        public Dictionary<string, string> Birthdays = new Dictionary<string, string>();   // Kind → Geburtstag (Tag und Monat, auf Wunsch mit Jahr)
        public bool ShortNames = false, ShowTeacher = true;
        public int RefreshMinutes = 30, OpacityPercent = 92, DefaultWidth = 300;
        public string Theme = "auto";          // auto | dark | light
        // Design „Jahreszeiten & Feste“
        public string Design = "standard";     // eines aus Feste.Designs
        public string Festival = "";                 // "" oder eines aus Feste.Festivals (höchstens ein Fest)
        public int IslamicOffset = 0;
        // Anordnung aller Widgets (Layout.cs): frei = jedes bleibt, wo es steht (auch bei Einstellungen ohne diese Zeilen)
        public string Layout = "frei";         // eines aus Arranger.Layouts
        public string LayoutSide = Arranger.SideRight;   // eines aus Arranger.Sides
        public int LayoutColumns = 2;          // Spalten bei „block“ (1–6)
        // Bildschirm der Anordnung (Bildschirme.cs): Schlüssel „2560x1440+1920+0“, "" = Hauptbildschirm; ScreenNr nur für die Anzeige „Bildschirm 2 (nicht angeschlossen)“
        public string Screen = "";
        public int ScreenNr;

        public bool IsComplete
        {
            get { foreach (var a in Accounts) if (a.IsComplete) return true; return false; }
        }

        public static string KindTitle(string kind)
        {
            switch (kind)
            {
                case "timetable": return Texte.AppNameKurz;
                case "next": return Texte.BereichNaechsteStunde;
                case "homework": return Texte.BereichHausuebungen;
                case "exams": return Texte.BereichTests;
                case "classreg": return Texte.BereichKlassenbuch;
                case "absences": return Texte.BereichAbwesenheiten;
                case "messages": return Texte.BereichMitteilungen;
                case "all": return Texte.WidgetSammel;
                case "overview": return Texte.BereichUebersicht;
            }
            return kind;
        }

        public ThemeSettings ThemeSettings()
        {
            var s = new ThemeSettings();
            s.Theme = Design;
            s.Festival = Array.IndexOf(Feste.Festivals, Festival) >= 0 ? Festival : "";
            s.IslamicOffset = IslamicOffset;
            return s;
        }

        public Account FindAccount(string id)
        {
            foreach (var a in Accounts) if (a.Id == id) return a;
            return null;
        }

        /// Nur für Tests: anderer Ordner statt %APPDATA%\StundenplanWidget.
        public static string DirOverride;

        public static string Dir
        {
            get
            {
                string d = DirOverride ?? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "StundenplanWidget");
                Directory.CreateDirectory(d);
                return d;
            }
        }
        static string FilePath { get { return Path.Combine(Dir, "config.txt"); } }

        static readonly Random rnd = new Random();
        public static string NewId(IEnumerable<string> existing)
        {
            var used = new HashSet<string>(existing);
            while (true)
            {
                string id;
                lock (rnd) id = rnd.Next(0x100000, 0xFFFFFF).ToString("x6");
                if (!used.Contains(id)) return id;
            }
        }

        public string NewAccountId() { var ids = new List<string>(); foreach (var a in Accounts) ids.Add(a.Id); return NewId(ids); }
        public string NewWidgetId() { var ids = new List<string>(); foreach (var w in Widgets) ids.Add(w.Id); return NewId(ids); }

        /// Die Anordnung aus dem Einstellungsdialog nur übernehmen, wenn der Dialog sie geändert hat: hat sie sich währenddessen
        /// anderswo geändert (ein Widget wurde gezogen, die Anordnung wurde „frei“), bleibt die neuere (RFB-25).
        /// at: Stand beim Öffnen des Dialogs; current: der Stand jetzt; this: das Ergebnis des Dialogs.
        public void KeepLayoutIfUnchanged(Config at, Config current)
        {
            if (Layout == at.Layout) Layout = current.Layout;
            if (LayoutSide == at.LayoutSide) LayoutSide = current.LayoutSide;
            if (LayoutColumns == at.LayoutColumns) LayoutColumns = current.LayoutColumns;
            if (Screen == at.Screen && ScreenNr == at.ScreenNr) { Screen = current.Screen; ScreenNr = current.ScreenNr; }
        }

        public Config Clone()
        {
            var c = (Config)MemberwiseClone();
            c.Accounts = new List<Account>(); foreach (var a in Accounts) c.Accounts.Add(a.Clone());
            c.Widgets = new List<WidgetDef>(); foreach (var w in Widgets) c.Widgets.Add(w.Clone());
            c.Aliases = new Dictionary<string, string>(Aliases);
            c.Birthdays = new Dictionary<string, string>(Birthdays);
            return c;
        }

        // ------------------------------------------------------------ Laden
        public static Config Load()
        {
            AdoptLeftover();
            CleanBackup();
            if (!File.Exists(FilePath)) return new Config();
            var lines = new List<KeyValuePair<string, string>>();
            foreach (string line in File.ReadAllLines(FilePath, Encoding.UTF8))
            {
                int eq = line.IndexOf('=');
                if (eq > 0) lines.Add(new KeyValuePair<string, string>(line.Substring(0, eq).Trim(), line.Substring(eq + 1)));
            }
            var map = new Dictionary<string, string>();
            foreach (var kv in lines) map[kv.Key] = kv.Value;
            string version;
            if (!map.TryGetValue("version", out version) || version != "2")
            {
                var m = FromVersion1(map);
                if (lines.Count > 0)
                {
                    try { WriteBackup(File.ReadAllLines(FilePath, Encoding.UTF8)); } catch { }
                    try { File.Delete(Path.Combine(Dir, "cache.json")); } catch { }   // alter Zwischenspeicher (nur Stundenplan)
                    m.SaveEncrypted();
                }
                return m;
            }
            var c = new Config();
            c.ReadGlobals(map);
            var accounts = new Dictionary<string, Account>();
            var widgets = new Dictionary<string, WidgetDef>();
            var compactGelesen = new HashSet<string>();
            foreach (var kv in lines)
            {
                string k = kv.Key, v = kv.Value;
                if (k.StartsWith("account."))
                {
                    string[] p = k.Split(new char[] { '.' }, 3);
                    if (p.Length < 3 || p[1].Length == 0) continue;
                    Account a;
                    if (!accounts.TryGetValue(p[1], out a)) { a = new Account(); a.Id = p[1]; accounts[p[1]] = a; c.Accounts.Add(a); }
                    switch (p[2])
                    {
                        case "server": a.Server = v.Trim(); break;
                        case "school": a.School = v.Trim(); break;
                        case "user": a.User = v.Trim(); break;
                        case "password": a.Password = Secrets.Unprotect(v, out a.PasswordUnreadable); break;
                        case "class": a.ClassName = v.Trim(); break;
                    }
                }
                else if (k.StartsWith("widget."))
                {
                    string[] p = k.Split(new char[] { '.' }, 3);
                    if (p.Length < 3 || p[1].Length == 0) continue;
                    WidgetDef w;
                    if (!widgets.TryGetValue(p[1], out w)) { w = new WidgetDef(); w.Id = p[1]; widgets[p[1]] = w; c.Widgets.Add(w); }
                    switch (p[2])
                    {
                        case "kind": w.Kind = Array.IndexOf(Kinds, v.Trim()) >= 0 ? v.Trim() : "timetable"; break;
                        case "child": w.ChildKey = v.Trim(); break;
                        case "sections": w.Sections = ParseSections(v); break;
                        case "compact": w.Compact = v.Trim() == "1"; compactGelesen.Add(w.Id); break;
                        case "overdue": w.Overdue = v.Trim() == "1"; break;
                        case "hideExcused": w.HideExcused = Views.HideDays(ToInt(v, -1), Views.HideExcusedDays); break;
                        case "hideRead": w.HideRead = Views.HideDays(ToInt(v, -1), Views.HideReadDays); break;
                        case "x": w.X = ToInt(v, int.MinValue); break;
                        case "y": w.Y = ToInt(v, int.MinValue); break;
                        case "width": w.Width = Clamp(ToInt(v, 300), MinWidth, MaxWidth); break;
                        case "height": { int hh = ToInt(v, 0); w.Height = hh <= 0 ? 0 : Clamp(hh, MinHeight, MaxHeight); break; }
                        case "topmost": w.TopMost = v.Trim() == "1"; break;
                        case "scale": w.Scale = ToScale(v); break;
                    }
                }
                else if (k.StartsWith("alias.") && k.Length > 6 && v.Trim().Length > 0) c.Aliases[k.Substring(6)] = v.Trim();
                else if (k.StartsWith("birthday.") && k.Length > 9 && v.Trim().Length > 0) c.Birthdays[k.Substring(9)] = v.Trim();
            }
            foreach (var w in c.Widgets)   // ohne gespeicherten Wert: die Vorgabe der Art
                if (!compactGelesen.Contains(w.Id)) w.Compact = WidgetDef.CompactDefault(w.Kind);
            // SI-11: ein nur Base64-kodiertes Passwort älterer Versionen sofort verschlüsseln.
            foreach (var kv in lines)
                if (kv.Key.EndsWith(".password") && kv.Value.StartsWith("b64:")) { c.SaveEncrypted(); break; }
            return c;
        }

        /// Übernahme von Altdaten: Lässt sich nicht verschlüsseln, wird das Passwort verworfen
        /// (neu eingeben), statt unverschlüsselt liegen zu bleiben.
        void SaveEncrypted()
        {
            try { Save(); }
            catch (CryptographicException)
            {
                foreach (var a in Accounts) a.Password = "";
                Save();
            }
        }

        static string BackupPath { get { return Path.Combine(Dir, "config-v1.txt"); } }

        /// Sicherung der Einstellungen von Version 1 – ohne die Passwortzeile.
        static void WriteBackup(string[] lines)
        {
            var keep = new List<string>();
            foreach (string line in lines)
                if (!line.TrimStart().StartsWith("password=")) keep.Add(line);
            if (File.Exists(BackupPath)) Wipe(BackupPath);
            File.WriteAllLines(BackupPath, keep.ToArray(), new UTF8Encoding(false));
        }

        /// Sicherungen früherer Versionen enthielten das Passwort.
        static void CleanBackup()
        {
            try
            {
                if (!File.Exists(BackupPath)) return;
                string[] lines = File.ReadAllLines(BackupPath, Encoding.UTF8);
                foreach (string line in lines)
                    if (line.TrimStart().StartsWith("password=")) { WriteBackup(lines); return; }
            }
            catch (IOException) { }
            catch (UnauthorizedAccessException) { }
        }

        static void Wipe(string path)
        {
            File.WriteAllBytes(path, new byte[new FileInfo(path).Length]);
        }

        void ReadGlobals(Dictionary<string, string> map)
        {
            ShortNames = Get(map, "shortNames", "0") == "1";
            ShowTeacher = Get(map, "showTeacher", "1") == "1";
            RefreshMinutes = Math.Max(5, ToInt(Get(map, "refreshMinutes", ""), 30));
            Theme = Get(map, "theme", "auto");
            if (Theme != "dark" && Theme != "light") Theme = "auto";
            OpacityPercent = Clamp(ToInt(Get(map, "opacity", ""), 92), 40, 100);
            DefaultWidth = Clamp(ToInt(Get(map, "width", ""), 300), MinWidth, MaxWidth);
            Design = Get(map, "design", "standard");
            if (Array.IndexOf(Feste.Designs, Design) < 0) Design = "standard";
            // bis 2.0.0-beta: "festivals" als Liste mit mehreren Festen → das erste übernehmen
            Festival = map.ContainsKey("festival") ? Get(map, "festival", "").Trim() : Feste.FestivalFromList(Get(map, "festivals", "").Split(','));
            if (Array.IndexOf(Feste.Festivals, Festival) < 0) Festival = "";
            IslamicOffset = Clamp(ToInt(Get(map, "islamicOffset", ""), 0), -2, 2);
            Layout = Get(map, "layout", "frei").Trim();
            if (Array.IndexOf(Arranger.Layouts, Layout) < 0) Layout = "frei";
            LayoutSide = Get(map, "layoutSide", Arranger.SideRight).Trim();
            if (Array.IndexOf(Arranger.Sides, LayoutSide) < 0) LayoutSide = Arranger.SideRight;
            LayoutColumns = Clamp(ToInt(Get(map, "layoutColumns", ""), 2), 1, 6);
            Screen = Get(map, "screen", "").Trim();
            ScreenNr = Math.Max(0, ToInt(Get(map, "screenNr", ""), 0));
        }

        /// Version 1: ein Zugang und ein Fenster (server, school, user, password, class, mode, x, y, width …).
        static Config FromVersion1(Dictionary<string, string> map)
        {
            var c = new Config();
            if (map.Count == 0) return c;
            c.ReadGlobals(map);
            var a = new Account();
            a.Server = Get(map, "server", "").Trim(); a.School = Get(map, "school", "").Trim(); a.User = Get(map, "user", "").Trim();
            a.Password = Secrets.Unprotect(Get(map, "password", ""), out a.PasswordUnreadable); a.ClassName = Get(map, "class", "").Trim();
            if (a.Server.Length > 0 || a.School.Length > 0 || a.User.Length > 0)
            {
                a.Id = c.NewAccountId();
                c.Accounts.Add(a);
            }
            var w = new WidgetDef();
            w.Id = c.NewWidgetId();
            w.Kind = "timetable";
            w.X = ToInt(Get(map, "x", ""), int.MinValue); w.Y = ToInt(Get(map, "y", ""), int.MinValue);
            w.Width = c.DefaultWidth;
            w.TopMost = Get(map, "mode", "desktop") == "top";
            c.Widgets.Add(w);
            return c;
        }

        static string Get(Dictionary<string, string> map, string k, string def) { string v; return map.TryGetValue(k, out v) ? v : def; }

        /// "classreg,absences" → bekannte Bereiche in fester Reihenfolge; leer (oder fehlt die Zeile) = alle.
        static List<string> ParseSections(string v)
        {
            var given = new List<string>();
            foreach (string t in (v ?? "").Split(',')) given.Add(t.Trim());
            var list = new List<string>();
            foreach (string s in Views.Sections) if (given.Contains(s)) list.Add(s);
            return list;
        }
        static int ToInt(string s, int def)
        {
            int v; return int.TryParse((s ?? "").Trim(), NumberStyles.Integer, CultureInfo.InvariantCulture, out v) ? v : def;
        }
        static int Clamp(int v, int min, int max) { return Math.Min(max, Math.Max(min, v)); }

        /// Größe aus der Einstellung: eine Zahl (auch mit Komma-Stellen) wird zum nächsten Fünfer gerundet und auf 70 bis 130 begrenzt, alles andere ist 100.
        static int ToScale(string s)
        {
            double d;
            if (!double.TryParse((s ?? "").Trim(), NumberStyles.Float, CultureInfo.InvariantCulture, out d)) return Groesse.Standard;
            return Groesse.Norm(d);
        }

        // ------------------------------------------------------------ Speichern
        public void Save()
        {
            var sb = new StringBuilder();
            Action<string, object> w = delegate (string k, object v)
            {
                sb.Append(k).Append('=').Append(Convert.ToString(v, CultureInfo.InvariantCulture).Replace("\r", "").Replace("\n", "")).Append("\r\n");
            };
            w("version", 2);
            w("refreshMinutes", RefreshMinutes); w("shortNames", ShortNames ? "1" : "0"); w("showTeacher", ShowTeacher ? "1" : "0");
            w("theme", Theme); w("opacity", OpacityPercent); w("width", DefaultWidth);
            w("design", Design); w("festival", Festival); w("islamicOffset", IslamicOffset);
            w("layout", Layout); w("layoutSide", LayoutSide); w("layoutColumns", LayoutColumns);
            w("screen", Screen); w("screenNr", ScreenNr);
            foreach (var a in Accounts)
            {
                string p = "account." + a.Id + ".";
                w(p + "server", a.Server); w(p + "school", a.School); w(p + "user", a.User);
                w(p + "password", Secrets.Protect(a.Password)); w(p + "class", a.ClassName);
            }
            foreach (var kv in Aliases) w("alias." + kv.Key, kv.Value);
            foreach (var kv in Birthdays) w("birthday." + kv.Key, kv.Value);
            foreach (var x in Widgets)
            {
                string p = "widget." + x.Id + ".";
                w(p + "kind", x.Kind); w(p + "child", x.ChildKey); w(p + "sections", string.Join(",", x.Sections.ToArray()));
                w(p + "compact", x.Compact ? "1" : "0"); w(p + "overdue", x.Overdue ? "1" : "0");
                w(p + "hideExcused", x.HideExcused); w(p + "hideRead", x.HideRead);
                w(p + "x", x.X); w(p + "y", x.Y); w(p + "width", x.Width); w(p + "height", x.Height); w(p + "topmost", x.TopMost ? "1" : "0"); w(p + "scale", x.Scale);
            }
            string tmp = FilePath + ".tmp";
            File.WriteAllText(tmp, sb.ToString(), new UTF8Encoding(false));
            if (File.Exists(FilePath) && File.ReadAllText(FilePath).Contains("password=b64:")) Wipe(FilePath);   // SI-11: alten Klartext überschreiben
            ReplaceFile(tmp, FilePath);
        }

        /// Die neue Datei an die Stelle der alten setzen, ohne dass die alte vorher fehlt: File.Replace tauscht in einem
        /// Zug, ein Absturz dazwischen lässt entweder die alte oder die neue Datei ganz da (RFB-11). Gibt es die alte
        /// noch nicht, genügt Move.
        public static void ReplaceFile(string tmp, string target)
        {
            if (File.Exists(target)) File.Replace(tmp, target, null);
            else File.Move(tmp, target);
        }

        /// Ein Absturz älterer Versionen zwischen „alte Datei löschen“ und „neue umbenennen“ ließ nur config.txt.tmp
        /// zurück: diese Datei wird übernommen, wenn sie ganz geschrieben ist (letzte Zeile endet mit Zeilenende) und
        /// config.txt fehlt. Eine Zwischendatei neben einer vorhandenen config.txt ist ein unfertiger Schreibversuch.
        static void AdoptLeftover()
        {
            string tmp = FilePath + ".tmp";
            try
            {
                if (!File.Exists(tmp)) return;
                if (File.Exists(FilePath)) { Discard(tmp); return; }
                string text = File.ReadAllText(tmp, Encoding.UTF8);
                if (text.StartsWith("version=") && text.EndsWith("\n")) File.Move(tmp, FilePath);
                else Discard(tmp);   // unfertig und ohne config.txt: nicht übernehmen, aber auch nicht mit altem Klartext liegen lassen
            }
            catch (IOException) { }
            catch (UnauthorizedAccessException) { }
        }

        /// Eine Zwischendatei verwerfen: erst überschreiben (SI-11: es kann altes Base64 oder Klartext darin liegen), dann löschen.
        static void Discard(string path)
        {
            try { Wipe(path); } catch { }
            File.Delete(path);
        }

        /// Laden mit Meldung statt Absturz: Ist config.txt gesperrt (Virenscanner, Synchronisierung), wird kurz neu
        /// versucht; gelingt es nicht, steht in LoadError, was zu sagen ist, und das Ergebnis ist null – nie eine leere
        /// Konfiguration, die beim nächsten Speichern alle Zugänge überschriebe (RFB-11).
        public static Config TryLoad(out string error)
        {
            error = "";
            for (int attempt = 1; ; attempt++)
            {
                try { return Load(); }
                catch (Exception ex)
                {
                    if ((ex is IOException || ex is UnauthorizedAccessException) && attempt < 4) { System.Threading.Thread.Sleep(250); continue; }
                    error = LoadFailed;
                    return null;
                }
            }
        }

        public const string LoadFailed = Texte.EinstLadenFehlgeschlagen;

        public const string NoPassword = Texte.EinstPasswortFehlt;

        /// "" oder warum dieser Zugang nicht benutzt oder gespeichert werden darf (SI-2, SI-5).
        public static string Refusal(Account a)
        {
            string server = UntisClient.NormalizeServer(a.Server);
            if (server.Length > 0 && !UntisClient.UrlAllowed(server)) return Texte.FehlerNurHttps;
            // nie ein Zugang ohne Passwort: der Abruf meldete sonst alle 5 min „Kein Passwort gespeichert“ (RFB-16)
            if (string.IsNullOrEmpty(a.Password)) return NoPassword;
            return Secrets.Problem(a.Password);
        }

        // ------------------------------------------------------------ Autostart
        const string RunKey = @"Software\Microsoft\Windows\CurrentVersion\Run";
        const string RunName = "StundenplanWidget";

        public static bool AutostartEnabled
        {
            get
            {
                try
                {
                    using (var k = Registry.CurrentUser.OpenSubKey(RunKey))
                        return k != null && k.GetValue(RunName) != null;
                }
                catch { return false; }
            }
            set
            {
                using (var k = Registry.CurrentUser.CreateSubKey(RunKey))
                {
                    if (value) k.SetValue(RunName, "\"" + Environment.ProcessPath + "\"");
                    else if (k.GetValue(RunName) != null) k.DeleteValue(RunName);
                }
            }
        }

        public static bool WindowsUsesLightTheme()
        {
            try
            {
                using (var k = Registry.CurrentUser.OpenSubKey(@"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"))
                {
                    object v = k == null ? null : k.GetValue("AppsUseLightTheme");
                    return v is int && (int)v == 1;
                }
            }
            catch { return false; }
        }
    }
}
