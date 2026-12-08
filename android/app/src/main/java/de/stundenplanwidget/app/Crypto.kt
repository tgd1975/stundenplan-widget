package de.stundenplanwidget.app

import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import de.stundenplanwidget.app.core.Texte
import de.stundenplanwidget.app.core.UntisException
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

/** Verschlüsselt Passwörter mit einem Schlüssel aus dem Android Keystore (AES-GCM). */
object Crypto {
    private const val ALIAS = "password_key"
    const val SAVE_FAILED = Texte.schluesselFehlgeschlagenVoll

    private fun key(): SecretKey {
        val ks = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        (ks.getKey(ALIAS, null) as? SecretKey)?.let { return it }
        val gen = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore")
        gen.init(
            KeyGenParameterSpec.Builder(ALIAS, KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .build()
        )
        return gen.generateKey()
    }

    /** Ein Fehler des Keystores kommt als UntisException mit festem Text (wie bei [decryptChecked]). */
    fun encrypt(plain: String): String {
        if (plain.isEmpty()) return ""
        return try {
            val c = Cipher.getInstance("AES/GCM/NoPadding")
            c.init(Cipher.ENCRYPT_MODE, key())
            val data = c.iv + c.doFinal(plain.toByteArray(Charsets.UTF_8))
            "v1:" + Base64.encodeToString(data, Base64.NO_WRAP)
        } catch (_: Exception) {
            // TEXT-NACHTRAG: schluessel_vorgang_speichern (bis dahin das Wort der Schaltfläche)
            throw UntisException(0, SAVE_FAILED, Texte.schluesselFehlgeschlagenKurz(Texte.speichern))
        }
    }

    fun decrypt(stored: String): String = try { decryptChecked(stored) } catch (_: UntisException) { "" }

    /**
     * Wie [decrypt], aber ein Fehler beim Lesen kommt als UntisException mit festem Text (ohne Text des Systems:
     * Meldungen des Keystores können Aliasse oder Pfade enthalten) – die Diagnose unterscheidet so „Keystore
     * antwortet nicht“ von „kein Passwort gespeichert“.
     */
    fun decryptChecked(stored: String): String {
        if (!stored.startsWith("v1:")) return ""
        return try {
            val data = Base64.decode(stored.substring(3), Base64.NO_WRAP)
            val c = Cipher.getInstance("AES/GCM/NoPadding")
            c.init(Cipher.DECRYPT_MODE, key(), GCMParameterSpec(128, data, 0, 12))
            String(c.doFinal(data, 12, data.size - 12), Charsets.UTF_8)
        } catch (_: Exception) {
            throw UntisException(0, Texte.schluesselFehlgeschlagenKurz(Texte.schluesselVorgangLesen))
        }
    }
}
