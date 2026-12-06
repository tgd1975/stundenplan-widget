package de.stundenplanwidget.app

import android.appwidget.AppWidgetManager
import android.content.Context
import android.content.Intent
import android.view.View
import android.widget.RemoteViews
import android.widget.RemoteViewsService
import de.stundenplanwidget.app.core.Accent
import de.stundenplanwidget.app.core.Row
import de.stundenplanwidget.app.core.RowType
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

        override fun onCreate() {}
        override fun onDestroy() {}
        override fun onDataSetChanged() {
            rows = try {
                WidgetRenderer.screen(ctx, WidgetRenderer.env(ctx), id, kind).rows
            } catch (e: Throwable) {
                CrashLog.record(ctx, "Widget-Liste ${kind.name}", e, fatal = false)
                emptyList()
            }
        }
        override fun getCount() = rows.size
        override fun getLoadingView(): RemoteViews? = null
        override fun getViewTypeCount() = 4   // row, row_faded, item, item_faded
        override fun getItemId(position: Int) = position.toLong()
        override fun hasStableIds() = false
        override fun getViewAt(position: Int): RemoteViews =
            try {
                rows.getOrNull(position)?.let { RowViews.build(ctx, it) } ?: RemoteViews(ctx.packageName, R.layout.item)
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
    fun build(ctx: Context, row: Row): RemoteViews {
        val rv = if (row.type == RowType.LESSON) lesson(ctx, row) else item(ctx, row)
        rv.setOnClickFillInIntent(R.id.row, Intent().putExtra(OpenUntisActivity.EXTRA_ACCOUNT, row.accountId))
        return rv
    }

    private fun text(row: String, accent: Accent, strike: Boolean = false) = WidgetRenderer.styled(row, accent.argb, strike = strike)

    /** Stunde: Nummer | Beginn/Ende | Fach/Detail | Raum/Markierung. */
    private fun lesson(ctx: Context, r: Row): RemoteViews {
        val rv = RemoteViews(ctx.packageName, if (r.faded) R.layout.row_faded else R.layout.row)
        rv.setInt(R.id.row, "setBackgroundResource", if (r.current) R.drawable.row_current else 0)
        rv.setInt(R.id.bar, "setBackgroundColor", r.bar.argb)
        if (r.period != null) {
            rv.setTextViewText(R.id.period, r.period)
            rv.setViewVisibility(R.id.period, View.VISIBLE)
        } else {
            rv.setViewVisibility(R.id.period, View.GONE)
        }
        rv.setTextViewText(R.id.start, r.start)
        rv.setTextViewText(R.id.end, r.end)
        rv.setTextViewText(R.id.subject, text(r.title, Accent.NONE, r.strike))
        rv.setTextViewText(R.id.room, text(r.right, r.rightAccent))
        rv.setTextViewText(R.id.detail, text(r.detail, r.detailAccent))
        if (r.pill.isNotEmpty()) {
            rv.setTextViewText(R.id.pill, r.pill)
            rv.setTextColor(R.id.pill, r.pillAccent.argb)
            rv.setInt(R.id.pill, "setBackgroundResource", when (r.pillAccent) {
                Accent.RED -> R.drawable.pill_red
                Accent.PURPLE -> R.drawable.pill_purple
                else -> R.drawable.pill_orange
            })
            rv.setViewVisibility(R.id.pill, View.VISIBLE)
        } else {
            rv.setViewVisibility(R.id.pill, View.GONE)
        }
        return rv
    }

    /** Eintrag: links (Datum/Name) | Titel … rechts / Detail. */
    private fun item(ctx: Context, r: Row): RemoteViews {
        val rv = RemoteViews(ctx.packageName, if (r.faded) R.layout.item_faded else R.layout.item)
        rv.setInt(R.id.bar, "setBackgroundColor", r.bar.argb)
        rv.setTextViewText(R.id.left, text(r.left, r.leftAccent))
        rv.setViewVisibility(R.id.left, if (r.left.isNotEmpty()) View.VISIBLE else View.GONE)
        rv.setTextViewText(R.id.subject, text(r.title, Accent.NONE, r.strike))
        rv.setTextViewText(R.id.room, text(r.right, r.rightAccent))
        rv.setViewVisibility(R.id.room, if (r.right.isNotEmpty()) View.VISIBLE else View.GONE)
        rv.setTextViewText(R.id.detail, text(r.detail, r.detailAccent))
        rv.setViewVisibility(R.id.detail, if (r.detail.isNotEmpty()) View.VISIBLE else View.GONE)
        return rv
    }
}
