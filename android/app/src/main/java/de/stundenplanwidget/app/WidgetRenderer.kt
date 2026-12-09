package de.stundenplanwidget.app

import android.app.PendingIntent
import android.appwidget.AppWidgetManager
import android.content.Context
import android.content.Intent
import android.content.res.ColorStateList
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
import de.stundenplanwidget.app.core.Feste
import de.stundenplanwidget.app.core.Present
import de.stundenplanwidget.app.core.Rules
import de.stundenplanwidget.app.core.Screen
import de.stundenplanwidget.app.core.Section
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
            env.loading, env.cfg.look)

    /**
     * Ein Ergebnis je Durchlauf (RFB-23): Kopf und Liste eines Widgets kommen aus demselben [Screen]. Das Zeichnen legt
     * ihn hier ab, die Liste (WidgetListService) nimmt ihn einmal – nur ohne ihn (frischer Prozess) rechnet sie selbst.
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
    internal fun visibleRows(heightDp: Int, kidRow: Boolean, tabs: Boolean, compact: Boolean): Int {
        if (heightDp <= 0) return 1
        val chrome = 84 + (if (kidRow) 28 else 0) + (if (tabs) 48 else 0)   // Rand, Kopf, Trennlinie, „Stand“; Kindzeile; Reiter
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

    /** Alle Widgets aller acht Arten neu zeichnen und den nächsten Weckzeitpunkt setzen. */
    @Suppress("DEPRECATION")   // Sammlungen per RemoteViewsService: ab API 35 abgekündigt, funktioniert weiter (minSdk 26)
    fun renderAll(ctx: Context) = synchronized(drawLock) {
        val mgr = AppWidgetManager.getInstance(ctx)
        val env = env(ctx)
        var placed = false
        for (kind in WidgetKind.values()) {
            val ids = Widgets.ids(ctx, kind)
            if (ids.isEmpty()) continue
            placed = true
            for (id in ids) mgr.updateAppWidget(id, build(ctx, env, id, kind))
            mgr.notifyAppWidgetViewDataChanged(ids, R.id.list)
            for (id in ids) applyScroll(mgr, ctx, id)
        }
        if (placed) {
            // Stundenwechsel, Tageswechsel (Datumsangaben, Design) und 16 Uhr an Chanukka
            var next = Rules.nextChange(env.accounts.flatMap { a -> a.data.children.flatMap { it.lessons } }, env.now)
            Feste.nextChange(env.now, env.cfg.look.theme)?.let { if (it.isBefore(next)) next = it }
            Scheduler.scheduleTick(ctx, Scheduler.millis(next) + 20_000)
        }
    }

    /** Ein Widget neu zeichnen (nach Kind- oder Reiterwechsel, nach der Einrichtung). */
    @Suppress("DEPRECATION")
    fun renderOne(ctx: Context, id: Int, kind: WidgetKind? = Widgets.kindOf(ctx, id)): Unit = synchronized(drawLock) {
        val k = kind ?: return
        val mgr = AppWidgetManager.getInstance(ctx)
        mgr.updateAppWidget(id, build(ctx, env(ctx), id, k))
        mgr.notifyAppWidgetViewDataChanged(id, R.id.list)
        applyScroll(mgr, ctx, id)
    }

    fun isDark(ctx: Context) =
        (ctx.resources.configuration.uiMode and Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES

    /** Die RemoteViews eines Widgets (internal: der Bildertest in androidTest ruft es unverändert auf). */
    internal fun build(ctx: Context, env: Env, id: Int, kind: WidgetKind): RemoteViews {
        val spec = WidgetPrefs.load(ctx, id)
        val s = Present.screen(kind, env.accounts, env.cfg.aliases, env.cfg.display, spec, env.now, env.loading, env.cfg.look)
        drawn[id] = s
        val options = AppWidgetManager.getInstance(ctx).getAppWidgetOptions(id)
        val height = listOf(AppWidgetManager.OPTION_APPWIDGET_MIN_HEIGHT, AppWidgetManager.OPTION_APPWIDGET_MAX_HEIGHT)
            .map { options.getInt(it, 0) }.filter { it > 0 }.minOrNull() ?: 0
        scrollTo[id] = scrollTarget(s.focus, s.rows.size, visibleRows(height, s.kidName.isNotEmpty(), s.tabs.isNotEmpty(), spec.compact))
        val rv = RemoteViews(ctx.packageName, R.layout.widget)
        val dark = isDark(ctx)

        rv.setTextViewText(R.id.title, s.title)
        rv.setTextViewTextSize(R.id.title, TypedValue.COMPLEX_UNIT_SP,
            titleSize(ctx, id, s.title, s.date, Themes.ornament(s.theme.ornament) != 0))
        rv.setTextViewText(R.id.date, s.date)
        applyTheme(ctx, rv, s.theme, dark)

        // Kind: Name, Position, ◀ ▶ (nur "alle" mit mehreren Kindern)
        rv.setViewVisibility(R.id.kid_row, vis(s.kidName.isNotEmpty()))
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
        } else {
            rv.setOnClickPendingIntent(R.id.kid_mid, configIntent(ctx, id))   // festes Kind: Tippen = anderes wählen
        }

        // Reiter (Sammel)
        val tabsShown = kind == WidgetKind.COMBINED && s.tabs.isNotEmpty()   // nur in der Darstellung „Reiter“
        rv.setViewVisibility(R.id.tabs, vis(tabsShown))
        if (tabsShown) {
            val tabSize = tabSize(ctx, id, s.tabs)
            for (section in Section.values()) {
                val tab = tabId(section)
                rv.setViewVisibility(tab, vis(section in s.tabs))
                if (section !in s.tabs) continue
                rv.setTextViewTextSize(tab, TypedValue.COMPLEX_UNIT_SP, tabSize)
                val selected = section == s.section
                if (selected) accentText(rv, tab, section.tab, s.theme, dark, bold = true)
                else plainText(ctx, rv, tab, section.tab, s.theme)
                rv.setInt(tab, "setBackgroundResource", if (selected) R.drawable.tab_selected else 0)
                if (selected && Build.VERSION.SDK_INT >= 31) {
                    // Reiter auf dem Akzent des Designs (14 % Deckkraft aus tab_selected); Standard: ohne Tönung
                    if (s.theme.isStandard) rv.setColorStateList(tab, "setBackgroundTintList", null as ColorStateList?)
                    else rv.setColorStateList(tab, "setBackgroundTintList",
                        ColorStateList.valueOf(s.theme.palette(false).accentArgb),
                        ColorStateList.valueOf(s.theme.palette(true).accentArgb))
                }
                rv.setOnClickPendingIntent(tab, broadcast(ctx, kind, id, BaseWidget.ACTION_SECTION, "section/${section.key}") {
                    it.putExtra(BaseWidget.EXTRA_SECTION, section.key)
                })
            }
        }

        // Liste: Intent-Daten nur je Widget und Art, nie je Zustand. Das System hält je Intent (filterEquals) eine Factory
        // am Leben und gibt sie wieder her, wenn derselbe Intent später noch einmal kommt – ohne onDataSetChanged, mit den
        // Zeilen von damals. Mit dem Reiter, dem Kind oder der Darstellung in den Daten zeigte ein zweiter Tipp auf einen
        // früheren Reiter die Liste eines anderen, solange das Neuzeichnen nicht noch einmal kam. Mit einem festen Intent
        // bleibt der Adapter des Startbildschirms derselbe, und notifyAppWidgetViewDataChanged trifft immer die eine Factory.
        val svc = Intent(ctx, WidgetListService::class.java)
            .putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, id)
            .putExtra(WidgetListService.EXTRA_KIND, kind.key)
        svc.data = Uri.parse("stundenplan://list/$id/${kind.key}")
        @Suppress("DEPRECATION")
        rv.setRemoteAdapter(R.id.list, svc)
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
     * Gewichte der Reiter (layout_weight in widget.xml, dort dieselben Zahlen): ungefähr die Länge der Beschriftung, aber
     * flacher, damit auch der kürzeste Reiter in einem schmalen Widget Platz zum Tippen und für ein Zeichen behält.
     */
    private val TAB_WEIGHT = mapOf(Section.TIMETABLE to 6, Section.HOMEWORK to 5, Section.EXAMS to 7,
        Section.CLASSREG to 8, Section.ABSENCES to 9, Section.MESSAGES to 8)

    /**
     * Schriftgröße der Reiter in sp: 12 sp, solange jede Beschriftung (fett, damit der gewählte Reiter auch passt) in
     * ihren Anteil der Zeile passt; in einem schmaleren Widget kleiner bis 9 sp, den Rest kürzt der Text mit „…“.
     */
    private fun tabSize(ctx: Context, id: Int, tabs: List<Section>): Float {
        val dm = ctx.resources.displayMetrics
        val width = AppWidgetManager.getInstance(ctx).getAppWidgetOptions(id)
            .getInt(AppWidgetManager.OPTION_APPWIDGET_MIN_WIDTH, 0).takeIf { it > 0 } ?: 300
        val free = width - 24 - 4   // Rand 2 × 12, rechts 4 wie die Trennlinie
        val paint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            typeface = Typeface.DEFAULT_BOLD
            textSize = TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_SP, 12f, dm)
        }
        val sum = tabs.sumOf { TAB_WEIGHT.getValue(it) }.toFloat()
        var size = 12f
        for (t in tabs) {
            val share = free * TAB_WEIGHT.getValue(t) / sum - 2   // 2 dp Reserve: Rundung und etwas anderes Maß des TextViews
            val natural = paint.measureText(t.tab) / dm.density
            if (natural > share) size = minOf(size, 12f * share / natural)
        }
        return (Math.floor(size * 2.0) / 2.0).toFloat().coerceIn(9f, 12f)
    }

    /**
     * Schriftgröße des Titels: 18 sp, bei langen Titeln („Klassenbucheinträge“) in schmalen Widgets
     * kleiner bis 14 sp, damit das Datum daneben lesbar bleibt (es schrumpft selbst nur bis 10 sp).
     */
    private fun titleSize(ctx: Context, id: Int, title: String, date: String, decor: Boolean): Float {
        val dm = ctx.resources.displayMetrics
        // Breite in dp; ohne Angabe (Bilder für die Website) die Breite dort
        val width = AppWidgetManager.getInstance(ctx).getAppWidgetOptions(id)
            .getInt(AppWidgetManager.OPTION_APPWIDGET_MIN_WIDTH, 0).takeIf { it > 0 } ?: 300
        // Rand 2 × 12, ⟳ und ⚙ je 32, Schmuckbild 34, Abstände beim Datum 8
        val free = width - 24 - 64 - (if (decor) 34 else 0) - 8
        val paint = Paint(Paint.ANTI_ALIAS_FLAG)
        fun dp(text: String, sp: Float, bold: Boolean): Float {
            paint.typeface = if (bold) Typeface.DEFAULT_BOLD else Typeface.DEFAULT
            paint.textSize = TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_SP, sp, dm)
            return paint.measureText(text) / dm.density
        }
        val dateWidth = if (date.isEmpty()) 0f else dp(date, 12f, false)
        for (sp in 18 downTo 14) if (dp(title, sp.toFloat(), true) + dateWidth <= free) return sp.toFloat()
        return 14f
    }

    // ------------------------------------------------------------------ Design „Jahreszeiten & Feste“

    private fun applyTheme(ctx: Context, rv: RemoteViews, theme: ThemeState, dark: Boolean) {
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
        val ornament = Themes.ornament(theme.ornament)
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

    /** Text in der Akzentfarbe des Designs; ab Android 12 folgt sie Hell/Dunkel des Startbildschirms. */
    private fun accentText(rv: RemoteViews, viewId: Int, text: String, theme: ThemeState, dark: Boolean, bold: Boolean) {
        if (Build.VERSION.SDK_INT >= 31) {
            rv.setTextViewText(viewId, styled(text, 0, bold = bold))
            if (theme.isStandard) rv.setColorStateList(viewId, "setTextColor", R.color.accent)
            else rv.setColorInt(viewId, "setTextColor", theme.palette(false).accentArgb, theme.palette(true).accentArgb)
        } else {
            rv.setTextViewText(viewId, styled(text, theme.palette(dark).accentArgb, bold = bold))
        }
    }

    private fun plainText(ctx: Context, rv: RemoteViews, viewId: Int, text: String, theme: ThemeState) {
        rv.setTextViewText(viewId, text)
        Stil.text(ctx, rv, viewId, R.color.muted, theme.isAlwaysDark)
    }

    // ------------------------------------------------------------------ Hilfen

    private fun vis(b: Boolean) = if (b) View.VISIBLE else View.GONE

    /** Die Reiter-Schaltfläche eines Bereichs – ein neuer Bereich ohne Zweig lässt den Bau scheitern. */
    private fun tabId(section: Section) = when (section) {
        Section.TIMETABLE -> R.id.tab_timetable
        Section.HOMEWORK -> R.id.tab_homework
        Section.EXAMS -> R.id.tab_exams
        Section.CLASSREG -> R.id.tab_classreg
        Section.ABSENCES -> R.id.tab_absences
        Section.MESSAGES -> R.id.tab_messages
    }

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
