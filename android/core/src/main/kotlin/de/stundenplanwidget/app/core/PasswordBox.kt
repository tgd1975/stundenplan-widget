package de.stundenplanwidget.app.core

import java.util.Base64

/**
 * Die Entscheidungen des Passwortspeichers (SI-1, SI-2), ohne Android: Was gespeichert wird, was gelesen wird und was bei
 * einem Fehler geschieht. Das Verschlüsseln selbst macht der Android-Keystore (`Crypto.kt` in der App) und kommt als
 * Funktion herein; so lässt sich jeder Zweig auf der JVM prüfen.
 *
 * Format: `v1:` und Base64 (Standardalphabet, mit Auffüllung, ohne Zeilenumbruch) von IV (12 Byte) und Chiffretext – dasselbe wie
 * bisher mit `android.util.Base64.NO_WRAP`; `java.util.Base64` gibt es ab Android 8 (minSdk 26).
 *
 * Nie ein Klartext-Rückfall: Scheitert der Keystore beim Speichern, gibt es keinen Wert, und die Aufrufer speichern nichts.
 */
object PasswordBox {
    const val PREFIX = "v1:"
    /** Länge des IV am Anfang der Daten (AES-GCM). */
    const val IV_BYTES = 12
    const val SAVE_FAILED = Texte.schluesselFehlgeschlagenVoll

    /**
     * Passwort in den gespeicherten Text verwandeln. Leer bleibt leer (nichts zu schützen, der Keystore wird nicht gerufen).
     * [encrypt] liefert IV und Chiffretext; jeder Fehler daraus wird zu einer UntisException mit festem Text – ohne den Text des
     * Systems (er kann Aliasse oder Pfade nennen) und ohne das Passwort.
     */
    fun seal(plain: String, encrypt: (ByteArray) -> ByteArray): String {
        if (plain.isEmpty()) return ""
        return try {
            PREFIX + Base64.getEncoder().encodeToString(encrypt(plain.toByteArray(Charsets.UTF_8)))
        } catch (_: Exception) {
            throw UntisException(0, SAVE_FAILED, Texte.schluesselFehlgeschlagenKurz(Texte.schluesselVorgangSpeichern))
        }
    }

    /**
     * Gespeicherten Text lesen. Was nicht mit `v1:` beginnt, ist kein Passwort (leer, kein Fehler). [decrypt] bekommt IV und
     * Chiffretext getrennt. Jeder Fehler (kaputter Text, Keystore weg, falscher Schlüssel) wird zu einer UntisException mit festem
     * Text, damit die Diagnose „Keystore antwortet nicht“ von „kein Passwort gespeichert“ trennen kann.
     */
    fun open(stored: String, decrypt: (iv: ByteArray, cipherText: ByteArray) -> ByteArray): String {
        if (!stored.startsWith(PREFIX)) return ""
        return try {
            val data = Base64.getDecoder().decode(stored.substring(PREFIX.length))
            String(decrypt(data.copyOfRange(0, IV_BYTES), data.copyOfRange(IV_BYTES, data.size)), Charsets.UTF_8)
        } catch (_: Exception) {
            throw UntisException(0, Texte.schluesselFehlgeschlagenKurz(Texte.schluesselVorgangLesen))
        }
    }

    /** Wie [open], aber ein Fehler heißt „kein Passwort“ (leer). Die App zeigt dann wie bisher „Passwort fehlt“. */
    fun openOrEmpty(stored: String, decrypt: (iv: ByteArray, cipherText: ByteArray) -> ByteArray): String =
        try { open(stored, decrypt) } catch (_: UntisException) { "" }

    /**
     * Der Wert, der für [password] gespeichert wird: Ist es dasselbe Passwort wie das schon gespeicherte, bleibt der alte Wert
     * (kein neuer IV, kein Aufruf des Keystores); sonst wird neu verschlüsselt. Scheitert das, kommt die Ausnahme zum Aufrufer –
     * der speichert dann nichts (SI-2).
     */
    fun valueToStore(oldStored: String?, password: String, read: (String) -> String, encrypt: (String) -> String): String =
        if (oldStored != null && read(oldStored) == password) oldStored else encrypt(password)
}
