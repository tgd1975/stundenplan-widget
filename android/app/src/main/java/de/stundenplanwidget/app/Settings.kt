package de.stundenplanwidget.app

import android.content.Context
import android.content.SharedPreferences
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import de.stundenplanwidget.app.core.Display
import de.stundenplanwidget.app.core.Feste
import de.stundenplanwidget.app.core.Look
import de.stundenplanwidget.app.core.ThemeSettings
import de.stundenplanwidget.app.core.UntisException
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.security.KeyStore
import java.security.SecureRandom
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

/** Ein WebUntis-Zugang (Schüler- oder Eltern-Konto). Das Passwort liegt nur verschlüsselt vor. */
data class Account(
    val id: String,
    val server: String = "",
    val school: String = "",
    val user: String = "",
    val className: String = "",     // optional: Klassenplan, falls der Schülerplan gesperrt ist
    val passwordEnc: String = "",   // Crypto.encrypt(…)
) {
    val isComplete get() = server.isNotBlank() && school.isNotBlank() && user.isNotBlank()
    val cacheKey get() = "$server|$school|$user|$className"
    val label get() = "$user @ $school"
}

/** Unveränderliche Momentaufnahme der Einstellungen. */
data class Config(
    val accounts: List<Account> = emptyList(),
    val shortNames: Boolean = false,
    val showTeacher: Boolean = true,
    val refreshMinutes: Int = 30,
    val aliases: Map<String, String> = emptyMap(),     // "konto:schülerId" → Anzeigename
    val theme: String = "standard",                    // eines aus Feste.DESIGNS
    val festival: String = "",                         // "" oder eines aus Feste.FESTIVALS (höchstens ein Fest)
    val islamicOffset: Int = 0,                        // −2 … +2 Tage
    val birthdays: Map<String, String> = emptyMap(),   // "konto:schülerId" → "TT.MM." oder "TT.MM.JJJJ"
) {
    val complete get() = accounts.filter { it.isComplete }
    val isComplete get() = complete.isNotEmpty()
    val display get() = Display(shortNames, showTeacher)
    val look get() = Look(ThemeSettings(theme, festival, islamicOffset), birthdays)
    fun account(id: String?) = accounts.firstOrNull { it.id == id }
}

object Settings {
    private const val PREFS = "settings"
    private val lock = Any()

    private fun prefs(ctx: Context) = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE)

    fun load(ctx: Context): Config = synchronized(lock) {
        val p = prefs(ctx)
        migrate(ctx, p)
        Config(
            accounts = parseAccounts(p.getString("accounts", null)),
            shortNames = p.getBoolean("shortNames", false),
            showTeacher = p.getBoolean("showTeacher", true),
            refreshMinutes = p.getInt("refreshMinutes", 30),
            aliases = parseMap(p.getString("aliases", null)),
            theme = p.getString("theme", null).orEmpty().takeIf { it in Feste.DESIGNS } ?: "standard",
            // bis 2.0.0-beta: "festivals" als Liste mehrerer Feste → das erste übernehmen
            festival = if (p.contains("festival")) p.getString("festival", null).orEmpty().takeIf { it in Feste.FESTIVALS }.orEmpty()
                else Feste.festivalFromList(parseList(p.getString("festivals", null))),
            islamicOffset = p.getInt("islamicOffset", 0).coerceIn(-2, 2),
            birthdays = parseMap(p.getString("birthdays", null)),
        )
    }

    /**
     * Version 1 kannte genau einen Zugang (server/school/user/password/class direkt in den
     * Einstellungen). Daraus wird Zugang "1"; der alte Zwischenspeicher (state.json) entfällt.
     */
    private fun migrate(ctx: Context, p: SharedPreferences) {
        if (p.contains("accounts")) return
        val arr = JSONArray()
        val server = p.getString("server", null).orEmpty()
        val user = p.getString("user", null).orEmpty()
        if (server.isNotBlank() || user.isNotBlank()) {
            arr.put(JSONObject().put("id", "1").put("server", server).put("school", p.getString("school", null).orEmpty())
                .put("user", user).put("className", p.getString("class", null).orEmpty())
                .put("password", p.getString("password", null).orEmpty()))   // bereits verschlüsselt (v1:…)
        }
        p.edit().putString("accounts", arr.toString())
            .remove("server").remove("school").remove("user").remove("password").remove("class")
            .commit()
        File(ctx.filesDir, "state.json").delete()
    }

    private fun parseAccounts(s: String?): List<Account> = try {
        val arr = JSONArray(s ?: "[]")
        (0 until arr.length()).mapNotNull { arr.optJSONObject(it) }.map {
            Account(str(it, "id"), str(it, "server"), str(it, "school"), str(it, "user"), str(it, "className"), str(it, "password"))
        }.filter { it.id.isNotEmpty() }
    } catch (_: Exception) { emptyList() }

    private fun parseMap(s: String?): Map<String, String> = try {
        val o = JSONObject(s ?: "{}")
        val out = LinkedHashMap<String, String>()
        o.keys().forEach { k -> str(o, k).takeIf { it.isNotEmpty() }?.let { out[k] = it } }
        out
    } catch (_: Exception) { emptyMap() }

    private fun parseList(s: String?): List<String> = try {
        val arr = JSONArray(s ?: "[]")
        (0 until arr.length()).map { arr.opt(it) }.filterIsInstance<String>()
    } catch (_: Exception) { emptyList() }

    /** optString ohne Androids "null"-Eigenheit. */
    private fun str(o: JSONObject, k: String): String = (o.opt(k) as? String).orEmpty()

    private fun writeAccounts(p: SharedPreferences, list: List<Account>) {
        val arr = JSONArray()
        for (a in list) arr.put(JSONObject().put("id", a.id).put("server", a.server).put("school", a.school)
            .put("user", a.user).put("className", a.className).put("password", a.passwordEnc))
        p.edit().putString("accounts", arr.toString()).commit()
    }

    private fun writeMap(p: SharedPreferences, key: String, map: Map<String, String>) {
        val o = JSONObject()
        map.forEach { (k, v) -> o.put(k, v) }
        p.edit().putString(key, o.toString()).commit()
    }

    fun password(acc: Account): String = Crypto.decrypt(acc.passwordEnc)

    /** Wie [password], aber ein Fehler des Keystores wird geworfen (für die Diagnose: fester Text, SI-7). */
    fun passwordChecked(acc: Account): String = Crypto.decryptChecked(acc.passwordEnc)

    /**
     * Neuen Zugang anlegen oder bestehenden ersetzen (gleiche id). Liefert den gespeicherten Zugang.
     * Erst der Keystore: Schlägt er fehl, wird nichts gespeichert (SI-2). [encrypt] nur für Tests ersetzbar.
     */
    fun saveAccount(ctx: Context, acc: Account, password: String, encrypt: (String) -> String = Crypto::encrypt): Account = synchronized(lock) {
        val cfg = load(ctx)
        val old = cfg.account(acc.id)
        val enc = if (old != null && Crypto.decrypt(old.passwordEnc) == password) old.passwordEnc else encrypt(password)
        val saved = acc.copy(passwordEnc = enc)
        val list = if (old != null) cfg.accounts.map { if (it.id == acc.id) saved else it } else cfg.accounts + saved
        writeAccounts(prefs(ctx), list)
        saved
    }

    fun removeAccount(ctx: Context, id: String) = synchronized(lock) {
        val cfg = load(ctx)
        val p = prefs(ctx)
        writeAccounts(p, cfg.accounts.filter { it.id != id })
        writeMap(p, "aliases", cfg.aliases.filterKeys { !it.startsWith("$id:") })
        writeMap(p, "birthdays", cfg.birthdays.filterKeys { !it.startsWith("$id:") })
    }

    fun newAccountId(ctx: Context): String {
        val used = load(ctx).accounts.map { it.id }.toSet()
        val rnd = SecureRandom()
        while (true) {
            val id = "%06x".format(rnd.nextInt(0x1000000))
            if (id !in used) return id
        }
    }

    fun saveDisplay(ctx: Context, shortNames: Boolean, showTeacher: Boolean, refreshMinutes: Int) = synchronized(lock) {
        prefs(ctx).edit().putBoolean("shortNames", shortNames).putBoolean("showTeacher", showTeacher)
            .putInt("refreshMinutes", refreshMinutes).commit()
    }

    fun saveTheme(ctx: Context, theme: String, festival: String, islamicOffset: Int) = synchronized(lock) {
        prefs(ctx).edit().putString("theme", theme)
            .putString("festival", festival.takeIf { it in Feste.FESTIVALS }.orEmpty()).remove("festivals")
            .putInt("islamicOffset", islamicOffset.coerceIn(-2, 2)).commit()
    }

    /** Anzeigename und Geburtstag eines Kindes (leer = zurücksetzen). */
    fun saveKid(ctx: Context, key: String, alias: String?, birthday: String?) = synchronized(lock) {
        val cfg = load(ctx)
        val p = prefs(ctx)
        writeMap(p, "aliases", cfg.aliases.toMutableMap().apply { if (alias.isNullOrBlank()) remove(key) else put(key, alias.trim()) })
        writeMap(p, "birthdays", cfg.birthdays.toMutableMap().apply { if (birthday.isNullOrBlank()) remove(key) else put(key, birthday.trim()) })
    }
}

/** Verschlüsselt Passwörter mit einem Schlüssel aus dem Android Keystore (AES-GCM). */
object Crypto {
    private const val ALIAS = "password_key"
    const val SAVE_FAILED = "Der Android-Keystore hat das Passwort nicht angenommen – nichts gespeichert. " +
        "Gerät neu starten und den Zugang noch einmal speichern."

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
            throw UntisException(0, SAVE_FAILED, "Android-Keystore: Speichern fehlgeschlagen")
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
            throw UntisException(0, "Android-Keystore: Lesen fehlgeschlagen")
        }
    }
}
