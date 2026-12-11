package de.stundenplanwidget.app

import android.app.PendingIntent
import android.appwidget.AppWidgetManager
import android.content.Context
import android.content.Intent
import android.content.res.Configuration
import android.graphics.Paint
import android.graphics.Typeface
import android.net.Uri
import android.os.Build
import android.text.SpannableString
import android.text.Spanned
import android.text.style.ForegroundColorSpan
import android.text.style.StrikethroughSpan
import android.text.style.StyleSpan
import android.util.TypedValue
import android.view.View
import android.widget.RemoteViews
import de.stundenplanwidget.app.core.Accent
import de.stundenplanwidget.app.core.AccountView
import de.stundenplanwidget.app.core.EmptyAction
import de.stundenplanwidget.app.core.NextSize
import de.stundenplanwidget.app.core.Present
import de.stundenplanwidget.app.core.Row
import de.stundenplanwidget.app.core.Rules
import de.stundenplanwidget.app.core.Screen
import de.stundenplanwidget.app.core.ThemeState
import de.stundenplanwidget.app.core.WidgetKind
import java.time.LocalDateTime
import java.util.concurrent.ConcurrentHashMap

/**
 * Setzt core.Screen in RemoteViews um. Alle Farben kommen aus den Ressourcen (values…/colors.xml,
 * Namen = Tokens aus docs/gestaltung/tokens.json; hell/dunkel, ab Android 12 Material You); nur der
 * Akzent eines saisonalen Designs oder einer Farbvorlage kommt aus Feste.PALETTES.
 */
object WidgetRenderer {
    class Env(val cfg: Config, val accounts: List<AccountView>, val loading: Boolean, val now: LocalDateTime)

    fun env(ctx: Context): Env {
        val cfg = Settings.load(ctx)
        return Env(cfg, Repository.views(ctx, cfg), Repository.isLoading(ctx), LocalDateTime.now())
    }

    fun screen(ctx: Context, env: Env, id: Int, kind: WidgetKind): Screen =
        Present.screen(kind, env.accounts, env.cfg.aliases, env.cfg.display, WidgetPrefs.load(ctx, id), env.now,
            env.loading, env.cfg.look, nextSize(ctx, id, kind))

    /** Nur für die Bilder (androidTest): Breite und Höhe in dp eines Widgets, das es auf dem Startbildschirm nicht gibt. */
    internal val sizeOverride = ConcurrentHashMap<Int, Pair<Int, Int>>()

    /**
     * Platz eines Widgets „Nächste Stunde“ in dp (Breite und Höhe, wie der Startbildschirm sie meldet; das kleinere von Hoch- und
     * Querformat, damit nichts abgeschnitten wird). Für alle anderen Arten und ohne Angabe (Bilder, Vorschau): groß.
     */
    internal fun nextSize(ctx: Context, id: Int, kind: WidgetKind): NextSize {
        if (kind != WidgetKind.NEXT) return NextSize()
        sizeOverride[id]?.let { return NextSize.of(it.first, it.second) }
        val o = AppWidgetManager.getInstance(ctx).getAppWidgetOptions(id)
        fun dp(vararg keys: String) = keys.map { o.getInt(it, 0) }.filter { it > 0 }.minOrNull() ?: 0
        return NextSize.of(dp(AppWidgetManager.OPTION_APPWIDGET_MIN_WIDTH, AppWidgetManager.OPTION_APPWIDGET_MAX_WIDTH),
            dp(AppWidgetManager.OPTION_APPWIDGET_MIN_HEIGHT, AppWidgetManager.OPTION_APPWIDGET_MAX_HEIGHT))
    }

    /**
     * Ein Ergebnis je Durchlauf (RFB-23): Kopf und Liste eines Widgets kommen aus demselben [Screen]. Ab API 31 steht die Liste schon im Update und nichts wird
     * abgelegt; nur bei API < 31 legt das Zeichnen ihn hier ab, die Liste (WidgetListService) nimmt ihn einmal – nur ohne ihn (frischer Prozess) rechnet sie selbst.
     */
    private val drawn = ConcurrentHashMap<Int, Screen>()
    private val drawLock = Any()

    fun takeScreen(id: Int): Screen? = drawn.remove(id)
    fun forget(id: Int) { drawn.remove(id); scrollTo.remove(id) }

    /**
     * Zeile, zu der die Liste nach dem Zeichnen scrollt (laufende Stunde; nur Stundenplan und Sammel). Das Zurückscrollen bleibt
     * möglich: gescrollt wird nur beim Neuzeichnen (Stundenwechsel, Abruf), nicht dauernd.
     */
    private val scrollTo = ConcurrentHashMap<Int, Int>()

    /** Wie viele Zeilen sicher in die Liste passen (vorsichtig geschätzt aus der Höhe des Widgets); ohne Höhe: eine. */
    internal fun visibleRows(heightDp: Int, kidRow: Boolean, compact: Boolean): Int {
        if (heightDp <= 0) return 1
        val chrome = 84 + (if (kidRow) 28 else 0)   // Rand, Kopf, Trennlinie, „Stand“; Kindzeile
        val row = if (compact) 34 else 50                                    // kleiner als die Zeile, damit eher zu wenig geschätzt wird
        return maxOf(1, (heightDp - chrome) / row)
    }

    /**
     * Zeile, auf die gescrollt wird, damit die laufende Stunde möglichst weit oben steht. ListView.smoothScrollToPosition richtet
     * ein Ziel unterhalb am unteren Rand aus, deshalb focus + sichtbare Zeilen − 1 (Näherung); nie über die letzte Zeile.
     * -1 = nicht scrollen: ohne laufende Stunde (focus < 0), bei der ersten Zeile (die Liste beginnt dort ohnehin) und wenn alle Zeilen
     * hineinpassen. Jedes Scrollen ist ein Eingriff in die Liste des Startbildschirms; es geschieht nur, wo es etwas bringt.
     */
    internal fun scrollTarget(focus: Int, rowCount: Int, visible: Int): Int = when {
        focus <= 0 || rowCount <= visible -> -1
        else -> minOf(rowCount - 1, focus + maxOf(1, visible) - 1)
    }

    private fun applyScroll(mgr: AppWidgetManager, ctx: Context, id: Int) {
        val target = scrollTo[id] ?: return
        if (target < 0) return
        val rv = RemoteViews(ctx.packageName, R.layout.widget)
        rv.setScrollPosition(R.id.list, target)
        mgr.partiallyUpdateAppWidget(id, rv)
    }

    /** Alle Widgets aller neun Arten neu zeichnen und den nächsten Weckzeitpunkt setzen. */
    @Suppress("DEPRECATION")   // Sammlungen per RemoteViewsService: ab API 35 abgekündigt, funktioniert weiter (minSdk 26)
    fun renderAll(ctx: Context) = synchronized(drawLock) {
        val mgr = AppWidgetManager.getInstance(ctx)
        val env = env(ctx)
        var placed = false
        var others = false   // gibt es Widgets, die nicht „Nächste Stunde“ sind
        for (kind in WidgetKind.values()) {
            val ids = Widgets.ids(ctx, kind)
            if (ids.isEmpty()) continue
            placed = true
            if (kind != WidgetKind.NEXT) others = true
            // Je Widget abgesichert: ein Fehler (oder eine zu große Transaktion) darf die anderen nicht blockieren
            for (id in ids) drawSafely(ctx) {
                mgr.updateAppWidget(id, build(ctx, env, id, kind))
                if (Build.VERSION.SDK_INT < 31) mgr.notifyAppWidgetViewDataChanged(id, R.id.list)   // ab 31 stehen die Zeilen schon im Update
                applyScroll(mgr, ctx, id)
            }
        }
        if (placed) {
            Scheduler.scheduleTick(ctx, Scheduler.millis(nextTick(ctx, env, others)) + 20_000)
        }
    }

    /**
     * Wann alle Widgets das nächste Mal neu zu zeichnen sind, ohne neuen Abruf: „Nächste Stunde“ je Widget zu dem Zeitpunkt, an dem
     * sich seine Zeilen ändern (Rules.nextChange); alle anderen zu jedem Stundenbeginn und -ende (laufende Stunde), spätestens
     * um Mitternacht (Datumsangaben, „Stand gestern“, Design).
     */
    internal fun nextTick(ctx: Context, env: Env, others: Boolean): LocalDateTime {
        val times = ArrayList<LocalDateTime>()
        if (others) times += Rules.nextBoundary(env.accounts.flatMap { a -> a.data.children.flatMap { it.lessons } }, env.now)
        for (id in Widgets.ids(ctx, WidgetKind.NEXT))
            times += Present.nextChangeOf(env.accounts, env.cfg.aliases, WidgetPrefs.load(ctx, id), env.now)
        return times.minOrNull() ?: env.now.toLocalDate().plusDays(1).atStartOfDay()
    }

    /** Ein Widget neu zeichnen (nach Kindwechsel, nach der Einrichtung). */
    @Suppress("DEPRECATION")
    fun renderOne(ctx: Context, id: Int, kind: WidgetKind? = Widgets.kindOf(ctx, id)): Unit = synchronized(drawLock) {
        val k = kind ?: return
        val mgr = AppWidgetManager.getInstance(ctx)
        drawSafely(ctx) {
            mgr.updateAppWidget(id, build(ctx, env(ctx), id, k))
            if (Build.VERSION.SDK_INT < 31) mgr.notifyAppWidgetViewDataChanged(id, R.id.list)
            applyScroll(mgr, ctx, id)
        }
    }

    private inline fun drawSafely(ctx: Context, block: () -> Unit) {
        try {
            block()
        } catch (e: Throwable) {
            CrashLog.record(ctx, "Widget zeichnen", e, fatal = false)
        }
    }

    fun isDark(ctx: Context) =
        (ctx.resources.configuration.uiMode and Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES

    /** Anzahl der Zeilenlayouts (row, row_compact, item, section, note, next); gilt für Factory und RemoteCollectionItems. */
    internal const val LIST_VIEW_TYPES = 6

    /**
     * Die Liste des Widgets. Ab API 31 direkt als RemoteCollectionItems, synchron aus denselben Zeilen: Ein
     * setRemoteAdapter(Intent) wandelt AppWidgetManager auf neuen Android-Versionen asynchron im App-Prozess um
     * (ServiceCollectionCache auf dem Handler „android.bg“ bindet den eigenen RemoteViewsService, holt die Zeilen und
     * schickt erst dann das Update). Der Prozess wird aber eingefroren, sobald Job, Receiver und Dienst enden – die Updates
     * hängen dann Minuten oder gehen verloren. Davor (API 26–30) gibt es diese Umwandlung nicht: WidgetListService.
     */
    private fun setList(ctx: Context, rv: RemoteViews, s: Screen, id: Int, kind: WidgetKind) {
        if (Build.VERSION.SDK_INT >= 31) {
            rv.setRemoteAdapter(R.id.list, listItems(ctx, s.rows, s.theme))
            return
        }
        // Intent-Daten nur je Widget und Art, nie je Zustand. Das System hält je Intent (filterEquals) eine Factory
        // am Leben und gibt sie wieder her, wenn derselbe Intent später noch einmal kommt – ohne onDataSetChanged, mit den
        // Zeilen von damals. Stünde das Kind in den Daten, zeigte ein zweiter Tipp auf ein früheres Kind die Liste eines
        // anderen, solange das Neuzeichnen nicht noch einmal kam. Mit einem festen Intent bleibt der Adapter des
        // Startbildschirms derselbe, und notifyAppWidgetViewDataChanged trifft immer die eine Factory.
        val svc = Intent(ctx, WidgetListService::class.java)
            .putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, id)
            .putExtra(WidgetListService.EXTRA_KIND, kind.key)
        svc.data = Uri.parse("stundenplan://list/$id/${kind.key}")
        @Suppress("DEPRECATION")
        rv.setRemoteAdapter(R.id.list, svc)
    }

    /** Die Zeilen eines Ergebnisses als Sammlung (API 31+); eine fehlerhafte Zeile wird leer, nicht das ganze Widget. */
    @android.annotation.TargetApi(31)
    internal fun listItems(ctx: Context, rows: List<Row>, theme: ThemeState): RemoteViews.RemoteCollectionItems {
        val b = RemoteViews.RemoteCollectionItems.Builder().setViewTypeCount(LIST_VIEW_TYPES).setHasStableIds(false)
        rows.forEachIndexed { i, row ->
            val v = try {
                RowViews.build(ctx, row, theme)
            } catch (e: Throwable) {
                CrashLog.record(ctx, "Widget-Zeile", e, fatal = false)
                RemoteViews(ctx.packageName, R.layout.item)
            }
            b.addItem(i.toLong(), v)
        }
        return b.build()
    }

    /** Die RemoteViews eines Widgets (internal: der Bildertest in androidTest ruft es unverändert auf). */
    internal fun build(ctx: Context, env: Env, id: Int, kind: WidgetKind): RemoteViews {
        val spec = WidgetPrefs.load(ctx, id)
        val size = nextSize(ctx, id, kind)
        val s = Present.screen(kind, env.accounts, env.cfg.aliases, env.cfg.display, spec, env.now, env.loading, env.cfg.look, size)
        if (Build.VERSION.SDK_INT < 31) drawn[id] = s   // nur die Factory (API < 31) nimmt es ab
        val options = AppWidgetManager.getInstance(ctx).getAppWidgetOptions(id)
        val height = listOf(AppWidgetManager.OPTION_APPWIDGET_MIN_HEIGHT, AppWidgetManager.OPTION_APPWIDGET_MAX_HEIGHT)
            .map { options.getInt(it, 0) }.filter { it > 0 }.minOrNull() ?: 0
        scrollTo[id] = scrollTarget(s.focus, s.rows.size, visibleRows(height, s.kidName.isNotEmpty(), spec.compact))
        val rv = RemoteViews(ctx.packageName, R.layout.widget)
        val dark = isDark(ctx)

        // Schmales „Nächste Stunde“ (2 Zellen): nur der Titel im Kopf; ⟳ und ⚙ fallen weg (Tippen auf den Kopf lädt, Zahnrad: Widget anpassen
        // im Menü des Startbildschirms), ebenso Datum und Schmuckbild – sonst bliebe für den Titel kaum Platz
        val narrow = kind == WidgetKind.NEXT && size.narrow
        // Niedriges „Nächste Stunde“ (unter 200 dp): schmaler Rand; nicht schmal, steht das Kind im Kopf statt in einer eigenen Zeile
        // („Max 1/2 · Mo, 09.11.“, Tippen darauf wechselt es), sonst blieben für die zwei Zeilen keine 70 dp
        val small = kind == WidgetKind.NEXT && size.small
        val inlineKid = small && s.kidName.isNotEmpty()
        val pad = ((if (small) 8 else 12) * ctx.resources.displayMetrics.density).toInt()
        rv.setViewPadding(R.id.root, pad, pad, pad, pad)
        val date = if (inlineKid) listOf(listOf(Rules.firstName(s.kidName), s.kidPos).filter { it.isNotEmpty() }.joinToString(" "),
            if (narrow) "" else s.date).filter { it.isNotEmpty() }.joinToString(" · ") else if (narrow) "" else s.date
        // Breite in dp; ohne Angabe (Bilder für die Website) die Breite dort
        val width = sizeOverride[id]?.first ?: options.getInt(AppWidgetManager.OPTION_APPWIDGET_MIN_WIDTH, 0).takeIf { it > 0 } ?: 300
        val ornament = if (showsDecor(width) && !narrow) Themes.ornament(s.theme.ornament) else 0
        rv.setTextViewText(R.id.title, s.title)
        rv.setTextViewTextSize(R.id.title, TypedValue.COMPLEX_UNIT_SP, titleSize(ctx, width, s.title, date, ornament != 0, narrow, small))
        rv.setTextViewText(R.id.date, date)
        rv.setViewVisibility(R.id.date, vis(date.isNotEmpty()))
        applyTheme(ctx, rv, s.theme, dark, ornament)
        rv.setViewVisibility(R.id.refresh, vis(!narrow))
        rv.setViewVisibility(R.id.settings, vis(!narrow))

        // Kind: Name, Position, ◀ ▶ (nur "alle" mit mehreren Kindern)
        rv.setViewVisibility(R.id.kid_row, vis(s.kidName.isNotEmpty() && !inlineKid))
        rv.setTextViewText(R.id.kid_name, s.kidName)
        rv.setTextViewText(R.id.kid_pos, s.kidPos)
        rv.setViewVisibility(R.id.kid_pos, vis(s.kidPos.isNotEmpty()))
        rv.setViewVisibility(R.id.kid_prev, vis(s.canSwitch))
        rv.setViewVisibility(R.id.kid_next, vis(s.canSwitch))
        if (s.canSwitch) {
            rv.setOnClickPendingIntent(R.id.kid_prev, broadcast(ctx, kind, id, BaseWidget.ACTION_CHILD, "child/prev") {
                it.putExtra(BaseWidget.EXTRA_DELTA, -1)
            })
            val next = broadcast(ctx, kind, id, BaseWidget.ACTION_CHILD, "child/next") { it.putExtra(BaseWidget.EXTRA_DELTA, 1) }
            rv.setOnClickPendingIntent(R.id.kid_next, next)
            rv.setOnClickPendingIntent(R.id.kid_mid, next)
            if (inlineKid) rv.setOnClickPendingIntent(R.id.date, next)
        } else {
            rv.setOnClickPendingIntent(R.id.kid_mid, configIntent(ctx, id))   // festes Kind: Tippen = anderes wählen
            if (inlineKid) rv.setOnClickPendingIntent(R.id.date, configIntent(ctx, id))
        }

        setList(ctx, rv, s, id, kind)
        scrollTo[id]?.takeIf { it >= 0 }?.let { rv.setScrollPosition(R.id.list, it) }
        rv.setEmptyView(R.id.list, R.id.empty)
        rv.setTextViewText(R.id.empty, s.empty)
        Stil.text(ctx, rv, R.id.empty, R.color.muted, s.theme.isAlwaysDark)

        if (s.error.isNotEmpty()) {
            rv.setTextViewText(R.id.error, s.error)
            rv.setViewVisibility(R.id.error, View.VISIBLE)
        } else {
            rv.setViewVisibility(R.id.error, View.GONE)
        }
        rv.setTextViewText(R.id.status, s.status)
        rv.setViewVisibility(R.id.status, vis(!(small && s.status.isEmpty())))   // klein ohne Stand: die Zeile gehört den Stunden

        val refresh = broadcast(ctx, kind, id, BaseWidget.ACTION_REFRESH, "refresh") {}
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
        rv.setOnClickPendingIntent(R.id.settings, configIntent(ctx, id))
        rv.setOnClickPendingIntent(R.id.empty, when (s.action) {
            EmptyAction.SETUP -> settings
            EmptyAction.CONFIGURE -> configIntent(ctx, id)
            EmptyAction.REFRESH -> refresh
        })
        rv.setOnClickPendingIntent(R.id.error, settings)
        rv.setPendingIntentTemplate(R.id.list, open)
        return rv
    }

    /**
     * Schriftgröße des Titels: 18 sp, bei langen Titeln („Klassenbucheinträge“) in schmalen Widgets
     * kleiner bis 14 sp. Reicht auch das nicht, kürzt das Layout den Titel; das Datum bleibt ganz.
     */
    private fun titleSize(ctx: Context, width: Int, title: String, date: String, decor: Boolean, narrow: Boolean = false,
                          small: Boolean = false): Float {
        val dm = ctx.resources.displayMetrics
        // Rand 2 × 12, ⟳ und ⚙ je 32, Schmuckbild 34, Abstände beim Datum 8
        val free = if (narrow) width - (if (small) 16 else 24) else width - 24 - 64 - (if (decor) 34 else 0) - 8
        val paint = Paint(Paint.ANTI_ALIAS_FLAG)
        fun dp(text: String, sp: Float, bold: Boolean): Float {
            paint.typeface = if (bold) Typeface.DEFAULT_BOLD else Typeface.DEFAULT
            paint.textSize = TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_SP, sp, dm)
            return paint.measureText(text) / dm.density
        }
        val dateWidth = if (date.isEmpty()) (if (narrow) 44f else 0f) else if (narrow) dp(date, 10f, false) + 8 else dp(date, 13f, false)
        val smallest = if (narrow) 12 else 14   // schmal: ohne Datum und Symbole, der Titel darf kleiner werden
        for (sp in 18 downTo smallest) if (dp(title, sp.toFloat(), true) + dateWidth <= free) return sp.toFloat()
        return smallest.toFloat()
    }

    /** In ganz schmalen Widgets (unter 200 dp) weicht das Schmuckbild, damit Datum und ein Stück Titel lesbar sind. */
    internal fun showsDecor(width: Int) = width >= 200

    // ------------------------------------------------------------------ Design „Jahreszeiten & Feste“

    /** ornament: das Schmuckbild im Kopf, 0 = keines (Design ohne Bild oder Widget zu schmal). */
    private fun applyTheme(ctx: Context, rv: RemoteViews, theme: ThemeState, dark: Boolean, ornament: Int) {
        // Farbvorlage: auch Titel und Pfeile der Kindwahl im Akzent. Immer setzen, damit nach einem Wechsel nichts bleibt.
        for ((view, base) in listOf(R.id.title to R.color.ink, R.id.kid_prev to R.color.accent, R.id.kid_next to R.color.accent)) {
            if (!theme.isVivid) Stil.text(ctx, rv, view, base, false)
            else if (Build.VERSION.SDK_INT >= 31)
                rv.setColorInt(view, "setTextColor", theme.palette(false).accentArgb, theme.palette(true).accentArgb)
            else rv.setTextColor(view, theme.palette(dark).accentArgb)
        }
        rv.setInt(R.id.root, "setBackgroundResource", Themes.background(theme.key))
        // Übrige Texte und Symbole: immer setzen, damit nach einem Wechsel von oder zu Goth nichts bleibt
        for ((view, base) in listOf(R.id.date to R.color.muted, R.id.kid_name to R.color.ink, R.id.kid_pos to R.color.muted,
                R.id.error to R.color.cancel, R.id.status to R.color.muted)) Stil.text(ctx, rv, view, base, theme.isAlwaysDark)
        val icons = if (theme.isAlwaysDark) Stil.night(ctx).getColor(R.color.muted) else 0   // 0 = Farbe der Grafik
        rv.setInt(R.id.refresh, "setColorFilter", icons)
        rv.setInt(R.id.settings, "setColorFilter", icons)
        if (ornament != 0) {
            rv.setImageViewResource(R.id.decor, ornament)
            rv.setViewVisibility(R.id.decor, View.VISIBLE)
        } else {
            rv.setViewVisibility(R.id.decor, View.GONE)
        }
        if (theme.isStandard) {
            rv.setInt(R.id.divider, "setBackgroundResource", R.color.line)
        } else if (Build.VERSION.SDK_INT >= 31) {
            rv.setColorInt(R.id.divider, "setBackgroundColor", theme.palette(false).accentArgb, theme.palette(true).accentArgb)
        } else {
            rv.setInt(R.id.divider, "setBackgroundColor", theme.palette(dark).accentArgb)
        }
    }

    // ------------------------------------------------------------------ Hilfen

    private fun vis(b: Boolean) = if (b) View.VISIBLE else View.GONE

    /** Text mit optionaler Farbe (0 = aus dem Layout), fett, durchgestrichen. */
    fun styled(s: String, color: Int, bold: Boolean = false, strike: Boolean = false): CharSequence {
        if (color == 0 && !bold && !strike) return s
        val sp = SpannableString(s)
        if (color != 0) sp.setSpan(ForegroundColorSpan(color), 0, s.length, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE)
        if (bold) sp.setSpan(StyleSpan(Typeface.BOLD), 0, s.length, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE)
        if (strike) sp.setSpan(StrikethroughSpan(), 0, s.length, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE)
        return sp
    }

    private fun broadcast(ctx: Context, kind: WidgetKind, id: Int, action: String, what: String, extras: (Intent) -> Unit): PendingIntent {
        val i = Intent(ctx, Widgets.provider(kind)).setAction(action)
            .setData(Uri.parse("stundenplan://widget/$id/$what"))
            .putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, id)
        extras(i)
        return PendingIntent.getBroadcast(ctx, id, i, PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
    }

    fun configIntent(ctx: Context, id: Int): PendingIntent = PendingIntent.getActivity(
        ctx, id,
        Intent(ctx, WidgetConfigActivity::class.java)
            .setData(Uri.parse("stundenplan://widget/$id/config"))
            .putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, id)
            .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK),
        PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
    )
}
