package de.stundenplanwidget.app

import android.app.Application
import android.content.Context
import android.content.pm.ApplicationInfo
import android.os.Build
import android.util.Log
import de.stundenplanwidget.app.core.ErrorReport
import de.stundenplanwidget.app.core.Untis
import java.io.File
import java.time.LocalDateTime

/**
 * Fehlerprotokoll für die Fehlersuche auf echten Geräten: Abstürze und abgefangene Fehler im
 * Hintergrund landen in filesDir/crash.txt und werden beim nächsten Öffnen der App angezeigt
 * (CrashActivity), damit man sie kopieren oder teilen kann. Enthält keine Zugangsdaten und keine Meldungen von
 * Ausnahmen (SI-7): nur Typ und Aufrufe, siehe [ErrorReport]; [where] ist ein fester Text ohne Benutzer oder Schule.
 */
object CrashLog {
    private const val MAX_CHARS = 32_000
    private fun file(ctx: Context) = File(ctx.filesDir, "crash.txt")

    fun exists(ctx: Context) = file(ctx).exists()
    fun read(ctx: Context): String = runCatching { file(ctx).readText() }.getOrDefault("")
    fun clear(ctx: Context) { file(ctx).delete() }

    fun record(ctx: Context, where: String, e: Throwable, fatal: Boolean) {
        try {
            val entry = buildString {
                append(if (fatal) "Absturz" else "Fehler (abgefangen)").append(" – ").append(where).append('\n')
                append("Zeit: ").append(LocalDateTime.now().withNano(0)).append('\n')
                append("App: ").append(DebugInfo.appVersion(ctx)).append('\n')
                append("Android: ").append(DebugInfo.androidVersion()).append('\n')
                append("Gerät: ").append(Build.MANUFACTURER).append(' ').append(Build.MODEL).append("\n\n")
                append(ErrorReport.describe(e))
            }
            val f = file(ctx)
            val old = if (f.exists()) f.readText() else ""
            f.writeText((if (old.isEmpty()) entry else "$entry\n\n────────────\n\n$old").take(MAX_CHARS))
            Log.e("StundenplanWidget", "$where: ${e.javaClass.name}")   // kein Throwable: Logcat würde seine Meldung ausgeben
        } catch (_: Throwable) {
        }
    }

    /** Führt [block] aus; Fehler – auch Errors – werden protokolliert, statt die App zu beenden. */
    inline fun guard(ctx: Context, where: String, block: () -> Unit) {
        try {
            block()
        } catch (e: Throwable) {
            record(ctx, where, e, fatal = false)
        }
    }

    /** Hintergrund-Thread, dessen Fehler protokolliert werden. */
    fun thread(ctx: Context, where: String, block: () -> Unit) {
        val app = ctx.applicationContext
        Thread { guard(app, where, block) }.start()
    }
}

/** Hält unerwartete Abstürze fest, bevor Android die App beendet. */
class StundenplanApp : Application() {
    override fun onCreate() {
        super.onCreate()
        // SI-5: unverschlüsselt zum Mock-Server nur im Debug-Build, nie in der Release-APK.
        Untis.allowLocalHttp = applicationInfo.flags and ApplicationInfo.FLAG_DEBUGGABLE != 0
        val previous = Thread.getDefaultUncaughtExceptionHandler()
        Thread.setDefaultUncaughtExceptionHandler { t, e ->
            CrashLog.record(this, "Thread „${t.name}“", e, fatal = true)
            // Android schreibt die Ausnahme, die es hier bekommt, in Logcat und an DropBox: nur Typ und Stapel, nie die Meldung (SI-7).
            // Die Zeile „FATAL EXCEPTION“ mit der echten Meldung schreibt das System selbst, bevor dieser Handler läuft.
            previous?.uncaughtException(t, ErrorReport.sanitized(e))
        }
    }
}
