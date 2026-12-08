using System;
using System.Collections.Generic;

namespace StundenplanWidget
{
    /// Eine Sitzung je Zugang (Grundsatz 3 der Entwicklung): Hintergrundabruf, „Verbindung testen“ und die Diagnose
    /// nehmen alle die Sperre des Zugangs und warten aufeinander – sonst hätte das Konto zwei Sitzungen (RFB-7).
    /// Die Sperre gilt je Zugang, nicht für alle. Das Programm läuft nur einmal (Mutex in Program.cs): eine Sperre
    /// im Prozess genügt.
    public static class SessionLock
    {
        static readonly Dictionary<string, object> locks = new Dictionary<string, object>();

        /// Schlüssel des WebUntis-Kontos: Server, Schule und Benutzer – so, wie sie auch ein noch nicht gespeicherter
        /// Zugang hat (Klasse und Kennung gehören nicht dazu).
        public static string Key(string server, string school, string user)
        {
            return (UntisClient.NormalizeServer(server) + "|" + (school ?? "").Trim() + "|" + (user ?? "").Trim()).ToLowerInvariant();
        }

        public static string Key(Account a) { return Key(a.Server, a.School, a.User); }

        static object For(string key)
        {
            lock (locks)
            {
                object l;
                if (!locks.TryGetValue(key, out l)) { l = new object(); locks[key] = l; }
                return l;
            }
        }

        /// f läuft, sobald kein anderer Aufruf mit demselben Schlüssel läuft; wartet sonst.
        public static T Run<T>(string key, Func<T> f)
        {
            lock (For(key)) return f();
        }

        public static T Run<T>(Account a, Func<T> f) { return Run(Key(a), f); }
    }
}
