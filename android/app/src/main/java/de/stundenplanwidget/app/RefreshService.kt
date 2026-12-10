package de.stundenplanwidget.app

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.os.Build
import android.os.IBinder
import de.stundenplanwidget.app.core.Texte

/**
 * Manueller Abruf („Aktualisieren“ am Widget, „Jetzt aktualisieren“ in den Einstellungen) im kurzen
 * Vordergrunddienst: Android sperrt einer App im Hintergrund (Doze, App-Standby, Datensparmodus) sonst das
 * Netz, und schon die Namensauflösung scheitert (UnknownHostException). Die Arbeit ist dieselbe wie im
 * [UpdateJobService] ([UpdateJobService.run]); der Dienst beendet sich gleich danach.
 *
 * Ab Android 14 Typ „shortService“ (keine Zusatzberechtigung, höchstens etwa 3 Minuten), davor „dataSync“.
 * Lässt das System den Start nicht zu, plant [Scheduler.fallbackNow] einen Job mit Netz-Bedingung.
 */
class RefreshService : Service() {
    private val lock = Any()
    private var running = false   // nur unter [lock]
    private var lastStartId = 0   // nur unter [lock]
    @Volatile private var stopped = false

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        synchronized(lock) { lastStartId = startId }
        val foreground = try {
            goForeground()
            true
        } catch (e: RuntimeException) {   // z. B. ForegroundServiceStartNotAllowedException (Akku „Eingeschränkt“)
            CrashLog.record(this, "Vordergrunddienst starten", e, fatal = false)
            false
        }
        if (!foreground) {
            Scheduler.fallbackNow(this)
            stopSelf(startId)
            return START_NOT_STICKY
        }
        // Unter einer Sperre mit dem Ende des Threads: Ein Tipp während des Laufs wird ignoriert, aber seine
        // startId zählt für stopSelf (der Lauf deckt ihn ab); ein Tipp nach dem Ende startet einen neuen Thread, den
        // das veraltete stopSelf des alten nicht mehr trifft (die startId ist älter als die neue).
        synchronized(lock) {
            if (!running) {
                running = true
                stopped = false
                Thread {
                    try {
                        CrashLog.guard(applicationContext, "Manueller Abruf") {
                            UpdateJobService.run(applicationContext, UpdateJobService.MODE_FORCE) { stopped }
                        }
                    } finally {
                        synchronized(lock) {
                            running = false
                            stopSelf(lastStartId)
                        }
                    }
                }.start()
            }
        }
        return START_NOT_STICKY
    }

    /** Zeitgrenze des Typs „shortService“ (ab Android 14): sauber beenden, sonst beendet das System die App. */
    override fun onTimeout(startId: Int) = timeout()

    override fun onTimeout(startId: Int, fgsType: Int) = timeout()

    private fun timeout() {
        stopped = true
        stopSelf()
    }

    private fun goForeground() {
        val nm = getSystemService(NotificationManager::class.java)
        nm.createNotificationChannel(
            NotificationChannel(CHANNEL, Texte.einstNeuLadenMinuten, NotificationManager.IMPORTANCE_LOW)
        )
        val n = Notification.Builder(this, CHANNEL)
            .setSmallIcon(R.drawable.ic_refresh)
            .setContentTitle(Texte.statusAktualisiere)
            .setOngoing(true)
            .build()
        when {
            Build.VERSION.SDK_INT >= 34 -> startForeground(ID, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_SHORT_SERVICE)
            Build.VERSION.SDK_INT >= 29 -> startForeground(ID, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC)
            else -> startForeground(ID, n)
        }
    }

    companion object {
        private const val CHANNEL = "abruf"
        private const val ID = 1

        /** Startet den Dienst; false, wenn das System es nicht erlaubt. */
        fun start(ctx: Context): Boolean = try {
            ctx.startForegroundService(Intent(ctx, RefreshService::class.java))
            true
        } catch (e: RuntimeException) {
            CrashLog.record(ctx, "Vordergrunddienst starten", e, fatal = false)
            false
        }
    }
}
