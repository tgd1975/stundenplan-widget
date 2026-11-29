using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Security.Cryptography;
using System.Text;
using Microsoft.Win32;

namespace StundenplanWidget
{
    /// Einstellungen in %APPDATA%\StundenplanWidget\config.txt (Passwort per DPAPI verschlüsselt).
    public class Config
    {
        public string Server = "", School = "", User = "", Password = "", ClassName = "";
        public bool ShortNames = false, ShowTeacher = true;
        public int RefreshMinutes = 30;
        public string Theme = "auto";     // auto | dark | light
        public string Mode = "desktop";   // desktop | top
        public int Width = 300, OpacityPercent = 92;
        public int X = int.MinValue, Y = int.MinValue;

        public bool IsComplete
        {
            get { return Server.Length > 0 && School.Length > 0 && User.Length > 0; }
        }

        public static string Dir
        {
            get
            {
                string d = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "StundenplanWidget");
                Directory.CreateDirectory(d);
                return d;
            }
        }
        static string FilePath { get { return Path.Combine(Dir, "config.txt"); } }

        public static Config Load()
        {
            var c = new Config();
            if (!File.Exists(FilePath)) return c;
            var map = new Dictionary<string, string>();
            foreach (string line in File.ReadAllLines(FilePath, Encoding.UTF8))
            {
                int eq = line.IndexOf('=');
                if (eq > 0) map[line.Substring(0, eq).Trim()] = line.Substring(eq + 1);
            }
            Func<string, string, string> s = delegate (string k, string def) { string v; return map.TryGetValue(k, out v) ? v : def; };
            Func<string, int, int> i = delegate (string k, int def)
            {
                int v; return int.TryParse(s(k, ""), NumberStyles.Integer, CultureInfo.InvariantCulture, out v) ? v : def;
            };
            c.Server = s("server", ""); c.School = s("school", ""); c.User = s("user", "");
            c.ClassName = s("class", "");
            c.Password = Unprotect(s("password", ""));
            c.ShortNames = s("shortNames", "0") == "1";
            c.ShowTeacher = s("showTeacher", "1") == "1";
            c.RefreshMinutes = Math.Max(5, i("refreshMinutes", 30));
            c.Theme = s("theme", "auto"); c.Mode = s("mode", "desktop");
            c.Width = Math.Max(220, i("width", 300)); c.OpacityPercent = Math.Min(100, Math.Max(40, i("opacity", 92)));
            c.X = i("x", int.MinValue); c.Y = i("y", int.MinValue);
            return c;
        }

        public void Save()
        {
            var sb = new StringBuilder();
            Action<string, object> w = delegate (string k, object v)
            {
                sb.Append(k).Append('=').Append(Convert.ToString(v, CultureInfo.InvariantCulture).Replace("\r", "").Replace("\n", "")).Append("\r\n");
            };
            w("server", Server); w("school", School); w("user", User); w("password", Protect(Password));
            w("class", ClassName); w("shortNames", ShortNames ? "1" : "0"); w("showTeacher", ShowTeacher ? "1" : "0");
            w("refreshMinutes", RefreshMinutes); w("theme", Theme); w("mode", Mode);
            w("width", Width); w("opacity", OpacityPercent); w("x", X); w("y", Y);
            File.WriteAllText(FilePath, sb.ToString(), new UTF8Encoding(false));
        }

        static readonly byte[] Entropy = Encoding.UTF8.GetBytes("StundenplanWidget.v1");

        static string Protect(string plain)
        {
            if (string.IsNullOrEmpty(plain)) return "";
            try
            {
                byte[] enc = ProtectedData.Protect(Encoding.UTF8.GetBytes(plain), Entropy, DataProtectionScope.CurrentUser);
                return "dpapi:" + Convert.ToBase64String(enc);
            }
            catch
            {
                // DPAPI nicht verfügbar (nur außerhalb von Windows denkbar)
                return "b64:" + Convert.ToBase64String(Encoding.UTF8.GetBytes(plain));
            }
        }

        static string Unprotect(string stored)
        {
            try
            {
                if (stored.StartsWith("dpapi:"))
                    return Encoding.UTF8.GetString(ProtectedData.Unprotect(Convert.FromBase64String(stored.Substring(6)), Entropy, DataProtectionScope.CurrentUser));
                if (stored.StartsWith("b64:"))
                    return Encoding.UTF8.GetString(Convert.FromBase64String(stored.Substring(4)));
            }
            catch { }
            return "";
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
                    if (value) k.SetValue(RunName, "\"" + System.Windows.Forms.Application.ExecutablePath + "\"");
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

    /// Zwischenspeicher der letzten erfolgreichen Abfrage (für Offline-Start).
    public static class Cache
    {
        static string FilePath { get { return Path.Combine(Config.Dir, "cache.json"); } }

        public static void Save(List<Lesson> lessons, DateTime fetched, string key)
        {
            try
            {
                var arr = new List<object>();
                foreach (var l in lessons) arr.Add(l.ToDict());
                var root = new Dictionary<string, object>();
                root["fetched"] = fetched.ToString("o", CultureInfo.InvariantCulture);
                root["key"] = key;
                root["lessons"] = arr;
                File.WriteAllText(FilePath, Json.Write(root), new UTF8Encoding(false));
            }
            catch { }
        }

        public static bool Load(string key, out List<Lesson> lessons, out DateTime fetched)
        {
            lessons = new List<Lesson>(); fetched = DateTime.MinValue;
            try
            {
                if (!File.Exists(FilePath)) return false;
                var root = Json.Obj(Json.Parse(File.ReadAllText(FilePath, Encoding.UTF8)));
                if (Json.Str(root, "key") != key) return false;
                fetched = DateTime.Parse(Json.Str(root, "fetched"), CultureInfo.InvariantCulture, DateTimeStyles.RoundtripKind);
                var arr = Json.Arr(Json.Get(root, "lessons"));
                if (arr != null) foreach (object o in arr) lessons.Add(Lesson.FromDict(Json.Obj(o)));
                return true;
            }
            catch { return false; }
        }
    }
}
