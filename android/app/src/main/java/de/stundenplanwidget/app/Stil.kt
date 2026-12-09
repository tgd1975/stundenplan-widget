package de.stundenplanwidget.app

import android.content.Context
import android.content.res.Configuration
import android.os.Build
import android.text.SpannableString
import android.text.Spanned
import android.text.style.RelativeSizeSpan
import android.widget.RemoteViews
import de.stundenplanwidget.app.core.Accent

/** Farben und Formen der Gestaltung (docs/gestaltung/README.md) als Ressourcen. */
object Stil {
    /**
     * Faktor auf die Schriftgröße des Zeilensymbols (★ ✉ ☐ ✎ vor dem Titel, 14 sp): die Systemschrift zeichnet sie unterschiedlich
     * groß, so wirken sie gleich groß (gemessen an den Bildern der CI: größte Kantenlänge wie beim ★). Alles andere bleibt bei 1.
     * Die Faktoren je Plattform stehen in docs/gestaltung/README.md.
     */
    fun symbolFaktor(symbol: String): Float = when (symbol) {
        "\u2709" -> 1f      // ✉
        "\u2610" -> 1f      // ☐
        "\u270E" -> 1f      // ✎
        else -> 1f
    }

    /** Das Zeilensymbol mit seiner Größe; ohne Faktor der Text selbst. */
    fun symbol(symbol: String): CharSequence {
        val f = symbolFaktor(symbol)
        if (f == 1f || symbol.isEmpty()) return symbol
        return SpannableString(symbol).apply { setSpan(RelativeSizeSpan(f), 0, symbol.length, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE) }
    }

    /** Farbressource eines Status, `default` ohne Status. */
    fun color(accent: Accent, default: Int): Int = when (accent) {
        Accent.RED -> R.color.cancel
        Accent.ORANGE -> R.color.change
        Accent.PURPLE -> R.color.exam
        Accent.BLUE -> R.color.accent
        Accent.GRAY -> R.color.muted
        Accent.NONE -> default
    }

    /** Statusbalken (4 × 34 dp, radius-bar), 0 = keiner. */
    fun bar(accent: Accent): Int = when (accent) {
        Accent.RED -> R.drawable.bar_cancel
        Accent.ORANGE -> R.drawable.bar_change
        Accent.PURPLE -> R.drawable.bar_exam
        Accent.BLUE -> R.drawable.bar_accent
        Accent.GRAY -> R.drawable.bar_muted
        Accent.NONE -> 0
    }

    /** Pill: gefüllt in der Statusfarbe, Text in on_status, 0 = keine. `dark`: dunkle Werte auch am hellen Gerät. */
    fun pill(accent: Accent, dark: Boolean = false): Int = when (accent) {
        Accent.RED -> if (dark) R.drawable.pill_dark_cancel else R.drawable.pill_cancel
        Accent.ORANGE -> if (dark) R.drawable.pill_dark_change else R.drawable.pill_change
        Accent.PURPLE -> if (dark) R.drawable.pill_dark_exam else R.drawable.pill_exam
        else -> 0
    }

    /** Context, der die Farben des dunklen Designs liefert. */
    fun night(ctx: Context): Context = ctx.createConfigurationContext(Configuration(ctx.resources.configuration).apply {
        uiMode = (uiMode and Configuration.UI_MODE_NIGHT_MASK.inv()) or Configuration.UI_MODE_NIGHT_YES
    })

    /**
     * Textfarbe aus einer Ressource. Ab Android 12 löst der Startbildschirm sie auf (folgt Hell/Dunkel
     * ohne neues Zeichnen), davor die App beim Zeichnen. `dark`: fest der dunkle Wert (Goth).
     */
    fun text(ctx: Context, rv: RemoteViews, viewId: Int, colorRes: Int, dark: Boolean) {
        if (dark) rv.setTextColor(viewId, night(ctx).getColor(colorRes))
        else if (Build.VERSION.SDK_INT >= 31) rv.setColorStateList(viewId, "setTextColor", colorRes)
        else rv.setTextColor(viewId, ctx.getColor(colorRes))
    }
}
