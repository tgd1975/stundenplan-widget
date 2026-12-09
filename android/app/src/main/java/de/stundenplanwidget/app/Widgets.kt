package de.stundenplanwidget.app

import android.appwidget.AppWidgetManager
import android.appwidget.AppWidgetProvider
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import de.stundenplanwidget.app.core.Present
import de.stundenplanwidget.app.core.Section
import de.stundenplanwidget.app.core.WidgetKind
import de.stundenplanwidget.app.core.WidgetSpec

/**
 * Gemeinsame Logik der acht Widget-Arten. Jede Art braucht eine eigene Provider-Klasse
 * (eigener Eintrag in der Widget-Auswahl); TimetableWidget behält den Namen aus Version 1,
 * damit bereits platzierte Widgets weiterlaufen.
 */
abstract class BaseWidget : AppWidgetProvider() {
    abstract val kind: WidgetKind

    override fun onUpdate(ctx: Context, mgr: AppWidgetManager, ids: IntArray) {
        WidgetRenderer.renderAll(ctx)
        Scheduler.ensurePeriodic(ctx)
        Scheduler.refreshIfStale(ctx)
    }

    override fun onDeleted(ctx: Context, ids: IntArray) = WidgetPrefs.delete(ctx, ids)

    /** Größe geändert: neu zeichnen (Titelgröße hängt von der Breite ab). */
    override fun onAppWidgetOptionsChanged(ctx: Context, mgr: AppWidgetManager, id: Int, options: android.os.Bundle) =
        WidgetRenderer.renderOne(ctx, id, kind)

    override fun onDisabled(ctx: Context) {
        // letztes Widget dieser Art entfernt – Hintergrundabruf nur stoppen, wenn gar keins mehr da ist
        if (!Widgets.anyPlaced(ctx)) Scheduler.cancelAll(ctx)
    }

    /**
     * Die Arbeit läuft nicht im Hauptthread (goAsync): nach dem Ende des Prozesses liest das Zeichnen alle
     * Zwischenspeicher von der Platte (RFB-23).
     */
    override fun onReceive(ctx: Context, intent: Intent) {
        val pending = goAsync()
        val work = { CrashLog.guard(ctx, "Widget ${kind.name}: ${intent.action}") { handle(ctx, intent) } }
        if (pending == null) { work(); return }
        Thread {
            try { work() } finally { pending.finish() }
        }.start()
    }

    private fun handle(ctx: Context, intent: Intent) {
        super.onReceive(ctx, intent)
        val id = intent.getIntExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, AppWidgetManager.INVALID_APPWIDGET_ID)
        when (intent.action) {
            ACTION_REFRESH -> {
                Scheduler.refreshNow(ctx, true)
                WidgetRenderer.renderAll(ctx)
            }
            ACTION_CHILD -> if (id != AppWidgetManager.INVALID_APPWIDGET_ID) {
                Widgets.switchChild(ctx, id, kind, intent.getIntExtra(EXTRA_DELTA, 1))
            }
            ACTION_SECTION -> if (id != AppWidgetManager.INVALID_APPWIDGET_ID) {
                val section = intent.getStringExtra(EXTRA_SECTION).orEmpty()
                if (Section.of(section) in WidgetPrefs.load(ctx, id).shownTabs) {
                    WidgetPrefs.save(ctx, id, WidgetPrefs.load(ctx, id).copy(section = section))
                    WidgetRenderer.renderOne(ctx, id, kind)
                }
            }
            ACTION_TICK, Intent.ACTION_TIME_CHANGED, Intent.ACTION_TIMEZONE_CHANGED,
            Intent.ACTION_BOOT_COMPLETED, Intent.ACTION_MY_PACKAGE_REPLACED -> {
                WidgetRenderer.renderAll(ctx)
                if (intent.action != ACTION_TICK) {
                    Scheduler.ensurePeriodic(ctx)
                    Scheduler.refreshIfStale(ctx)
                }
            }
        }
    }

    companion object {
        const val ACTION_REFRESH = "de.stundenplanwidget.app.REFRESH"
        const val ACTION_TICK = "de.stundenplanwidget.app.TICK"
        const val ACTION_CHILD = "de.stundenplanwidget.app.CHILD"
        const val ACTION_SECTION = "de.stundenplanwidget.app.SECTION"
        const val EXTRA_DELTA = "delta"
        const val EXTRA_SECTION = "section"
    }
}

class TimetableWidget : BaseWidget() { override val kind get() = WidgetKind.TIMETABLE }
class HomeworkWidget : BaseWidget() { override val kind get() = WidgetKind.HOMEWORK }
class ExamsWidget : BaseWidget() { override val kind get() = WidgetKind.EXAMS }
class ClassregWidget : BaseWidget() { override val kind get() = WidgetKind.CLASSREG }
class AbsencesWidget : BaseWidget() { override val kind get() = WidgetKind.ABSENCES }
class MessagesWidget : BaseWidget() { override val kind get() = WidgetKind.MESSAGES }
class CombinedWidget : BaseWidget() { override val kind get() = WidgetKind.COMBINED }
class OverviewWidget : BaseWidget() { override val kind get() = WidgetKind.OVERVIEW }

object Widgets {
    fun provider(kind: WidgetKind): Class<out BaseWidget> = when (kind) {
        WidgetKind.TIMETABLE -> TimetableWidget::class.java
        WidgetKind.HOMEWORK -> HomeworkWidget::class.java
        WidgetKind.EXAMS -> ExamsWidget::class.java
        WidgetKind.CLASSREG -> ClassregWidget::class.java
        WidgetKind.ABSENCES -> AbsencesWidget::class.java
        WidgetKind.MESSAGES -> MessagesWidget::class.java
        WidgetKind.COMBINED -> CombinedWidget::class.java
        WidgetKind.OVERVIEW -> OverviewWidget::class.java
    }

    fun ids(ctx: Context, kind: WidgetKind): IntArray =
        AppWidgetManager.getInstance(ctx).getAppWidgetIds(ComponentName(ctx, provider(kind))) ?: IntArray(0)

    fun anyPlaced(ctx: Context) = WidgetKind.values().any { ids(ctx, it).isNotEmpty() }

    /** Art eines platzierten Widgets (über seinen Provider). */
    fun kindOf(ctx: Context, id: Int): WidgetKind? {
        val cls = AppWidgetManager.getInstance(ctx).getAppWidgetInfo(id)?.provider?.className ?: return null
        return WidgetKind.values().firstOrNull { provider(it).name == cls }
    }

    /** ◀ ▶ bzw. Tippen auf den Namen: nächstes/voriges Kind ("alle"-Modus). */
    fun switchChild(ctx: Context, id: Int, kind: WidgetKind, delta: Int) {
        val spec = WidgetPrefs.load(ctx, id)
        val cfg = Settings.load(ctx)
        val n = Present.selectKids(Present.allKids(Repository.views(ctx, cfg), cfg.aliases), spec.kid).size
        if (n > 1) {
            WidgetPrefs.save(ctx, id, spec.copy(index = Math.floorMod(spec.index + delta, n)))
            WidgetRenderer.renderOne(ctx, id, kind)
        }
    }
}

/** Einstellungen je Widget (Kind, Position beim Wechseln, Reiter, gewählte Bereiche, Darstellung, kompakt, überfällige Hausübungen) – in SharedPreferences "widgets". */
object WidgetPrefs {
    private fun prefs(ctx: Context) = ctx.getSharedPreferences("widgets", Context.MODE_PRIVATE)

    fun load(ctx: Context, id: Int): WidgetSpec {
        val p = prefs(ctx)
        return WidgetSpec(
            kid = p.getString("$id.kid", null) ?: WidgetSpec.ALL,
            index = p.getInt("$id.index", 0),
            section = p.getString("$id.section", null) ?: Section.TIMETABLE.key,
            tabs = p.getString("$id.tabs", null).orEmpty().split(',').filter { it.isNotEmpty() },
            layout = p.getString("$id.layout", null) ?: WidgetSpec.LIST,   // fehlt in älteren Einstellungen: Liste
            compact = p.getBoolean("$id.compact", false),   // fehlt in älteren Einstellungen: ausführlich
            overdue = p.getBoolean("$id.overdue", false),   // fehlt in älteren Einstellungen: ohne Überfällige
        )
    }

    /** Ist das Widget schon eingerichtet (einmal gespeichert)? Ein neues bekommt bei genau einem Kind dieses fest. */
    fun isConfigured(ctx: Context, id: Int) = prefs(ctx).contains("$id.kid")

    fun save(ctx: Context, id: Int, spec: WidgetSpec) {
        prefs(ctx).edit().putString("$id.kid", spec.kid).putInt("$id.index", spec.index)
            .putString("$id.section", spec.section).putString("$id.tabs", spec.tabs.joinToString(","))
            .putString("$id.layout", spec.layout).putBoolean("$id.compact", spec.compact)
            .putBoolean("$id.overdue", spec.overdue).commit()
    }

    fun delete(ctx: Context, ids: IntArray) {
        val e = prefs(ctx).edit()
        for (id in ids) WidgetRenderer.forget(id)
        for (id in ids) e.remove("$id.kid").remove("$id.index").remove("$id.section").remove("$id.tabs").remove("$id.layout")
            .remove("$id.compact").remove("$id.overdue")
        e.commit()
    }
}
