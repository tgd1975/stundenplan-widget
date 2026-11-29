package de.stundenplanwidget.app

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.time.LocalDate

data class State(
    val key: String = "",
    val lessons: List<Lesson> = emptyList(),
    val fetchedAt: Long = 0,
    val error: String? = null,
    val errorCode: Int = 0,
    val loadingSince: Long = 0,
) {
    val isLoading get() = loadingSince > 0 && System.currentTimeMillis() - loadingSince < 120_000
    /** Bei falschen Zugangsdaten nicht automatisch weiter anmelden (Kontosperre vermeiden). */
    val credentialsRejected get() = errorCode == -8504 || errorCode == -8500
}

object Repository {
    private val lock = Any()
    private fun file(ctx: Context) = File(ctx.filesDir, "state.json")

    fun load(ctx: Context, cfg: Config = Settings.load(ctx)): State = synchronized(lock) {
        try {
            val f = file(ctx)
            if (!f.exists()) return State(cfg.cacheKey)
            val o = JSONObject(f.readText())
            if (o.optString("key") != cfg.cacheKey) return State(cfg.cacheKey)
            val arr = o.optJSONArray("lessons") ?: JSONArray()
            State(
                key = cfg.cacheKey,
                lessons = (0 until arr.length()).map { Lesson.fromJson(arr.getJSONObject(it)) },
                fetchedAt = o.optLong("fetchedAt"),
                error = if (o.isNull("error")) null else o.optString("error"),
                errorCode = o.optInt("errorCode"),
                loadingSince = o.optLong("loadingSince"),
            )
        } catch (_: Exception) {
            State(cfg.cacheKey)
        }
    }

    fun save(ctx: Context, s: State) = synchronized(lock) {
        val o = JSONObject()
            .put("key", s.key)
            .put("lessons", JSONArray().apply { s.lessons.forEach { put(it.toJson()) } })
            .put("fetchedAt", s.fetchedAt)
            .put("error", s.error ?: JSONObject.NULL)
            .put("errorCode", s.errorCode)
            .put("loadingSince", s.loadingSince)
        val tmp = File(ctx.filesDir, "state.json.tmp")
        tmp.writeText(o.toString())
        tmp.renameTo(file(ctx))
    }

    fun setLoading(ctx: Context, loading: Boolean) = synchronized(lock) {
        save(ctx, load(ctx).copy(loadingSince = if (loading) System.currentTimeMillis() else 0))
    }

    fun clear(ctx: Context) = synchronized(lock) { file(ctx).delete() }

    /** Netzwerkabruf (blockierend, nicht im UI-Thread aufrufen). */
    fun fetch(cfg: Config, today: LocalDate = LocalDate.now()): List<Lesson> {
        val client = UntisClient(cfg.server, cfg.school)
        client.login(cfg.user, cfg.password)
        try {
            var id = client.personId
            var type = client.personType
            if (cfg.className.isNotBlank()) {
                id = client.findClassId(cfg.className)
                type = 1
            }
            val list = try {
                client.upcoming(id, type, today)
            } catch (e: UntisException) {
                if (type != 1 && (e.code == -8509 || type != 5))
                    throw UntisException(e.code, e.message + " (Kontotyp $type: Bei Eltern-Konten bitte eine Klasse eintragen.)")
                throw e
            }
            val grid = try { client.timegrid() } catch (_: Exception) { emptyList() }
            return Timetable.applyTimegrid(list, grid)
        } finally {
            client.logout()
        }
    }

    /** Abruf + Speichern; liefert den neuen Zustand. */
    fun refresh(ctx: Context): State {
        val cfg = Settings.load(ctx)
        if (!cfg.isComplete) return State(cfg.cacheKey)
        val old = load(ctx, cfg)
        val new = try {
            val lessons = fetch(cfg)
            State(cfg.cacheKey, lessons, System.currentTimeMillis(), null, 0, 0)
        } catch (e: UntisException) {
            old.copy(error = e.message, errorCode = e.code, loadingSince = 0)
        } catch (e: Exception) {
            old.copy(error = e.message ?: e.javaClass.simpleName, errorCode = 0, loadingSince = 0)
        }
        // Wurden die Einstellungen währenddessen geändert, Ergebnis verwerfen.
        if (Settings.load(ctx).cacheKey == cfg.cacheKey) save(ctx, new)
        return new
    }
}
