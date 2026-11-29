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
import android.os.PersistableBundle
import java.time.LocalDateTime
import java.time.ZoneId

/** Lädt den Stundenplan im Hintergrund (JobScheduler) und zeichnet danach alle Widgets neu. */
class UpdateJobService : JobService() {
    override fun onStartJob(params: JobParameters): Boolean {
        val force = params.extras.getBoolean(EXTRA_FORCE, false)
        Thread {
            try {
                run(applicationContext, force)
            } finally {
                jobFinished(params, false)
            }
        }.start()
        return true
    }

    override fun onStopJob(params: JobParameters) = true   // abgebrochen → später erneut versuchen

    companion object {
        const val EXTRA_FORCE = "force"

        fun run(ctx: Context, force: Boolean) {
            val cfg = Settings.load(ctx)
            if (cfg.isComplete) {
                val state = Repository.load(ctx, cfg)
                if (force || !state.credentialsRejected) Repository.refresh(ctx)
            }
            WidgetRenderer.renderAll(ctx)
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
        scheduler.schedule(
            JobInfo.Builder(JOB_PERIODIC, service(ctx))
                .setPeriodic(interval)
                .setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY)
                .setPersisted(true)
                .build()
        )
    }

    /** Sofortiger Abruf, z. B. nach Tippen auf das Widget oder nach dem Speichern. */
    fun refreshNow(ctx: Context, force: Boolean) {
        if (!Settings.load(ctx).isComplete) return
        Repository.setLoading(ctx, true)
        val extras = PersistableBundle().apply { putBoolean(UpdateJobService.EXTRA_FORCE, force) }
        js(ctx)?.schedule(
            JobInfo.Builder(JOB_NOW, service(ctx))
                .setOverrideDeadline(0)
                .setExtras(extras)
                .build()
        )
    }

    /** Weckt das Widget zum nächsten Stundenwechsel (ohne Netzabruf, nur Neuzeichnen). */
    fun scheduleTick(ctx: Context, atMillis: Long) {
        val am = ctx.getSystemService(AlarmManager::class.java) ?: return
        am.set(AlarmManager.RTC, atMillis, tickIntent(ctx))
    }

    fun cancelAll(ctx: Context) {
        js(ctx)?.cancel(JOB_PERIODIC)
        js(ctx)?.cancel(JOB_NOW)
        ctx.getSystemService(AlarmManager::class.java)?.cancel(tickIntent(ctx))
    }

    private fun tickIntent(ctx: Context): PendingIntent =
        PendingIntent.getBroadcast(
            ctx, 1,
            Intent(ctx, TimetableWidget::class.java).setAction(TimetableWidget.ACTION_TICK),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )

    fun millis(t: LocalDateTime) = t.atZone(ZoneId.systemDefault()).toInstant().toEpochMilli()
}
