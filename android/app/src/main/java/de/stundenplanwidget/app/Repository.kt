package de.stundenplanwidget.app

import android.content.Context
import de.stundenplanwidget.app.core.AccountData
import de.stundenplanwidget.app.core.AccountView
import de.stundenplanwidget.app.core.CacheJson
import de.stundenplanwidget.app.core.Untis
import de.stundenplanwidget.app.core.UntisException
import org.json.JSONObject
import java.io.File
import java.time.Instant
import java.time.ZoneId

/** Zwischenspeicher pro Zugang (filesDir/state-<id>.json) und Abruf. */
object Repository {
    private val lock = Any()
    private const val LOADING_TIMEOUT = 180_000L

    /** Zuletzt gelesene Daten je Datei – die Widgets lesen oft, geschrieben wird selten. */
    private class Memo(val modified: Long, val length: Long, val key: String, val data: AccountData)
    private val memo = HashMap<String, Memo>()

    private fun file(ctx: Context, id: String) = File(ctx.filesDir, "state-$id.json")

    fun load(ctx: Context, acc: Account): AccountData = synchronized(lock) {
        val f = file(ctx, acc.id)
        if (!f.exists()) return AccountData()
        memo[f.path]?.let { m ->
            if (m.modified == f.lastModified() && m.length == f.length()) return if (m.key == acc.cacheKey) m.data else AccountData()
        }
        try {
            val o = JSONObject(f.readText())
            val key = (o.opt("key") as? String).orEmpty()
            val data = CacheJson.fromJson(o.optJSONObject("data") ?: JSONObject())
            memo[f.path] = Memo(f.lastModified(), f.length(), key, data)
            if (key == acc.cacheKey) data else AccountData()
        } catch (_: Exception) {
            AccountData()
        }
    }

    fun save(ctx: Context, acc: Account, data: AccountData) = synchronized(lock) {
        val f = file(ctx, acc.id)
        val tmp = File(ctx.filesDir, "state-${acc.id}.json.tmp")
        tmp.writeText(JSONObject().put("key", acc.cacheKey).put("data", CacheJson.toJson(data)).toString())
        if (!tmp.renameTo(f)) { f.delete(); tmp.renameTo(f) }
        memo[f.path] = Memo(f.lastModified(), f.length(), acc.cacheKey, data)
    }

    fun delete(ctx: Context, id: String) = synchronized(lock) {
        val f = file(ctx, id)
        memo.remove(f.path)
        f.delete()
    }

    /** Alle vollständigen Zugänge mit ihren Daten (für die Widgets). */
    fun views(ctx: Context, cfg: Config): List<AccountView> = cfg.complete.map { AccountView(it.id, it.user, load(ctx, it)) }

    // ------------------------------------------------------------------ Laden-Anzeige

    private fun runtime(ctx: Context) = ctx.getSharedPreferences("runtime", Context.MODE_PRIVATE)

    fun setLoading(ctx: Context, loading: Boolean) {
        runtime(ctx).edit().putLong("loadingSince", if (loading) System.currentTimeMillis() else 0).commit()
    }

    fun isLoading(ctx: Context): Boolean {
        val since = runtime(ctx).getLong("loadingSince", 0)
        return since > 0 && System.currentTimeMillis() - since < LOADING_TIMEOUT
    }

    // ------------------------------------------------------------------ Abruf

    /**
     * Muss der Zugang neu geladen werden? Bei falschen Zugangsdaten (-8504/-8500) nie automatisch
     * (Kontosperre vermeiden) – nur bei force (manuelles Aktualisieren).
     */
    fun due(data: AccountData, minAgeMillis: Long, force: Boolean = false, now: Long = System.currentTimeMillis()): Boolean {
        if (force) return true
        if (data.credentialsRejected) return false
        if (data.fetchedAt <= 0) return true
        val zone = ZoneId.systemDefault()
        val otherDay = Instant.ofEpochMilli(data.fetchedAt).atZone(zone).toLocalDate() != Instant.ofEpochMilli(now).atZone(zone).toLocalDate()
        return now - data.fetchedAt >= minAgeMillis || otherDay
    }

    /** Netzabruf eines Zugangs (blockierend, nicht im UI-Thread) + Speichern. Fehler behalten die alten Daten. */
    fun refresh(ctx: Context, acc: Account): AccountData {
        val old = load(ctx, acc)
        val new = try {
            Untis.fetchAccount(acc.server, acc.school, acc.user, Settings.password(acc), acc.className, previous = old)
        } catch (e: UntisException) {
            old.copy(error = e.message.orEmpty(), errorCode = e.code)
        } catch (e: Throwable) {
            CrashLog.record(ctx, "Abruf", e, fatal = false)   // fester Text: label nennt Benutzer und Schule (SI-7)
            old.copy(error = "Interner Fehler: ${e.javaClass.simpleName}: ${e.message.orEmpty()}", errorCode = 0)
        }
        // Wurde der Zugang währenddessen geändert oder entfernt, Ergebnis verwerfen.
        val current = Settings.load(ctx).account(acc.id)
        if (current != null && current.cacheKey == acc.cacheKey && current.passwordEnc == acc.passwordEnc) save(ctx, acc, new)
        return new
    }
}
