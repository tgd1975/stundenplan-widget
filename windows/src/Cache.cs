// Stundenplan-Widget für Windows – Zwischenspeicher je Zugang.
using System;
using System.Collections.Generic;
using System.IO;
using System.Text;

namespace StundenplanWidget
{
    /// Zwischenspeicher je Zugang (cache-<id>.json) – Anzeige auch offline nach Neustart.
    public static class Cache
    {
        static string PathFor(string accountId) { return Path.Combine(Config.Dir, "cache-" + accountId + ".json"); }

        public static void Save(Account a, AccountData data)
        {
            try
            {
                var root = new Dictionary<string, object>();
                root["key"] = a.CacheKey;
                root["data"] = data.ToDict();
                string f = PathFor(a.Id), tmp = f + ".tmp";
                File.WriteAllText(tmp, Json.Write(root), new UTF8Encoding(false));
                Config.ReplaceFile(tmp, f);
            }
            catch { }
        }

        public static AccountData Load(Account a)
        {
            try
            {
                string f = PathFor(a.Id);
                if (!File.Exists(f)) return new AccountData();
                var root = Json.Obj(Json.Parse(File.ReadAllText(f, Encoding.UTF8)));
                if (Json.Str(root, "key") != a.CacheKey) return new AccountData();
                return AccountData.FromDict(Json.Obj(Json.Get(root, "data")));
            }
            catch { return new AccountData(); }
        }

        public static void Delete(string accountId)
        {
            try { File.Delete(PathFor(accountId)); } catch { }
        }
    }
}
