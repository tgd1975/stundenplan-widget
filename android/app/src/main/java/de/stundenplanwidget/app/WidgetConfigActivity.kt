package de.stundenplanwidget.app

import android.app.Activity
import android.appwidget.AppWidgetManager
import android.content.Intent
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.view.View
import android.widget.Button
import android.widget.CheckBox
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
 * Kind wählen – „Alle“ oder ein bestimmtes –, beim Sammel-Widget zusätzlich seine Bereiche und die Darstellung (Liste oder Reiter).
 */
class WidgetConfigActivity : Activity() {
    private var widgetId = AppWidgetManager.INVALID_APPWIDGET_ID
    private var kind = WidgetKind.TIMETABLE
    private var selectedKid = WidgetSpec.ALL
    private var selectedSection = "timetable"
    private val selectedTabs = LinkedHashSet<String>()
    private var selectedLayout = WidgetSpec.LIST
    private var shownKids: List<String>? = null
    private var refreshRequested = false
    private val kidValues = HashMap<Int, String>()
    private val handler = Handler(Looper.getMainLooper())
    private val poll = object : Runnable {
        override fun run() {
            CrashLog.guard(this@WidgetConfigActivity, "Widget einrichten (anzeigen)") {   // liest Zugänge und Kinder: Fehler nur in den Bericht (SI-7)
                build()
                if (Repository.isLoading(this@WidgetConfigActivity)) handler.postDelayed(this, 1500)
            }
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
        selectedTabs += spec.shownTabs
        selectedLayout = if (spec.isTabs) WidgetSpec.TABS else WidgetSpec.LIST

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
            WidgetKind.CLASSREG -> "Klassenbucheinträge der letzten 30 Tage."
            WidgetKind.ABSENCES -> "Abwesenheiten und Verspätungen der letzten 30 Tage."
            WidgetKind.MESSAGES -> "Nachrichten des Tages und Mitteilungen – ungelesene immer, gelesene der letzten 30 Tage."
            WidgetKind.COMBINED -> "Mehrere Bereiche an einem Platz, als Liste oder mit Reitern – du wählst, welche."
            WidgetKind.OVERVIEW -> "Das Wichtigste: Nachrichten, Änderungen, Tests, fällige Hausübungen, Klassenbucheinträge, Abwesenheiten."
        }
        kidHint.text = when (kind) {
            WidgetKind.OVERVIEW -> "„Alle zusammen“ zeigt das Wichtigste aller Kinder in einer Liste, jeweils mit Vorname."
            WidgetKind.MESSAGES -> "Mitteilungen gehören zum WebUntis-Zugang: ein Kind wählt dessen Zugang, „Alle zusammen“ zeigt alle Zugänge."
            else -> "Bei „Alle“ wechselst du im Widget mit ◀ ▶ oder durch Tippen auf den Namen zwischen den Kindern."
        }

        if (kind == WidgetKind.COMBINED) {
            v<LinearLayout>(R.id.section_box).visibility = View.VISIBLE
            val layoutChoice = v<RadioGroup>(R.id.layout_choice)
            layoutChoice.check(if (selectedLayout == WidgetSpec.TABS) R.id.layout_tabs else R.id.layout_list)
            layoutChoice.setOnCheckedChangeListener { _, id ->
                selectedLayout = if (id == R.id.layout_tabs) WidgetSpec.TABS else WidgetSpec.LIST
            }
            val box = v<LinearLayout>(R.id.sections)
            for (section in Rules.SECTIONS) {
                val cb = CheckBox(this)
                cb.text = Rules.SECTION_TITLES[section]
                cb.isChecked = section in selectedTabs
                cb.setOnCheckedChangeListener { b, on ->
                    if (on) selectedTabs += section
                    else if (selectedTabs.size > 1) selectedTabs -= section
                    else b.isChecked = true   // mindestens ein Bereich
                }
                box.addView(cb)
            }
        }
        kids.setOnCheckedChangeListener { _, id -> kidValues[id]?.let { selectedKid = it } }

        v<Button>(R.id.open_settings).setOnClickListener { startActivity(Intent(this, AccountActivity::class.java)) }
        v<Button>(R.id.manage).setOnClickListener { startActivity(Intent(this, SettingsActivity::class.java)) }
        v<Button>(R.id.cancel).setOnClickListener { finish() }
        v<Button>(R.id.done).setOnClickListener { CrashLog.guard(this, "Widget einrichten (fertig)") { done() } }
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
        add(if (kind == WidgetKind.OVERVIEW || kind == WidgetKind.MESSAGES) "Alle zusammen" else "Alle (wechselbar)", WidgetSpec.ALL)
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
        val tabs = Rules.SECTIONS.filter { it in selectedTabs }
        WidgetPrefs.save(this, widgetId, WidgetSpec(kid, if (kid == old.kid) old.index else 0, selectedSection,
            if (tabs == Rules.SECTIONS) emptyList() else tabs, selectedLayout))
        WidgetRenderer.renderOne(this, widgetId, kind)
        Scheduler.ensurePeriodic(this)
        Scheduler.refreshIfStale(this)
        val ctx = applicationContext
        CrashLog.thread(ctx, "Widgets zeichnen (Widget eingerichtet)") { WidgetRenderer.renderAll(ctx) }   // setzt auch den nächsten Weckzeitpunkt
        setResult(RESULT_OK, resultIntent())
        finish()
    }
}
