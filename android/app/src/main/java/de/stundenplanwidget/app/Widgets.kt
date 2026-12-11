package de.stundenplanwidget.app

import android.appwidget.AppWidgetManager
import android.appwidget.AppWidgetProvider
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import de.stundenplanwidget.app.core.Present
import de.stundenplanwidget.app.core.Rules
import de.stundenplanwidget.app.core.WidgetKind
import de.stundenplanwidget.app.core.WidgetSpec

/**
 * Gemeinsame Logik der neun Widget-Arten. Jede Art braucht eine eigene Provider-Klasse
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
        const val EXTRA_DELTA = "delta"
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
class NextWidget : BaseWidget() { override val kind get() = WidgetKind.NEXT }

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
        WidgetKind.NEXT -> NextWidget::class.java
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

/**
 * Einstellungen je Widget (Kind, Position beim Wechseln, gewählte Bereiche, kompakt, überfällige Hausübungen,
 * entschuldigte bzw. gelesene ausblenden) – in SharedPreferences "widgets".
 */
object WidgetPrefs {
    private fun prefs(ctx: Context) = ctx.getSharedPreferences("widgets", Context.MODE_PRIVATE)

    fun load(ctx: Context, id: Int): WidgetSpec {
        val p = prefs(ctx)
        return WidgetSpec(
            kid = p.getString("$id.kid", null) ?: WidgetSpec.ALL,
            index = p.getInt("$id.index", 0),
            sections = p.getString("$id.sections", null).orEmpty().split(',').filter { it.isNotEmpty() },
            // fehlt der Wert (neues Widget): die Vorgabe der Art (Sammelwidget kompakt, sonst ausführlich)
            compact = WidgetSpec.compactFor(Widgets.kindOf(ctx, id), if (p.contains("$id.compact")) p.getBoolean("$id.compact", false) else null),
            overdue = p.getBoolean("$id.overdue", false),   // fehlt in älteren Einstellungen: ohne Überfällige
            // fehlen in älteren Einstellungen: die Vorgabe (7 bzw. 14 Tage)
            hideExcused = Rules.hideDays(p.getInt("$id.hideExcused", Rules.HIDE_EXCUSED_DAYS), Rules.HIDE_EXCUSED_DAYS),
            hideRead = Rules.hideDays(p.getInt("$id.hideRead", Rules.HIDE_READ_DAYS), Rules.HIDE_READ_DAYS),
        )
    }

    fun save(ctx: Context, id: Int, spec: WidgetSpec) {
        prefs(ctx).edit().putString("$id.kid", spec.kid).putInt("$id.index", spec.index)
            .putString("$id.sections", spec.sections.joinToString(",")).putBoolean("$id.compact", spec.compact)
            .putBoolean("$id.overdue", spec.overdue)
            .putInt("$id.hideExcused", spec.hideExcused).putInt("$id.hideRead", spec.hideRead).commit()
    }

    fun delete(ctx: Context, ids: IntArray) {
        val e = prefs(ctx).edit()
        for (id in ids) WidgetRenderer.forget(id)
        for (id in ids) {
            e.remove("$id.kid").remove("$id.index").remove("$id.sections").remove("$id.compact").remove("$id.overdue")
                .remove("$id.hideExcused").remove("$id.hideRead")
            // Schlüssel früherer Versionen: werden nicht mehr gelesen, aber aufgeräumt
            for (old in listOf("section", "tabs", "layout")) e.remove("$id.$old")
        }
        e.commit()
    }
}
