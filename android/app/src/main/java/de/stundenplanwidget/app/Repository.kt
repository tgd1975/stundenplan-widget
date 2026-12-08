package de.stundenplanwidget.app

import android.content.Context
import de.stundenplanwidget.app.core.AccountData
import de.stundenplanwidget.app.core.AccountView
import de.stundenplanwidget.app.core.CacheJson
import de.stundenplanwidget.app.core.Refresh
import de.stundenplanwidget.app.core.Untis
import org.json.JSONObject
import java.io.File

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
        runtime(ctx).edit().remove("attempt.$id").commit()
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

    /** Zeit des letzten Versuchs (auch eines fehlgeschlagenen) – damit die Pause nach einem Fehler ab dort zählt. */
    private fun attemptedAt(ctx: Context, id: String) = runtime(ctx).getLong("attempt.$id", 0)

    /** Muss der Zugang neu geladen werden? Die Regeln stehen in [Refresh.due] (mit Test). */
    fun due(ctx: Context, acc: Account, minAgeMillis: Long, force: Boolean = false): Boolean =
        Refresh.due(load(ctx, acc), attemptedAt(ctx, acc.id), minAgeMillis, force)

    /** Netzabruf eines Zugangs (blockierend, nicht im UI-Thread) + Speichern. Fehler behalten die alten Daten. */
    fun refresh(ctx: Context, acc: Account): AccountData {
        val old = load(ctx, acc)
        // Die Versuchszeit nur für einen Zugang, den es noch gibt (sonst bliebe sie nach dem Entfernen liegen).
        if (Settings.load(ctx).account(acc.id) != null) runtime(ctx).edit().putLong("attempt.${acc.id}", System.currentTimeMillis()).commit()
        val new = Refresh.attempt(old, {
            // passwordChecked: ein Fehler des Schlüsselspeichers meldet sich selbst, nicht als „Kein Passwort gespeichert“
            Untis.fetchAccount(acc.server, acc.school, acc.user, Settings.passwordChecked(acc), acc.className, previous = old)
        }) { CrashLog.record(ctx, "Abruf", it, fatal = false) }
        // Wurde der Zugang währenddessen geändert oder entfernt, Ergebnis verwerfen.
        val current = Settings.load(ctx).account(acc.id)
        if (current == null) runtime(ctx).edit().remove("attempt.${acc.id}").commit()
        if (current != null && current.cacheKey == acc.cacheKey && current.passwordEnc == acc.passwordEnc) save(ctx, acc, new)
        return new
    }
}
