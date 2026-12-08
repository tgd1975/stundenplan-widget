// Stundenplan-Widget für Windows – Passwörter im Schlüsselspeicher des Systems (SI-1, SI-2, SI-11): nur DPAPI, kein Rückfall.
using System;
using System.Security.Cryptography;
using System.Text;

namespace StundenplanWidget
{
    public static class Secrets
    {
        static readonly byte[] Entropy = Encoding.UTF8.GetBytes("StundenplanWidget.v1");

        public static bool Unavailable;   // nur Tests: Ausfall der Windows-Verschlüsselung

        /// SI-1/SI-2: nur DPAPI, kein Rückfall – ohne sie wird nichts gespeichert.
        public static string Protect(string plain)
        {
            if (string.IsNullOrEmpty(plain)) return "";
            if (Unavailable) throw new CryptographicException("DPAPI nicht verfügbar");
            byte[] enc = ProtectedData.Protect(Encoding.UTF8.GetBytes(plain), Entropy, DataProtectionScope.CurrentUser);
            return "dpapi:" + Convert.ToBase64String(enc);
        }

        /// "" wenn sich das Passwort verschlüsseln lässt, sonst die Meldung für den Benutzer.
        public static string Problem(string password)
        {
            try { Protect(password); return ""; }
            catch (CryptographicException ex)
            {
                return "Windows kann das Passwort nicht verschlüsseln (DPAPI): " + ex.Message + " – nichts gespeichert.";
            }
        }

        /// Fester Text der Diagnose, wenn sich ein Passwort nicht entschlüsseln lässt (ohne Meldung von Windows).
        public const string ReadFixed = "Windows-Verschlüsselung (DPAPI): Lesen fehlgeschlagen";

        /// Das gespeicherte Passwort lesen („dpapi:…“; „b64:…“ nur von Altdaten, wird beim Speichern verschlüsselt).
        public static string Unprotect(string stored, out bool failed)
        {
            failed = false;
            try
            {
                if (stored.StartsWith("dpapi:"))
                    return Encoding.UTF8.GetString(ProtectedData.Unprotect(Convert.FromBase64String(stored.Substring(6)), Entropy, DataProtectionScope.CurrentUser));
                if (stored.StartsWith("b64:"))
                    return Encoding.UTF8.GetString(Convert.FromBase64String(stored.Substring(4)));
            }
            catch { failed = stored.Length > 0; }
            return "";
        }
    }
}
