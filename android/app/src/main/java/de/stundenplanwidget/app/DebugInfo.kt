package de.stundenplanwidget.app

import android.content.Context
import android.os.Build

/**
 * Versionsangaben für Fehlermeldungen (Info-Seite und Absturzbericht): nur Versionen,
 * keine Namen, Schulen oder Zugänge (SI-7).
 */
object DebugInfo {
    fun appVersion(ctx: Context): String =
        runCatching { ctx.packageManager.getPackageInfo(ctx.packageName, 0).versionName }.getOrNull() ?: "?"

    fun androidVersion(): String = "${Build.VERSION.RELEASE} (API ${Build.VERSION.SDK_INT})"

    /** Wie debug_info() unter Linux: eine Zeile je Angabe. */
    fun text(ctx: Context): String = text(appVersion(ctx), androidVersion())

    fun text(app: String, android: String): String = "Stundenplan-Widget $app\nAndroid $android"
}
