package de.stundenplanwidget.app

import android.app.AlarmManager
import android.app.PendingIntent
import android.app.job.JobInfo
import android.app.job.JobParameters
import android.app.job.JobScheduler
import android.app.job.JobService
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.net.ConnectivityManager
import android.os.Build
import android.os.PersistableBundle
import java.time.LocalDateTime
import java.time.ZoneId

/**
 * Lädt die Daten aller Zugänge im Hintergrund (JobScheduler) – seriell, eine Sitzung pro Zugang –
 * und zeichnet danach alle Widgets neu.
 */
class UpdateJobService : JobService() {
    /** Jobs (JOB_PERIODIC, JOB_NOW), die das System beendet hat: ihr Arbeitsthread hört vor dem nächsten Zugang auf (RFB-23). */
    private val stopped: MutableSet<Int> = java.util.concurrent.ConcurrentHashMap.newKeySet()

    override fun onStartJob(params: JobParameters): Boolean {
        val mode = params.extras.getInt(EXTRA_MODE, MODE_PERIODIC)
        val id = params.jobId
        stopped.remove(id)
        Thread {
            try {
                CrashLog.guard(applicationContext, "Hintergrundabruf") { run(applicationContext, mode) { id in stopped } }
            } finally {
                if (id !in stopped) jobFinished(params, false)   // nach dem Abbruch gilt der Job dem System schon als beendet
            }
        }.start()
        return true
    }

    override fun onStopJob(params: JobParameters): Boolean {
        stopped.add(params.jobId)
        return true   // abgebrochen → später erneut versuchen
    }

    companion object {
        const val EXTRA_MODE = "mode"
        const val MODE_PERIODIC = 0   // regelmäßig: alles, was älter als 5 min ist
        const val MODE_STALE = 1      // bei Bedarf: alles, was älter als 10 min ist (oder noch nie geladen)
        const val MODE_FORCE = 2      // manuell: alle Zugänge, auch nach falschem Passwort

        fun minAge(mode: Int) = if (mode == MODE_STALE) 10 * 60_000L else 5 * 60_000L

        /** [cancelled]: wird vor jedem Zugang gefragt; ein Zugang, der schon läuft, wird zu Ende geholt. */
        fun run(ctx: Context, mode: Int, cancelled: () -> Boolean = { false }) {
            try {
                val cfg = Settings.load(ctx)
                for (acc in cfg.complete) {
                    if (cancelled()) break
                    // Eine Sperre je Zugang, geteilt mit „Verbindung testen“ und der Diagnose (RFB-7). Erst unter der
                    // Sperre prüfen: hat ein anderer Lauf den Zugang gerade geladen, entfällt der zweite Abruf.
                    val refreshed = SessionLock.exclusive(acc) {
                        if (!Repository.due(ctx, acc, minAge(mode), mode == MODE_FORCE)) return@exclusive false
                        Repository.refresh(ctx, acc)
                        true
                    }
                    if (refreshed) WidgetRenderer.renderAll(ctx)
                }
            } finally {
                Repository.setLoading(ctx, false)
                WidgetRenderer.renderAll(ctx)
            }
        }
    }
}

object Scheduler {
    private const val JOB_PERIODIC = 1
    private const val JOB_NOW = 2

    private fun js(ctx: Context) = ctx.getSystemService(JobScheduler::class.java)
    private fun service(ctx: Context) = ComponentName(ctx, UpdateJobService::class.java)

    /** Regelmäßiger Abruf (mindestens alle 15 min, nur mit Netz, übersteht Neustarts). */
    fun ensurePeriodic(ctx: Context) {
        val cfg = Settings.load(ctx)
        val scheduler = js(ctx) ?: return
        if (!cfg.isComplete) { scheduler.cancel(JOB_PERIODIC); return }
        val interval = maxOf(15, cfg.refreshMinutes) * 60_000L
        if (scheduler.getPendingJob(JOB_PERIODIC)?.intervalMillis == interval) return
        schedule(ctx, scheduler, JobInfo.Builder(JOB_PERIODIC, service(ctx))
            .setPeriodic(interval)
            .setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY)
            .setPersisted(true)
            .build())
    }

    /**
     * Job einplanen, ohne dass ein Fehler des Systemdienstes (z. B. fehlende Berechtigung auf neueren
     * Android-Versionen) die App beendet: protokollieren, die App läuft ohne Hintergrundabruf weiter.
     */
    private fun schedule(ctx: Context, scheduler: JobScheduler, job: JobInfo): Boolean = try {
        scheduler.schedule(job) == JobScheduler.RESULT_SUCCESS
    } catch (e: RuntimeException) {
        CrashLog.record(ctx, "Job ${job.id} einplanen", e, fatal = false)
        false
    }

    /**
     * Sofortiger Abruf: force = manuell (alle Zugänge, im Vordergrunddienst, damit das System das Netz
     * nicht sperrt), sonst nur veraltete (Job, der auf Netz wartet).
     */
    fun refreshNow(ctx: Context, force: Boolean) {
        if (!Settings.load(ctx).isComplete) return
        if (force) {
            Repository.setLoading(ctx, true)
            if (!RefreshService.start(ctx)) fallbackNow(ctx)
            return
        }
        val scheduler = js(ctx) ?: return
        // einen wartenden manuellen Abruf (Rückfall-Job) nicht abschwächen
        val pending = pendingMode(scheduler)
        // Wartet der Job auf Netz, zeigt das Widget kein „Aktualisiere …“ (es bliebe bis zur Zeitgrenze stehen).
        if (hasNetwork(ctx)) Repository.setLoading(ctx, true)
        if (!scheduleNow(ctx, scheduler, mergedMode(UpdateJobService.MODE_STALE, pending))) Repository.setLoading(ctx, false)
    }

    /**
     * Rückfall des manuellen Abrufs, wenn der Vordergrunddienst nicht starten darf: Job mit Netz-Bedingung,
     * ohne Frist, ab Android 12 beschleunigt (ohne, falls das System es ablehnt).
     */
    fun fallbackNow(ctx: Context) {
        val scheduler = js(ctx)
        // Ohne Netz wartet der Job; „Aktualisiere …“ bliebe sonst bis zur Zeitgrenze stehen (wie beim automatischen Abruf).
        if (scheduler == null || !scheduleNow(ctx, scheduler, UpdateJobService.MODE_FORCE) || !hasNetwork(ctx)) Repository.setLoading(ctx, false)
    }

    private fun pendingMode(scheduler: JobScheduler): Int? =
        scheduler.getPendingJob(JOB_NOW)?.extras?.getInt(UpdateJobService.EXTRA_MODE, UpdateJobService.MODE_STALE)

    private fun hasNetwork(ctx: Context): Boolean =
        ctx.getSystemService(ConnectivityManager::class.java)?.activeNetwork != null

    /** JOB_NOW mit Netz-Bedingung, ohne Frist; ein manueller Abruf ab Android 12 beschleunigt ([expedited]). */
    internal fun nowJob(ctx: Context, mode: Int, expedited: Boolean): JobInfo {
        val extras = PersistableBundle().apply { putInt(UpdateJobService.EXTRA_MODE, mode) }
        return JobInfo.Builder(JOB_NOW, service(ctx))
            .setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY)
            .setExtras(extras)
            .apply { if (expedited && Build.VERSION.SDK_INT >= 31) setExpedited(true) }
            .build()
    }

    /** Ein wartender manueller Abruf wird nie abgeschwächt: der stärkere Modus gewinnt. */
    internal fun mergedMode(mode: Int, pending: Int?) = maxOf(mode, pending ?: 0)

    private fun scheduleNow(ctx: Context, scheduler: JobScheduler, mode: Int): Boolean {
        val expedited = mode == UpdateJobService.MODE_FORCE && Build.VERSION.SDK_INT >= 31
        return (expedited && schedule(ctx, scheduler, nowJob(ctx, mode, true))) || schedule(ctx, scheduler, nowJob(ctx, mode, false))
    }

    /** Lädt nur, wenn ein Zugang veraltet ist (z. B. beim Hinzufügen eines Widgets, nach dem Neustart). */
    fun refreshIfStale(ctx: Context) {
        val cfg = Settings.load(ctx)
        if (Repository.isLoading(ctx)) return
        val stale = cfg.complete.any { Repository.due(ctx, it, UpdateJobService.minAge(UpdateJobService.MODE_STALE)) }
        if (stale) refreshNow(ctx, false)
    }

    /**
     * Weckt die Widgets zum nächsten Stundenwechsel bzw. Tageswechsel (ohne Netzabruf, nur Neuzeichnen). Ein Wecker ohne Recht auf
     * exakte Wecker (kein SCHEDULE_EXACT_ALARM): [AlarmManager.setWindow] mit kurzem Fenster – das System darf ihn in dem Fenster
     * bündeln, nicht beliebig später auslösen wie bei set. Ohne Netz läuft „Nächste Stunde“ so aus dem Zwischenspeicher weiter.
     */
    fun scheduleTick(ctx: Context, atMillis: Long) {
        val am = ctx.getSystemService(AlarmManager::class.java) ?: return
        am.setWindow(AlarmManager.RTC, atMillis, TICK_WINDOW_MS, tickIntent(ctx))
    }

    private const val TICK_WINDOW_MS = 60_000L

    fun cancelAll(ctx: Context) {
        js(ctx)?.cancel(JOB_PERIODIC)
        js(ctx)?.cancel(JOB_NOW)
        ctx.getSystemService(AlarmManager::class.java)?.cancel(tickIntent(ctx))
    }

    private fun tickIntent(ctx: Context): PendingIntent =
        PendingIntent.getBroadcast(
            ctx, 1,
            Intent(ctx, TimetableWidget::class.java).setAction(BaseWidget.ACTION_TICK),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )

    fun millis(t: LocalDateTime) = t.atZone(ZoneId.systemDefault()).toInstant().toEpochMilli()
}
