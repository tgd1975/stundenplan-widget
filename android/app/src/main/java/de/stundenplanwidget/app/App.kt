package de.stundenplanwidget.app

import android.app.Application
import android.content.pm.ApplicationInfo
import de.stundenplanwidget.app.core.ErrorReport
import de.stundenplanwidget.app.core.Http

/** Hält unerwartete Abstürze fest, bevor Android die App beendet. */
class StundenplanApp : Application() {
    override fun onCreate() {
        super.onCreate()
        // SI-5: unverschlüsselt zum Mock-Server nur im Debug-Build, nie in der Release-APK.
        Http.allowLocalHttp = applicationInfo.flags and ApplicationInfo.FLAG_DEBUGGABLE != 0
        val previous = Thread.getDefaultUncaughtExceptionHandler()
        Thread.setDefaultUncaughtExceptionHandler { t, e ->
            CrashLog.record(this, "Thread „${t.name}“", e, fatal = true)
            // Android schreibt die Ausnahme, die es hier bekommt, in Logcat und an DropBox: nur Typ und Stapel, nie die Meldung (SI-7).
            // Die Zeile „FATAL EXCEPTION“ mit der echten Meldung schreibt das System selbst, bevor dieser Handler läuft.
            previous?.uncaughtException(t, ErrorReport.sanitized(e))
        }
    }
}
