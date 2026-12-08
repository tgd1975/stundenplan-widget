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
import de.stundenplanwidget.app.core.ThemeState
import de.stundenplanwidget.app.core.WidgetKind
import java.time.LocalDateTime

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

    /** Alle Widgets aller sechs Arten neu zeichnen und den nächsten Weckzeitpunkt setzen. */
    @Suppress("DEPRECATION")   // Sammlungen per RemoteViewsService: ab API 35 abgekündigt, funktioniert weiter (minSdk 26)
    fun renderAll(ctx: Context) {
        val mgr = AppWidgetManager.getInstance(ctx)
        val env = env(ctx)
        var placed = false
        for (kind in WidgetKind.values()) {
            val ids = Widgets.ids(ctx, kind)
            if (ids.isEmpty()) continue
            placed = true
            for (id in ids) mgr.updateAppWidget(id, build(ctx, env, id, kind))
            mgr.notifyAppWidgetViewDataChanged(ids, R.id.list)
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
    fun renderOne(ctx: Context, id: Int, kind: WidgetKind? = Widgets.kindOf(ctx, id)) {
        val k = kind ?: return
        val mgr = AppWidgetManager.getInstance(ctx)
        mgr.updateAppWidget(id, build(ctx, env(ctx), id, k))
        mgr.notifyAppWidgetViewDataChanged(id, R.id.list)
    }

    fun isDark(ctx: Context) =
        (ctx.resources.configuration.uiMode and Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES

    private fun build(ctx: Context, env: Env, id: Int, kind: WidgetKind): RemoteViews {
        val spec = WidgetPrefs.load(ctx, id)
        val s = Present.screen(kind, env.accounts, env.cfg.aliases, env.cfg.display, spec, env.now, env.loading, env.cfg.look)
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
            for ((section, label) in Present.TABS) {
                val tab = tabId(section)
                rv.setViewVisibility(tab, vis(section in s.tabs))
                if (section !in s.tabs) continue
                val selected = section == s.section
                if (selected) accentText(rv, tab, label, s.theme, dark, bold = true)
                else plainText(ctx, rv, tab, label, s.theme)
                rv.setInt(tab, "setBackgroundResource", if (selected) R.drawable.tab_selected else 0)
                if (selected && Build.VERSION.SDK_INT >= 31) {
                    // Reiter auf dem Akzent des Designs (14 % Deckkraft aus tab_selected); Standard: ohne Tönung
                    if (s.theme.isStandard) rv.setColorStateList(tab, "setBackgroundTintList", null as ColorStateList?)
                    else rv.setColorStateList(tab, "setBackgroundTintList",
                        ColorStateList.valueOf(s.theme.palette(false).accentArgb),
                        ColorStateList.valueOf(s.theme.palette(true).accentArgb))
                }
                rv.setOnClickPendingIntent(tab, broadcast(ctx, kind, id, BaseWidget.ACTION_SECTION, "section/$section") {
                    it.putExtra(BaseWidget.EXTRA_SECTION, section)
                })
            }
        }

        // Liste: Intent-Daten je Widget/Kind/Reiter eindeutig, damit keine fremden oder alten Inhalte erscheinen
        val svc = Intent(ctx, WidgetListService::class.java)
            .putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, id)
            .putExtra(WidgetListService.EXTRA_KIND, kind.key)
        svc.data = Uri.parse("stundenplan://list/$id/${kind.key}/${Uri.encode(spec.kid)}/${spec.index}/${spec.section}/${spec.layout}/${spec.tabs.joinToString(",")}")
        @Suppress("DEPRECATION")
        rv.setRemoteAdapter(R.id.list, svc)
        rv.setEmptyView(R.id.list, R.id.empty)
        rv.setTextViewText(R.id.empty, s.empty)
        Stil.text(ctx, rv, R.id.empty, if (s.emptyIsError) R.color.cancel else R.color.muted, s.theme.isAlwaysDark)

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

    private fun tabId(section: String) = when (section) {
        "homework" -> R.id.tab_homework
        "exams" -> R.id.tab_exams
        "classreg" -> R.id.tab_classreg
        "absences" -> R.id.tab_absences
        "messages" -> R.id.tab_messages
        else -> R.id.tab_timetable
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

/** Farben und Formen der Gestaltung (docs/gestaltung/README.md) als Ressourcen. */
object Stil {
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

/** Ressourcen des Designs „Jahreszeiten & Feste“. */
object Themes {
    /** Getönter Hintergrund je Design (drawable/ = hell, drawable-night/ = dunkel). */
    fun background(key: String): Int = when (key) {
        "winter" -> R.drawable.bg_winter
        "fruehling" -> R.drawable.bg_fruehling
        "sommer" -> R.drawable.bg_sommer
        "herbst" -> R.drawable.bg_herbst
        "weihnachten" -> R.drawable.bg_weihnachten
        "chanukka" -> R.drawable.bg_chanukka
        "ramadan" -> R.drawable.bg_ramadan
        "zuckerfest" -> R.drawable.bg_zuckerfest
        "geburtstag" -> R.drawable.bg_geburtstag
        "neujahr" -> R.drawable.bg_neujahr
        "weltraum" -> R.drawable.bg_weltraum
        "ozean" -> R.drawable.bg_ozean
        "dschungel" -> R.drawable.bg_dschungel
        "einhorn" -> R.drawable.bg_einhorn
        "lava" -> R.drawable.bg_lava
        "goth" -> R.drawable.bg_goth
        else -> R.drawable.widget_bg
    }

    /** Hintergrund der laufenden Stunde: Farbvorlagen und Jahreszeiten haben ihren eigenen, sonst `now`. */
    fun current(key: String): Int = when (key) {
        "weltraum" -> R.drawable.row_current_weltraum
        "ozean" -> R.drawable.row_current_ozean
        "dschungel" -> R.drawable.row_current_dschungel
        "einhorn" -> R.drawable.row_current_einhorn
        "lava" -> R.drawable.row_current_lava
        "goth" -> R.drawable.row_current_goth
        "winter" -> R.drawable.row_current_winter
        "fruehling" -> R.drawable.row_current_fruehling
        "sommer" -> R.drawable.row_current_sommer
        "herbst" -> R.drawable.row_current_herbst
        else -> R.drawable.row_current
    }

    /** Schmuckbild (drawable-nodpi/<name>.png), 0 = keins. */
    fun ornament(name: String): Int = when (name) {
        "winter" -> R.drawable.winter
        "fruehling" -> R.drawable.fruehling
        "sommer" -> R.drawable.sommer
        "herbst" -> R.drawable.herbst
        "weihnachten" -> R.drawable.weihnachten
        "ramadan" -> R.drawable.ramadan
        "zuckerfest" -> R.drawable.zuckerfest
        "geburtstag" -> R.drawable.geburtstag
        "neujahr" -> R.drawable.neujahr
        "ramadan_laterne" -> R.drawable.ramadan_laterne
        "ramadan_datteln" -> R.drawable.ramadan_datteln
        "ramadan_kalender" -> R.drawable.ramadan_kalender
        "ramadan_girlande" -> R.drawable.ramadan_girlande
        "ramadan_kekse" -> R.drawable.ramadan_kekse
        "ramadan_fenster" -> R.drawable.ramadan_fenster
        "ramadan_pide" -> R.drawable.ramadan_pide
        "ramadan_vollmond" -> R.drawable.ramadan_vollmond
        "ramadan_tee" -> R.drawable.ramadan_tee
        "ramadan_suppe" -> R.drawable.ramadan_suppe
        "ramadan_kaffee" -> R.drawable.ramadan_kaffee
        "ramadan_laternen" -> R.drawable.ramadan_laternen
        "ramadan_sterne" -> R.drawable.ramadan_sterne
        "ramadan_lokum" -> R.drawable.ramadan_lokum
        "zuckerfest_suesses" -> R.drawable.zuckerfest_suesses
        "zuckerfest_geschenk" -> R.drawable.zuckerfest_geschenk
        "advent1" -> R.drawable.advent1
        "advent2" -> R.drawable.advent2
        "advent3" -> R.drawable.advent3
        "advent4" -> R.drawable.advent4
        "krippe" -> R.drawable.krippe
        "engel" -> R.drawable.engel
        "stern" -> R.drawable.stern
        "stiefel" -> R.drawable.stiefel
        "tanne" -> R.drawable.tanne
        "schneemann" -> R.drawable.schneemann
        "geschenk" -> R.drawable.geschenk
        "glocke" -> R.drawable.glocke
        "kerze" -> R.drawable.kerze
        "vanillekipferl" -> R.drawable.vanillekipferl
        "strohstern" -> R.drawable.strohstern
        "kugel" -> R.drawable.kugel
        "schlitten" -> R.drawable.schlitten
        "bratapfel" -> R.drawable.bratapfel
        "faeustlinge" -> R.drawable.faeustlinge
        "chanukka1" -> R.drawable.chanukka1
        "chanukka2" -> R.drawable.chanukka2
        "chanukka3" -> R.drawable.chanukka3
        "chanukka4" -> R.drawable.chanukka4
        "chanukka5" -> R.drawable.chanukka5
        "chanukka6" -> R.drawable.chanukka6
        "chanukka7" -> R.drawable.chanukka7
        "chanukka8" -> R.drawable.chanukka8
        else -> 0
    }
}
