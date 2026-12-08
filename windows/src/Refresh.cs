// Stundenplan-Widget für Windows – wann ein Zugang neu geladen wird und was bei einem Fehler stehen bleibt.
// Reine Rechnung ohne Fenster, Zeitgeber und Netz (App.cs ruft sie auf); die Tests prüfen sie mit festen Zeiten.
using System;

namespace StundenplanWidget
{
    public static class Refresh
    {
        /// WebUntis-Fehlercodes, nach denen nicht von selbst neu angemeldet wird (Schutz vor Kontosperre).
        public const int WrongPassword = -8504, SchoolNotFound = -8500;

        /// Bei falschem Passwort oder falscher Schule keine automatischen Wiederholungen – auch nicht nach einem Neustart,
        /// weil der Fehler im Zwischenspeicher steht –, bis der Zugang geändert oder „Jetzt aktualisieren“ gewählt wird.
        public static bool Rejected(AccountData st)
        {
            return st != null && (st.ErrorCode == WrongPassword || st.ErrorCode == SchoolNotFound);
        }

        /// Ist der Zugang jetzt fällig? Nach dem Aufwachen (resumed) sofort, sonst nach RefreshMinutes oder am neuen Tag;
        /// zwischen zwei Versuchen mindestens eine Minute, nach einem Fehler fünf (höchstens RefreshMinutes).
        public static bool Due(bool complete, AccountData st, DateTime now, DateTime lastAttempt, bool resumed, int refreshMinutes)
        {
            if (!complete || Rejected(st)) return false;
            bool due = resumed || (now - st.FetchedAt).TotalMinutes >= refreshMinutes || st.FetchedAt.Date != now.Date;
            double minGap = st.Error.Length > 0 ? Math.Min(5, refreshMinutes) : 1;
            return due && (now - lastAttempt).TotalMinutes >= minGap;
        }

        /// Der Abruf des Zugangs ist gescheitert: die letzten Daten bleiben stehen, nur Fehlertext und -code ändern sich (RFE-1).
        public static AccountData Failed(AccountData st, string error, int code)
        {
            st.Error = string.IsNullOrEmpty(error) ? Texte.FehlerUnbekannt : error;
            st.ErrorCode = code;
            return st;
        }

        /// Soll das Netzwerk-Ereignis „wieder online“ einen Abruf anstoßen? Ja, wenn ein Zugang mit Fehler dabei ist, der
        /// nicht abgewiesen wurde.
        public static bool RetryAfterNetwork(AccountData st)
        {
            return st != null && st.Error.Length > 0 && !Rejected(st);
        }
    }
}
