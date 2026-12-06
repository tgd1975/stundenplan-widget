package de.stundenplanwidget.app

import android.app.Activity
import android.appwidget.AppWidgetManager
import android.content.Intent
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.view.View
import android.widget.Button
import android.widget.LinearLayout
import android.widget.RadioButton
import android.widget.RadioGroup
import android.widget.TextView
import de.stundenplanwidget.app.core.Present
import de.stundenplanwidget.app.core.Rules
import de.stundenplanwidget.app.core.WidgetKind
import de.stundenplanwidget.app.core.WidgetSpec

/**
 * Einrichtung eines Widgets (beim Hinzufügen, über „Widget anpassen“ und das Zahnrad im Widget):
 * Kind wählen – „Alle“ oder ein bestimmtes –, beim Sammel-Widget zusätzlich den Start-Reiter.
 */
class WidgetConfigActivity : Activity() {
    private var widgetId = AppWidgetManager.INVALID_APPWIDGET_ID
    private var kind = WidgetKind.TIMETABLE
    private var selectedKid = WidgetSpec.ALL
    private var selectedSection = "timetable"
    private var shownKids: List<String>? = null
    private var refreshRequested = false
    private val kidValues = HashMap<Int, String>()
    private val handler = Handler(Looper.getMainLooper())
    private val poll = object : Runnable {
        override fun run() {
            build()
            if (Repository.isLoading(this@WidgetConfigActivity)) handler.postDelayed(this, 1500)
        }
    }

    private lateinit var noAccounts: LinearLayout
    private lateinit var choice: LinearLayout
    private lateinit var kids: RadioGroup
    private lateinit var kidHint: TextView
    private lateinit var status: TextView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_widget_config)
        widgetId = intent?.getIntExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, AppWidgetManager.INVALID_APPWIDGET_ID)
            ?: AppWidgetManager.INVALID_APPWIDGET_ID
        // Zurück/Abbrechen beim Hinzufügen: Widget wird nicht angelegt
        setResult(RESULT_CANCELED, resultIntent())
        if (widgetId == AppWidgetManager.INVALID_APPWIDGET_ID) {
            finish()
            return
        }
        kind = Widgets.kindOf(this, widgetId) ?: WidgetKind.TIMETABLE
        val spec = WidgetPrefs.load(this, widgetId)
        selectedKid = spec.kid
        selectedSection = spec.section

        noAccounts = v(R.id.no_accounts)
        choice = v(R.id.choice)
        kids = v(R.id.kids)
        kidHint = v(R.id.kid_hint)
        status = v(R.id.status)

        v<TextView>(R.id.heading).text = "Widget „${kind.title}“"
        v<TextView>(R.id.subtitle).text = when (kind) {
            WidgetKind.TIMETABLE -> "Heutiger Schultag – nach der letzten Stunde der nächste."
            WidgetKind.HOMEWORK -> "Offene Hausübungen nach Fälligkeit, danach erledigte."
            WidgetKind.EXAMS -> "Tests und Schularbeiten der nächsten sechs Wochen."
            WidgetKind.CLASSREG -> "Abwesenheiten, Verspätungen und Einträge der letzten 30 Tage."
            WidgetKind.COMBINED -> "Stundenplan, Hausübungen, Tests und Klassenbuch – mit Reitern zum Umschalten."
            WidgetKind.OVERVIEW -> "Das Wichtigste: Nachrichten, Änderungen, Tests, fällige Hausübungen, Klassenbuch."
        }
        kidHint.text = if (kind == WidgetKind.OVERVIEW)
            "„Alle zusammen“ zeigt das Wichtigste aller Kinder in einer Liste, jeweils mit Vorname."
        else "Bei „Alle“ wechselst du im Widget mit ◀ ▶ oder durch Tippen auf den Namen zwischen den Kindern."

        if (kind == WidgetKind.COMBINED) {
            v<LinearLayout>(R.id.section_box).visibility = View.VISIBLE
            val group = v<RadioGroup>(R.id.sections)
            val ids = HashMap<Int, String>()
            for (section in Rules.SECTIONS) {
                val rb = RadioButton(this)
                rb.id = View.generateViewId()
                rb.text = Rules.SECTION_TITLES[section]
                group.addView(rb)
                ids[rb.id] = section
                if (section == selectedSection) group.check(rb.id)
            }
            group.setOnCheckedChangeListener { _, id -> ids[id]?.let { selectedSection = it } }
        }
        kids.setOnCheckedChangeListener { _, id -> kidValues[id]?.let { selectedKid = it } }

        v<Button>(R.id.open_settings).setOnClickListener { startActivity(Intent(this, AccountActivity::class.java)) }
        v<Button>(R.id.manage).setOnClickListener { startActivity(Intent(this, SettingsActivity::class.java)) }
        v<Button>(R.id.cancel).setOnClickListener { finish() }
        v<Button>(R.id.done).setOnClickListener { done() }
    }

    override fun onResume() {
        super.onResume()
        if (widgetId == AppWidgetManager.INVALID_APPWIDGET_ID) return
        handler.removeCallbacks(poll)
        poll.run()
    }

    override fun onPause() {
        handler.removeCallbacks(poll)
        super.onPause()
    }

    private fun <T : View> v(id: Int): T = findViewById<T>(id)!!

    private fun resultIntent() = Intent().putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, widgetId)

    /** Kinderliste (neu) aufbauen – nach dem Einrichten eines Zugangs oder wenn Daten eintreffen. */
    private fun build() {
        val cfg = Settings.load(this)
        noAccounts.visibility = if (cfg.isComplete) View.GONE else View.VISIBLE
        choice.visibility = if (cfg.isComplete) View.VISIBLE else View.GONE
        val all = Present.allKids(Repository.views(this, cfg), cfg.aliases)
        val loading = Repository.isLoading(this)
        status.text = when {
            !cfg.isComplete -> ""
            all.isNotEmpty() -> ""
            loading -> "Kinder werden geladen …"
            else -> "Noch keine Daten geladen – „Alle“ passt immer; einzelne Kinder erscheinen nach dem Laden."
        }
        status.visibility = if (status.text.isNullOrEmpty()) View.GONE else View.VISIBLE
        if (cfg.isComplete && all.isEmpty() && !loading && !refreshRequested) {
            refreshRequested = true
            Scheduler.refreshIfStale(this)
            if (Repository.isLoading(this)) handler.postDelayed(poll, 1500)
        }

        val keys = all.map { it.key + "=" + it.name }
        if (keys == shownKids) return
        shownKids = keys
        kids.setOnCheckedChangeListener(null)
        kids.removeAllViews()
        kidValues.clear()
        fun add(label: String, value: String) {
            val rb = RadioButton(this)
            rb.id = View.generateViewId()
            rb.text = label
            kids.addView(rb)
            kidValues[rb.id] = value
        }
        add(if (kind == WidgetKind.OVERVIEW) "Alle zusammen" else "Alle (wechselbar)", WidgetSpec.ALL)
        val multiAccount = cfg.complete.size > 1
        for (k in all) {
            val extra = listOfNotNull(
                k.data.child.className.takeIf { it.isNotEmpty() },
                cfg.account(k.accountId)?.label?.takeIf { multiAccount },
            ).joinToString(" · ")
            add(if (extra.isNotEmpty()) "${k.name} ($extra)" else k.name, k.key)
        }
        val isAll = WidgetSpec(selectedKid).isAll
        if (!isAll && all.none { it.key == selectedKid }) add("Bisherige Auswahl (Kind derzeit nicht gefunden)", selectedKid)
        val checked = kidValues.entries.firstOrNull { if (isAll) it.value == WidgetSpec.ALL else it.value == selectedKid }?.key
        if (checked != null) kids.check(checked)
        kids.setOnCheckedChangeListener { _, id -> kidValues[id]?.let { selectedKid = it } }
    }

    private fun done() {
        val old = WidgetPrefs.load(this, widgetId)
        val kid = if (WidgetSpec(selectedKid).isAll) WidgetSpec.ALL else selectedKid
        WidgetPrefs.save(this, widgetId, WidgetSpec(kid, if (kid == old.kid) old.index else 0, selectedSection))
        WidgetRenderer.renderOne(this, widgetId, kind)
        Scheduler.ensurePeriodic(this)
        Scheduler.refreshIfStale(this)
        val ctx = applicationContext
        CrashLog.thread(ctx, "Widgets zeichnen (Widget eingerichtet)") { WidgetRenderer.renderAll(ctx) }   // setzt auch den nächsten Weckzeitpunkt
        setResult(RESULT_OK, resultIntent())
        finish()
    }
}
