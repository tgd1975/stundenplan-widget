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
        /// zwischen zwei Versuchen mindestens eine Minute. Nach einem Fehler gilt die Pause von fünf Minuten ab dem letzten
        /// Versuch (wie Linux, needs_refresh) – nicht ab dem Alter der Daten: sonst wäre sie nach einem gescheiterten
        /// manuellen Abruf sofort um oder erst nach RefreshMinutes.
        public static bool Due(bool complete, AccountData st, DateTime now, DateTime lastAttempt, bool resumed, int refreshMinutes)
        {
            if (!complete || Rejected(st)) return false;
            if (resumed) return (now - lastAttempt).TotalMinutes >= 1;
            if (st.Error.Length > 0 && lastAttempt != DateTime.MinValue) return (now - lastAttempt).TotalMinutes >= RetryMinutes;
            double retry = st.Error.Length > 0 ? RetryMinutes : refreshMinutes;
            bool due = (now - st.FetchedAt).TotalMinutes >= retry || st.FetchedAt.Date != now.Date;
            return due && (now - lastAttempt).TotalMinutes >= 1;
        }

        public const double RetryMinutes = 5;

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
