package de.stundenplanwidget.app

import android.content.Context
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

/** Unveränderliche Momentaufnahme der Einstellungen. */
data class Config(
    val server: String = "",
    val school: String = "",
    val user: String = "",
    val password: String = "",
    val className: String = "",
    val shortNames: Boolean = false,
    val showTeacher: Boolean = true,
    val refreshMinutes: Int = 30,
) {
    val isComplete get() = server.isNotBlank() && school.isNotBlank() && user.isNotBlank()
    val cacheKey get() = "$server|$school|$user|$className"
}

object Settings {
    private const val PREFS = "settings"

    fun load(ctx: Context): Config {
        val p = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        return Config(
            server = p.getString("server", "").orEmpty(),
            school = p.getString("school", "").orEmpty(),
            user = p.getString("user", "").orEmpty(),
            password = Crypto.decrypt(p.getString("password", "").orEmpty()),
            className = p.getString("class", "").orEmpty(),
            shortNames = p.getBoolean("shortNames", false),
            showTeacher = p.getBoolean("showTeacher", true),
            refreshMinutes = p.getInt("refreshMinutes", 30),
        )
    }

    fun save(ctx: Context, c: Config) {
        ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit()
            .putString("server", c.server).putString("school", c.school).putString("user", c.user)
            .putString("password", Crypto.encrypt(c.password)).putString("class", c.className)
            .putBoolean("shortNames", c.shortNames).putBoolean("showTeacher", c.showTeacher)
            .putInt("refreshMinutes", c.refreshMinutes)
            .apply()
    }
}

/** Verschlüsselt das Passwort mit einem Schlüssel aus dem Android Keystore (AES-GCM). */
object Crypto {
    private const val ALIAS = "password_key"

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

    fun encrypt(plain: String): String {
        if (plain.isEmpty()) return ""
        val c = Cipher.getInstance("AES/GCM/NoPadding")
        c.init(Cipher.ENCRYPT_MODE, key())
        val data = c.iv + c.doFinal(plain.toByteArray(Charsets.UTF_8))
        return "v1:" + Base64.encodeToString(data, Base64.NO_WRAP)
    }

    fun decrypt(stored: String): String {
        if (!stored.startsWith("v1:")) return ""
        return try {
            val data = Base64.decode(stored.substring(3), Base64.NO_WRAP)
            val c = Cipher.getInstance("AES/GCM/NoPadding")
            c.init(Cipher.DECRYPT_MODE, key(), GCMParameterSpec(128, data, 0, 12))
            String(c.doFinal(data, 12, data.size - 12), Charsets.UTF_8)
        } catch (_: Exception) { "" }
    }
}
