package de.stundenplanwidget.app

import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import de.stundenplanwidget.app.core.PasswordBox
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

/**
 * Verschlüsselt Passwörter mit einem Schlüssel aus dem Android Keystore (AES-GCM). Nur die Aufrufe des Keystores stehen hier;
 * was gespeichert, gelesen und bei einem Fehler gemeldet wird, entscheidet [PasswordBox] (geprüft auf der JVM).
 */
object Crypto {
    private const val ALIAS = "password_key"
    const val SAVE_FAILED = PasswordBox.SAVE_FAILED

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
    fun encrypt(plain: String): String = PasswordBox.seal(plain) { bytes ->
        val c = Cipher.getInstance("AES/GCM/NoPadding")
        c.init(Cipher.ENCRYPT_MODE, key())
        c.iv + c.doFinal(bytes)
    }

    fun decrypt(stored: String): String = PasswordBox.openOrEmpty(stored, ::keystoreDecrypt)

    /**
     * Wie [decrypt], aber ein Fehler beim Lesen kommt als UntisException mit festem Text (ohne Text des Systems:
     * Meldungen des Keystores können Aliasse oder Pfade enthalten) – die Diagnose unterscheidet so „Keystore
     * antwortet nicht“ von „kein Passwort gespeichert“.
     */
    fun decryptChecked(stored: String): String = PasswordBox.open(stored, ::keystoreDecrypt)

    private fun keystoreDecrypt(iv: ByteArray, cipherText: ByteArray): ByteArray {
        val c = Cipher.getInstance("AES/GCM/NoPadding")
        c.init(Cipher.DECRYPT_MODE, key(), GCMParameterSpec(128, iv))
        return c.doFinal(cipherText)
    }
}
