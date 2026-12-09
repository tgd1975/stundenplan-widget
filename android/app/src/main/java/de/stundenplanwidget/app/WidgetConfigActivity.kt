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
import de.stundenplanwidget.app.core.Section
import de.stundenplanwidget.app.core.Texte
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
    private var selectedSection = Section.TIMETABLE.key
    private val selectedTabs = LinkedHashSet<Section>()
    private var selectedLayout = WidgetSpec.LIST
    private var selectedCompact = false
    private var selectedOverdue = false
    private var configured = false
    private var shownKids: List<String>? = null
    private var refreshRequested = false
    private val kidValues = HashMap<Int, String>()
    private val handler = Handler(Looper.getMainLooper())
    private val poll = object : Runnable {
        override fun run() {
            CrashLog.guard(this@WidgetConfigActivity, Texte.widgetEinrichten + " (anzeigen)") {   // liest Zugänge und Kinder: Fehler nur in den Bericht (SI-7)
                build()
                if (Repository.isLoading(this@WidgetConfigActivity)) handler.postDelayed(this, 1500)
            }
        }
    }

    private lateinit var noAccounts: LinearLayout
    private lateinit var choice: LinearLayout
    private lateinit var kids: RadioGroup
    private lateinit var kidBox: LinearLayout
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
        selectedCompact = spec.compact
        selectedOverdue = spec.overdue
        configured = WidgetPrefs.isConfigured(this, widgetId)

        noAccounts = v(R.id.no_accounts)
        choice = v(R.id.choice)
        kids = v(R.id.kids)
        kidBox = v(R.id.kid_box)
        kidHint = v(R.id.kid_hint)
        status = v(R.id.status)

        v<TextView>(R.id.heading).text = Texte.widgetEinrichtenTitel(kind.title)
        v<TextView>(R.id.subtitle).text = when (kind) {
            WidgetKind.TIMETABLE -> Texte.widgetartStundenplanInfo
            WidgetKind.HOMEWORK -> Texte.widgetartHausuebungenInfo
            WidgetKind.EXAMS -> Texte.widgetartTestsInfo
            WidgetKind.CLASSREG -> Texte.widgetartKlassenbuchInfo
            WidgetKind.ABSENCES -> Texte.widgetartAbwesenheitenInfo
            WidgetKind.MESSAGES -> Texte.widgetartMitteilungenInfo
            WidgetKind.COMBINED -> Texte.widgetartSammelInfo
            WidgetKind.OVERVIEW -> Texte.widgetartUebersichtInfo
        }
        kidHint.text = when (kind) {
            WidgetKind.OVERVIEW -> Texte.hinweisKindAlleZusammenUebersicht
            WidgetKind.MESSAGES -> Texte.einstKindMitteilungenHinweis
            else -> Texte.hinweisKindAlleWechseln
        }

        if (kind == WidgetKind.TIMETABLE || kind == WidgetKind.COMBINED) {
            val cb = v<CheckBox>(R.id.compact)
            cb.visibility = View.VISIBLE
            cb.isChecked = selectedCompact
            cb.setOnCheckedChangeListener { _, on -> selectedCompact = on }
        }
        if (kind == WidgetKind.HOMEWORK || kind == WidgetKind.COMBINED) {
            val cb = v<CheckBox>(R.id.overdue)
            cb.visibility = View.VISIBLE
            cb.isChecked = selectedOverdue
            cb.setOnCheckedChangeListener { _, on -> selectedOverdue = on }
        }
        if (kind == WidgetKind.COMBINED) {
            v<LinearLayout>(R.id.section_box).visibility = View.VISIBLE
            val layoutChoice = v<RadioGroup>(R.id.layout_choice)
            layoutChoice.check(if (selectedLayout == WidgetSpec.TABS) R.id.layout_tabs else R.id.layout_list)
            layoutChoice.setOnCheckedChangeListener { _, id ->
                selectedLayout = if (id == R.id.layout_tabs) WidgetSpec.TABS else WidgetSpec.LIST
            }
            val box = v<LinearLayout>(R.id.sections)
            for (section in Section.values()) {
                val cb = CheckBox(this)
                cb.text = section.title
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
        v<Button>(R.id.done).setOnClickListener { CrashLog.guard(this, Texte.widgetEinrichten + " (fertig)") { done() } }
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
            loading -> Texte.einstKinderLaden
            else -> Texte.einstKinderNochKeineDaten
        }
        status.visibility = if (status.text.isNullOrEmpty()) View.GONE else View.VISIBLE
        if (cfg.isComplete && all.isEmpty() && !loading && !refreshRequested) {
            refreshRequested = true
            Scheduler.refreshIfStale(this)
            if (Repository.isLoading(this)) handler.postDelayed(poll, 1500)
        }

        // genau ein Kind: keine Auswahl; ein neues Widget bekommt es fest, ein eingerichtetes behält seine Wahl (auch „alle“)
        val kidKeys = all.map { it.key }
        kidBox.visibility = if (Rules.kidChoiceShown(kidKeys)) View.VISIBLE else View.GONE
        if (!configured && !Rules.kidChoiceShown(kidKeys)) selectedKid = Rules.kidForWidget(kidKeys)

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
        add(if (kind == WidgetKind.OVERVIEW || kind == WidgetKind.MESSAGES) Texte.einstKindAlleZusammen else Texte.einstKindAlleWechselbar, WidgetSpec.ALL)
        val multiAccount = cfg.complete.size > 1
        for (k in all) {
            val extra = listOfNotNull(
                k.data.child.className.takeIf { it.isNotEmpty() },
                cfg.account(k.accountId)?.label?.takeIf { multiAccount },
            ).joinToString(" · ")
            add(if (extra.isNotEmpty()) Texte.einstKindMitZusatz(k.name, extra) else k.name, k.key)
        }
        val isAll = WidgetSpec(selectedKid).isAll
        if (!isAll && all.none { it.key == selectedKid }) add(Texte.einstKindBisherigeAuswahl, selectedKid)
        val checked = kidValues.entries.firstOrNull { if (isAll) it.value == WidgetSpec.ALL else it.value == selectedKid }?.key
        if (checked != null) kids.check(checked)
        kids.setOnCheckedChangeListener { _, id -> kidValues[id]?.let { selectedKid = it } }
    }

    private fun done() {
        val old = WidgetPrefs.load(this, widgetId)
        val kid = if (WidgetSpec(selectedKid).isAll) WidgetSpec.ALL else selectedKid
        val tabs = Section.values().filter { it in selectedTabs }
        WidgetPrefs.save(this, widgetId, WidgetSpec(kid, if (kid == old.kid) old.index else 0, selectedSection,
            if (tabs.size == Section.values().size) emptyList() else tabs.map { it.key }, selectedLayout,
            compact = selectedCompact && (kind == WidgetKind.TIMETABLE || kind == WidgetKind.COMBINED),
            overdue = selectedOverdue && (kind == WidgetKind.HOMEWORK || kind == WidgetKind.COMBINED)))
        WidgetRenderer.renderOne(this, widgetId, kind)
        Scheduler.ensurePeriodic(this)
        Scheduler.refreshIfStale(this)
        val ctx = applicationContext
        CrashLog.thread(ctx, "Widgets zeichnen (Widget eingerichtet)") { WidgetRenderer.renderAll(ctx) }   // setzt auch den nächsten Weckzeitpunkt
        setResult(RESULT_OK, resultIntent())
        finish()
    }
}
