package de.stundenplanwidget.app

import android.content.Context
import android.os.Build
import de.stundenplanwidget.app.core.Links
import de.stundenplanwidget.app.core.Texte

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

    /** Für die Vorlage „Auf meinem Gerät geprüft“: „Android 15“. */
    fun systemShort(): String = Texte.einstDebugAndroid(Build.VERSION.RELEASE)

    /** Hersteller und Modell, z. B. „Google Pixel 7“; fehlt etwas, bleibt es leer. */
    fun deviceModel(): String = Links.geraetModell(Build.MANUFACTURER, Build.MODEL)

    /** Wie geraet_link_hier() unter Linux: eine nicht lesbare Version („?“) bleibt leer. */
    fun geraetLink(ctx: Context): String =
        Links.geraetLink(Links.PLATTFORM, deviceModel(), systemShort(), appVersion(ctx).takeIf { it.firstOrNull()?.isDigit() == true }.orEmpty())

    fun text(app: String, android: String): String = Texte.einstDebugStundenplan(app) + "\n" + Texte.einstDebugAndroid(android)
}
