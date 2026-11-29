package de.stundenplanwidget.app

import android.app.PendingIntent
import android.appwidget.AppWidgetManager
import android.appwidget.AppWidgetProvider
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.net.Uri
import android.view.View
import android.widget.RemoteViews
import java.time.LocalDateTime
import java.time.format.DateTimeFormatter

class TimetableWidget : AppWidgetProvider() {
    override fun onUpdate(ctx: Context, mgr: AppWidgetManager, ids: IntArray) {
        WidgetRenderer.renderAll(ctx)
        Scheduler.ensurePeriodic(ctx)
        val state = Repository.load(ctx)
        val stale = System.currentTimeMillis() - state.fetchedAt > 10 * 60_000L
        if (stale && !state.isLoading && !state.credentialsRejected) Scheduler.refreshNow(ctx, false)
    }

    override fun onDisabled(ctx: Context) = Scheduler.cancelAll(ctx)

    override fun onReceive(ctx: Context, intent: Intent) {
        super.onReceive(ctx, intent)
        when (intent.action) {
            ACTION_REFRESH -> {
                Scheduler.refreshNow(ctx, true)
                WidgetRenderer.renderAll(ctx)
            }
            ACTION_TICK, Intent.ACTION_TIME_CHANGED, Intent.ACTION_TIMEZONE_CHANGED,
            Intent.ACTION_BOOT_COMPLETED, Intent.ACTION_MY_PACKAGE_REPLACED -> {
                WidgetRenderer.renderAll(ctx)
                if (intent.action != ACTION_TICK) Scheduler.ensurePeriodic(ctx)
            }
        }
    }

    companion object {
        const val ACTION_REFRESH = "de.stundenplanwidget.app.REFRESH"
        const val ACTION_TICK = "de.stundenplanwidget.app.TICK"
    }
}

object WidgetRenderer {
    private val timeFmt = DateTimeFormatter.ofPattern("HH:mm")
    private val dateTimeFmt = DateTimeFormatter.ofPattern("dd.MM. HH:mm")
    const val RED = 0xFFE5484D.toInt()
    const val ORANGE = 0xFFF08C00.toInt()
    const val PURPLE = 0xFF8E4EC6.toInt()
    const val BLUE = 0xFF3B82F6.toInt()

    fun renderAll(ctx: Context) {
        val mgr = AppWidgetManager.getInstance(ctx)
        val ids = mgr.getAppWidgetIds(ComponentName(ctx, TimetableWidget::class.java))
        if (ids.isEmpty()) return
        val cfg = Settings.load(ctx)
        val state = Repository.load(ctx, cfg)
        val now = LocalDateTime.now()
        val view = if (cfg.isComplete) Timetable.pickDay(state.lessons, now) else null

        for (id in ids) mgr.updateAppWidget(id, build(ctx, id, cfg, state, view, now))
        mgr.notifyAppWidgetViewDataChanged(ids, R.id.list)
        if (cfg.isComplete) Scheduler.scheduleTick(ctx, Scheduler.millis(Timetable.nextChange(state.lessons, now)) + 20_000)
    }

    private fun build(ctx: Context, id: Int, cfg: Config, state: State, view: DayView?, now: LocalDateTime): RemoteViews {
        val rv = RemoteViews(ctx.packageName, R.layout.widget)
        val title = when {
            !cfg.isComplete -> "Stundenplan"
            view != null -> view.title
            else -> "Stundenplan"
        }
        rv.setTextViewText(R.id.title, title)
        rv.setTextViewText(R.id.date, view?.dateText ?: "")

        val svc = Intent(ctx, LessonListService::class.java)
            .putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, id)
        svc.data = Uri.parse(svc.toUri(Intent.URI_INTENT_SCHEME))
        @Suppress("DEPRECATION")
        rv.setRemoteAdapter(R.id.list, svc)
        rv.setEmptyView(R.id.list, R.id.empty)

        val empty = when {
            !cfg.isComplete -> "Tippen, um Schule und Zugangsdaten einzurichten."
            view != null -> ""
            state.fetchedAt > 0 -> "Keine Stunden in den nächsten zwei Wochen."
            state.isLoading -> "Lade Stundenplan …"
            state.error != null -> "Keine Daten."
            else -> "Tippen zum Laden."
        }
        rv.setTextViewText(R.id.empty, empty)

        val status = when {
            state.isLoading -> "Aktualisiere …"
            state.fetchedAt > 0 -> {
                val t = java.time.Instant.ofEpochMilli(state.fetchedAt).atZone(java.time.ZoneId.systemDefault()).toLocalDateTime()
                "Stand " + if (t.toLocalDate() == now.toLocalDate()) t.format(timeFmt) else t.format(dateTimeFmt)
            }
            else -> ""
        }
        rv.setTextViewText(R.id.status, status)
        if (state.error != null && !state.isLoading) {
            rv.setTextViewText(R.id.error, "⚠ " + state.error)
            rv.setViewVisibility(R.id.error, View.VISIBLE)
        } else {
            rv.setViewVisibility(R.id.error, View.GONE)
        }

        val refresh = PendingIntent.getBroadcast(
            ctx, 0, Intent(ctx, TimetableWidget::class.java).setAction(TimetableWidget.ACTION_REFRESH),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )
        val settings = PendingIntent.getActivity(
            ctx, 0, Intent(ctx, SettingsActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )
        // Listeneinträge öffnen die Untis-App bzw. WebUntis im Browser (MUTABLE wegen fillInIntent).
        val open = PendingIntent.getActivity(
            ctx, 1, Intent(ctx, OpenUntisActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_MUTABLE,
        )
        rv.setOnClickPendingIntent(R.id.header, refresh)
        rv.setOnClickPendingIntent(R.id.refresh, refresh)
        rv.setOnClickPendingIntent(R.id.settings, settings)
        rv.setOnClickPendingIntent(R.id.empty, if (cfg.isComplete) refresh else settings)
        rv.setOnClickPendingIntent(R.id.error, settings)
        rv.setPendingIntentTemplate(R.id.list, open)
        return rv
    }
}
