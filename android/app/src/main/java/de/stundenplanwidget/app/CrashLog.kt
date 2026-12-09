package de.stundenplanwidget.app

import android.content.Context
import android.os.Build
import android.util.Log
import de.stundenplanwidget.app.core.ErrorReport
import de.stundenplanwidget.app.core.Texte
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
                append(if (fatal) Texte.berichtAbsturz else Texte.berichtFehlerAbgefangen).append(" – ").append(where).append('\n')
                append(Texte.berichtZeit(LocalDateTime.now().withNano(0).toString())).append('\n')
                append(Texte.berichtApp(DebugInfo.appVersion(ctx))).append('\n')
                append(Texte.berichtAndroid(DebugInfo.androidVersion())).append('\n')
                append(Texte.berichtGeraet("${Build.MANUFACTURER} ${Build.MODEL}")).append("\n\n")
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
