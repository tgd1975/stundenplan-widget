package de.stundenplanwidget.app

import android.appwidget.AppWidgetManager
import android.content.Context
import android.content.Intent
import android.os.Build
import android.view.View
import android.widget.RemoteViews
import android.widget.RemoteViewsService
import de.stundenplanwidget.app.core.Accent
import de.stundenplanwidget.app.core.Row
import de.stundenplanwidget.app.core.RowType
import de.stundenplanwidget.app.core.ThemeState
import de.stundenplanwidget.app.core.WidgetKind

/** Listeninhalt aller Widget-Arten. Jedes Widget bindet mit eigenen Intent-Daten (siehe WidgetRenderer). */
class WidgetListService : RemoteViewsService() {
    override fun onGetViewFactory(intent: Intent): RemoteViewsFactory = Factory(
        applicationContext,
        intent.getIntExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, AppWidgetManager.INVALID_APPWIDGET_ID),
        WidgetKind.of(intent.getStringExtra(EXTRA_KIND)) ?: WidgetKind.TIMETABLE,
    )

    private class Factory(val ctx: Context, val id: Int, val kind: WidgetKind) : RemoteViewsFactory {
        private var rows: List<Row> = emptyList()
        private var theme = ThemeState("standard")

        override fun onCreate() {}
        override fun onDestroy() {}
        override fun onDataSetChanged() {
            rows = try {
                // Das Ergebnis des letzten Zeichnens (ein Ergebnis je Durchlauf); frischer Prozess: selbst rechnen
                (WidgetRenderer.takeScreen(id) ?: WidgetRenderer.screen(ctx, WidgetRenderer.env(ctx), id, kind))
                    .also { theme = it.theme }.rows
            } catch (e: Throwable) {
                CrashLog.record(ctx, "Widget-Liste ${kind.name}", e, fatal = false)
                emptyList()
            }
        }
        override fun getCount() = rows.size
        override fun getLoadingView(): RemoteViews? = null
        override fun getViewTypeCount() = WidgetRenderer.LIST_VIEW_TYPES
        override fun getItemId(position: Int) = position.toLong()
        override fun hasStableIds() = false
        override fun getViewAt(position: Int): RemoteViews =
            try {
                rows.getOrNull(position)?.let { RowViews.build(ctx, it, theme) } ?: RemoteViews(ctx.packageName, R.layout.item)
            } catch (e: Throwable) {
                CrashLog.record(ctx, "Widget-Zeile ${kind.name}", e, fatal = false)
                RemoteViews(ctx.packageName, R.layout.item)
            }
    }

    companion object {
        const val EXTRA_KIND = "kind"
    }
}

object RowViews {
    fun build(ctx: Context, row: Row, theme: ThemeState = ThemeState("standard")): RemoteViews {
        val dark = theme.isAlwaysDark
        if (row.type == RowType.SECTION || row.type == RowType.MORE || row.type == RowType.NOTE) return text(ctx, row, theme)
        val rv = when (row.type) {
            RowType.LESSON -> lesson(ctx, row, dark)
            RowType.NEXT -> next(ctx, row, dark)
            else -> item(ctx, row, dark)
        }
        accent(ctx, rv, row, theme)
        rv.setOnClickFillInIntent(R.id.row, Intent().putExtra(OpenUntisActivity.EXTRA_ACCOUNT, row.accountId))
        return rv
    }

    /**
     * Überschrift eines Abschnitts (Sammel als Liste), „+ N weitere“ und Hinweis. Die Überschrift steht in accent,
     * bei einer Farbvorlage im Akzent des Designs; Hinweise in muted, Fehler in cancel.
     */
    private fun text(ctx: Context, r: Row, theme: ThemeState): RemoteViews {
        val dark = theme.isAlwaysDark
        val rv = RemoteViews(ctx.packageName, if (r.type == RowType.SECTION) R.layout.section else R.layout.note)
        rv.setTextViewText(R.id.subject, r.title)
        if (r.type == RowType.SECTION && r.titleAccent == Accent.NONE) {
            Stil.text(ctx, rv, R.id.subject, R.color.ink, dark)   // Überschrift von „Nächste Stunde“: fett in ink
        } else if (r.type == RowType.SECTION) {
            if (!theme.isVivid) Stil.text(ctx, rv, R.id.subject, R.color.accent, dark)
            else if (Build.VERSION.SDK_INT >= 31)
                rv.setColorInt(R.id.subject, "setTextColor", theme.palette(false).accentArgb, theme.palette(true).accentArgb)
            else rv.setTextColor(R.id.subject, theme.palette(WidgetRenderer.isDark(ctx)).accentArgb)
        } else {
            Stil.text(ctx, rv, R.id.subject, Stil.color(r.titleAccent, R.color.muted), dark)
        }
        rv.setOnClickFillInIntent(R.id.row, Intent().putExtra(OpenUntisActivity.EXTRA_ACCOUNT, r.accountId))
        return rv
    }

    /**
     * Farben einer Zeile setzen; jede Zeile setzt alle, damit beim Wiederverwenden keine Farbe
     * hängen bleibt. Bei einer ausgegrauten Zeile (`faded`) ist alles `faded`, was keinen Status trägt – Fach,
     * Balken und Pill eines Entfalls behalten ihr Rot (RFE-3).
     */
    private fun color(ctx: Context, rv: RemoteViews, r: Row, viewId: Int, accent: Accent, default: Int, dark: Boolean) {
        Stil.text(ctx, rv, viewId, if (accent == Accent.NONE && r.faded) R.color.faded else Stil.color(accent, default), dark)
    }

    private fun bar(rv: RemoteViews, accent: Accent) {
        val res = Stil.bar(accent)
        if (res != 0) rv.setImageViewResource(R.id.bar, res)
        rv.setViewVisibility(R.id.bar, if (res != 0) View.VISIBLE else View.INVISIBLE)   // ohne Status kein Balken
    }

    /**
     * Farbvorlage: was sonst `accent` ist (Balken und Uhrzeit der laufenden Stunde, Nachrichten), in ihrem Akzent;
     * die laufende Stunde liegt auf ihrem `now`.
     * Der Filter wird auch ohne Vorlage gesetzt (0 = keiner), weil Zeilen wiederverwendet werden.
     */
    private fun accent(ctx: Context, rv: RemoteViews, r: Row, theme: ThemeState) {
        val bar = theme.isVivid && r.bar == Accent.BLUE
        // Goth: auch die Statusbalken mit den dunklen Werten
        val status = if (!theme.isAlwaysDark || r.bar == Accent.NONE) 0 else Stil.night(ctx).getColor(Stil.color(r.bar, 0))
        val light = if (bar) theme.palette(false).accentArgb else status
        val night = if (bar) theme.palette(true).accentArgb else status
        if (Build.VERSION.SDK_INT >= 31) rv.setColorInt(R.id.bar, "setColorFilter", light, night)
        else rv.setInt(R.id.bar, "setColorFilter", if (WidgetRenderer.isDark(ctx)) night else light)
        if (!theme.isVivid) return
        if ((r.type == RowType.LESSON || r.type == RowType.NEXT) && r.current)
            rv.setInt(R.id.row, "setBackgroundResource", Themes.current(theme.key))
        if (r.faded) return
        val texts = when (r.type) {
            RowType.LESSON -> listOfNotNull(R.id.start.takeIf { r.current }, R.id.end.takeIf { r.current && !r.compact })
            RowType.NEXT -> emptyList()   // „Jetzt“ ist gedämpft wie die anderen Beschriftungen, next.xml hat kein Symbol
            else -> listOfNotNull(R.id.left.takeIf { r.leftAccent == Accent.BLUE }, R.id.icon.takeIf { r.iconAccent == Accent.BLUE })
        }
        for (view in texts) {
            if (Build.VERSION.SDK_INT >= 31)
                rv.setColorInt(view, "setTextColor", theme.palette(false).accentArgb, theme.palette(true).accentArgb)
            else rv.setTextColor(view, theme.palette(WidgetRenderer.isDark(ctx)).accentArgb)
        }
    }

    /** Stunde: Balken | Nummer | Beginn/Ende | Fach/Detail | Raum/Pill; kompakt (row_compact): Balken | Nummer | Beginn–Ende | Fach | Pill | Raum. */
    private fun lesson(ctx: Context, r: Row, dark: Boolean): RemoteViews {
        val rv = RemoteViews(ctx.packageName, if (r.compact) R.layout.row_compact else R.layout.row)
        rv.setInt(R.id.row, "setBackgroundResource", if (r.current) R.drawable.row_current else 0)
        bar(rv, r.bar)
        if (r.period != null) {
            rv.setTextViewText(R.id.period, r.period)
            color(ctx, rv, r, R.id.period, Accent.NONE, R.color.ink, dark)
            rv.setViewVisibility(R.id.period, View.VISIBLE)
        } else {
            rv.setViewVisibility(R.id.period, View.GONE)
        }
        rv.setTextViewText(R.id.start, r.start)
        val time = if (r.current) Accent.BLUE else Accent.NONE   // laufende Stunde: Uhrzeit in accent
        color(ctx, rv, r, R.id.start, time, R.color.muted, dark)
        if (!r.compact) {   // kompakt: Beginn und Ende stehen zusammen in start, es gibt weder end noch detail
            rv.setTextViewText(R.id.end, r.end)
            color(ctx, rv, r, R.id.end, time, R.color.muted, dark)
        }
        rv.setTextViewText(R.id.subject, WidgetRenderer.styled(r.title, 0, strike = r.strike))
        color(ctx, rv, r, R.id.subject, r.titleAccent, R.color.ink, dark)
        rv.setTextViewText(R.id.room, r.right)
        color(ctx, rv, r, R.id.room, r.rightAccent, R.color.muted, dark)
        if (!r.compact) {
            rv.setTextViewText(R.id.detail, r.detail)
            color(ctx, rv, r, R.id.detail, r.detailAccent, R.color.muted, dark)
        }
        val pill = Stil.pill(r.pillAccent, dark)
        if (r.pill.isNotEmpty() && pill != 0) {
            rv.setTextViewText(R.id.pill, r.pill)
            Stil.text(ctx, rv, R.id.pill, R.color.on_status, dark)
            rv.setInt(R.id.pill, "setBackgroundResource", pill)
            rv.setViewVisibility(R.id.pill, View.VISIBLE)
        } else {
            rv.setViewVisibility(R.id.pill, View.GONE)
        }
        return rv
    }

    /**
     * „Nächste Stunde“ (next.xml): Balken | Beschriftung | Fach Lehrkraft … Raum / Zeit / Änderung. Die laufende Stunde liegt auf
     * dem Hintergrund der Zeile (row_current), ein Entfall steht durchgestrichen und rot mit „✗ Entfall“ rechts, eine Änderung
     * mit Zeichen und Wort in change (Grundsatz 3: nie nur Farbe).
     */
    private fun next(ctx: Context, r: Row, dark: Boolean): RemoteViews {
        val rv = RemoteViews(ctx.packageName, R.layout.next)
        rv.setInt(R.id.row, "setBackgroundResource", if (r.current) R.drawable.row_current else 0)
        bar(rv, r.bar)
        rv.setTextViewText(R.id.left, r.left)
        rv.setViewVisibility(R.id.left, if (r.left.isNotEmpty()) View.VISIBLE else View.GONE)
        color(ctx, rv, r, R.id.left, r.leftAccent, R.color.muted, dark)
        rv.setTextViewText(R.id.subject, WidgetRenderer.styled(r.title, 0, strike = r.strike))
        color(ctx, rv, r, R.id.subject, r.titleAccent, R.color.ink, dark)
        rv.setTextViewText(R.id.extra, r.extra)
        rv.setViewVisibility(R.id.extra, if (r.extra.isNotEmpty()) View.VISIBLE else View.GONE)
        color(ctx, rv, r, R.id.extra, Accent.NONE, R.color.muted, dark)
        rv.setTextViewText(R.id.room, r.right)
        rv.setViewVisibility(R.id.room, if (r.right.isNotEmpty()) View.VISIBLE else View.GONE)
        color(ctx, rv, r, R.id.room, r.rightAccent, R.color.muted, dark)
        rv.setTextViewText(R.id.detail, r.detail)
        rv.setViewVisibility(R.id.detail, if (r.detail.isNotEmpty()) View.VISIBLE else View.GONE)
        color(ctx, rv, r, R.id.detail, Accent.NONE, R.color.muted, dark)
        rv.setTextViewText(R.id.note, r.note)
        rv.setViewVisibility(R.id.note, if (r.note.isNotEmpty()) View.VISIBLE else View.GONE)
        color(ctx, rv, r, R.id.note, r.noteAccent, R.color.change, dark)
        return rv
    }

    /** Eintrag: Balken | links (Datum/Name) | Symbol | Titel … rechts / Detail. */
    private fun item(ctx: Context, r: Row, dark: Boolean): RemoteViews {
        val rv = RemoteViews(ctx.packageName, R.layout.item)
        bar(rv, r.bar)
        rv.setTextViewText(R.id.left, r.left)
        rv.setViewVisibility(R.id.left, if (r.left.isNotEmpty()) View.VISIBLE else View.GONE)
        color(ctx, rv, r, R.id.left, r.leftAccent, R.color.muted, dark)
        rv.setTextViewText(R.id.icon, Stil.symbol(r.icon))
        rv.setViewVisibility(R.id.icon, if (r.icon.isNotEmpty()) View.VISIBLE else View.GONE)
        color(ctx, rv, r, R.id.icon, r.iconAccent, R.color.muted, dark)
        rv.setTextViewText(R.id.subject, WidgetRenderer.styled(r.title, 0, strike = r.strike))
        color(ctx, rv, r, R.id.subject, r.titleAccent, R.color.ink, dark)
        rv.setTextViewText(R.id.room, r.right)
        rv.setViewVisibility(R.id.room, if (r.right.isNotEmpty()) View.VISIBLE else View.GONE)
        color(ctx, rv, r, R.id.room, r.rightAccent, R.color.muted, dark)
        rv.setTextViewText(R.id.detail, r.detail)
        rv.setViewVisibility(R.id.detail, if (r.detail.isNotEmpty()) View.VISIBLE else View.GONE)
        color(ctx, rv, r, R.id.detail, r.detailAccent, R.color.muted, dark)
        return rv
    }
}
