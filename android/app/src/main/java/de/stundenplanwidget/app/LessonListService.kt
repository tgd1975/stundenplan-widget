package de.stundenplanwidget.app

import android.content.Context
import android.content.Intent
import android.text.SpannableString
import android.text.Spanned
import android.text.style.StrikethroughSpan
import android.view.View
import android.widget.RemoteViews
import android.widget.RemoteViewsService
import java.time.LocalDateTime

class LessonListService : RemoteViewsService() {
    override fun onGetViewFactory(intent: Intent): RemoteViewsFactory = Factory(applicationContext)

    private class Factory(val ctx: Context) : RemoteViewsFactory {
        private var cfg = Config()
        private var view: DayView? = null
        private var now = LocalDateTime.now()

        override fun onCreate() {}
        override fun onDestroy() {}
        override fun onDataSetChanged() {
            cfg = Settings.load(ctx)
            now = LocalDateTime.now()
            view = if (cfg.isComplete) Timetable.pickDay(Repository.load(ctx, cfg).lessons, now) else null
        }
        override fun getCount() = view?.lessons?.size ?: 0
        override fun getLoadingView(): RemoteViews? = null
        override fun getViewTypeCount() = 2
        override fun getItemId(position: Int) = position.toLong()
        override fun hasStableIds() = false

        override fun getViewAt(position: Int): RemoteViews {
            val v = view
            val l = v?.lessons?.getOrNull(position) ?: return RemoteViews(ctx.packageName, R.layout.row)
            val nowMin = now.hour * 60 + now.minute
            val isNow = v.isToday && nowMin >= Timetable.minutes(l.start) && nowMin < Timetable.minutes(l.end)
            val past = v.isToday && nowMin >= Timetable.minutes(l.end)
            val faded = past || l.cancelled
            val rv = RemoteViews(ctx.packageName, if (faded) R.layout.row_faded else R.layout.row)

            rv.setInt(R.id.row, "setBackgroundResource", if (isNow) R.drawable.row_current else 0)
            val bar = when {
                l.cancelled -> WidgetRenderer.RED
                l.exam -> WidgetRenderer.PURPLE
                l.changed -> WidgetRenderer.ORANGE
                isNow -> WidgetRenderer.BLUE
                else -> 0
            }
            rv.setInt(R.id.bar, "setBackgroundColor", bar)

            val hasGrid = v.lessons.any { it.periodFrom.isNotEmpty() }
            if (hasGrid) {
                val p = if (l.periodTo.isEmpty() || l.periodTo == l.periodFrom) l.periodFrom else "${l.periodFrom}–${l.periodTo}"
                rv.setTextViewText(R.id.period, p)
                rv.setViewVisibility(R.id.period, View.VISIBLE)
            } else {
                rv.setViewVisibility(R.id.period, View.GONE)
            }
            rv.setTextViewText(R.id.start, Timetable.hhmm(l.start))
            rv.setTextViewText(R.id.end, Timetable.hhmm(l.end))

            val subject = if (cfg.shortNames) l.subject.ifEmpty { l.subjectLong } else l.subjectLong.ifEmpty { l.subject }
            rv.setTextViewText(R.id.subject, if (l.cancelled) strike(subject) else subject)

            rv.setTextViewText(R.id.room, l.room.ifEmpty { l.roomLong })
            if (l.roomChanged && !l.cancelled) rv.setTextColor(R.id.room, WidgetRenderer.ORANGE)

            val parts = ArrayList<String>()
            if (cfg.showTeacher) {
                var t = if (cfg.shortNames) l.teacher.ifEmpty { l.teacherLong } else l.teacherLong.ifEmpty { l.teacher }
                if (l.teacherChanged && l.teacherOrg.isNotEmpty()) t = (if (t.isNotEmpty()) "$t " else "") + "statt ${l.teacherOrg}"
                if (t.isNotEmpty()) parts += t
            }
            if (l.roomChanged && l.roomOrg.isNotEmpty()) parts += "Raum statt ${l.roomOrg}"
            if (l.info.isNotEmpty()) parts += l.info
            rv.setTextViewText(R.id.detail, parts.joinToString(" · "))
            if (l.changed && !l.cancelled && !past) rv.setTextColor(R.id.detail, WidgetRenderer.ORANGE)

            val pill = when {
                l.cancelled -> Triple("Entfall", WidgetRenderer.RED, R.drawable.pill_red)
                l.exam -> Triple("Prüfung", WidgetRenderer.PURPLE, R.drawable.pill_purple)
                l.teacherChanged -> Triple("Vertretung", WidgetRenderer.ORANGE, R.drawable.pill_orange)
                l.roomChanged -> Triple("Raum", WidgetRenderer.ORANGE, R.drawable.pill_orange)
                l.irregular -> Triple("Änderung", WidgetRenderer.ORANGE, R.drawable.pill_orange)
                else -> null
            }
            if (pill != null) {
                rv.setTextViewText(R.id.pill, pill.first)
                rv.setTextColor(R.id.pill, pill.second)
                rv.setInt(R.id.pill, "setBackgroundResource", pill.third)
                rv.setViewVisibility(R.id.pill, View.VISIBLE)
            } else {
                rv.setViewVisibility(R.id.pill, View.GONE)
            }
            rv.setOnClickFillInIntent(R.id.row, Intent())
            return rv
        }

        private fun strike(s: String): CharSequence =
            SpannableString(s).apply { setSpan(StrikethroughSpan(), 0, length, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE) }
    }
}
