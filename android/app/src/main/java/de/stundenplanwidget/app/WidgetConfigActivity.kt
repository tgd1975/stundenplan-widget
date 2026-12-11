package de.stundenplanwidget.app

import android.app.Activity
import android.appwidget.AppWidgetManager
import android.content.Intent
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.view.View
import android.widget.AdapterView
import android.widget.ArrayAdapter
import android.widget.Button
import android.widget.CheckBox
import android.widget.LinearLayout
import android.widget.RadioButton
import android.widget.RadioGroup
import android.widget.Spinner
import android.widget.TextView
import de.stundenplanwidget.app.core.Present
import de.stundenplanwidget.app.core.Rules
import de.stundenplanwidget.app.core.Section
import de.stundenplanwidget.app.core.Texte
import de.stundenplanwidget.app.core.WidgetKind
import de.stundenplanwidget.app.core.WidgetSpec

/**
 * Einrichtung eines Widgets (beim Hinzufügen, über „Widget anpassen“ und das Zahnrad im Widget):
 * Kind wählen – „Alle“ oder ein bestimmtes –, dazu die Einstellungen der Widget-Art und beim Sammel-Widget seine Bereiche.
 */
class WidgetConfigActivity : Activity() {
    private var widgetId = AppWidgetManager.INVALID_APPWIDGET_ID
    private var kind = WidgetKind.TIMETABLE
    private var selectedKid = WidgetSpec.ALL
    private val selectedSections = LinkedHashSet<Section>()
    private var selectedCompact = false
    private var selectedOverdue = false
    private var selectedHideExcused = Rules.HIDE_EXCUSED_DAYS
    private var selectedHideRead = Rules.HIDE_READ_DAYS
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
        selectedSections += spec.shownSections
        selectedCompact = spec.compact
        selectedOverdue = spec.overdue
        selectedHideExcused = spec.hideExcused
        selectedHideRead = spec.hideRead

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
            WidgetKind.NEXT -> Texte.widgetartNaechsteStundeInfo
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
        if (kind == WidgetKind.ABSENCES || kind == WidgetKind.COMBINED) {
            v<LinearLayout>(R.id.hide_excused_box).visibility = View.VISIBLE
            hideChoice(v(R.id.hide_excused), selectedHideExcused) { selectedHideExcused = it }
        }
        if (kind == WidgetKind.MESSAGES || kind == WidgetKind.COMBINED) {
            v<LinearLayout>(R.id.hide_read_box).visibility = View.VISIBLE
            hideChoice(v(R.id.hide_read), selectedHideRead) { selectedHideRead = it }
        }
        if (kind == WidgetKind.COMBINED) {
            v<LinearLayout>(R.id.section_box).visibility = View.VISIBLE
            val box = v<LinearLayout>(R.id.sections)
            for (section in Section.values()) {
                val cb = CheckBox(this)
                cb.text = section.title
                cb.isChecked = section in selectedSections
                cb.setOnCheckedChangeListener { b, on ->
                    if (on) selectedSections += section
                    else if (selectedSections.size > 1) selectedSections -= section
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

    /** Auswahl „… ausblenden“: nach 3, 7 oder 14 Tagen oder nie ([Rules.HIDE_CHOICES]). */
    private fun hideChoice(spinner: Spinner, days: Int, chosen: (Int) -> Unit) {
        val labels = Rules.HIDE_CHOICES.map { if (it > 0) Texte.einstAusblendenNach(it) else Texte.einstAusblendenNie }
        spinner.adapter = ArrayAdapter(this, android.R.layout.simple_spinner_item, labels)
            .apply { setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item) }
        spinner.setSelection(Rules.HIDE_CHOICES.indexOf(days))
        spinner.onItemSelectedListener = object : AdapterView.OnItemSelectedListener {
            override fun onItemSelected(parent: AdapterView<*>?, view: View?, position: Int, id: Long) = chosen(Rules.HIDE_CHOICES[position])
            override fun onNothingSelected(parent: AdapterView<*>?) = Unit
        }
    }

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

        // genau ein Kind: keine Auswahl; jedes Widget bekommt es fest (Rules.kidForWidget), auch ein eingerichtetes mit „alle“
        val kidKeys = all.map { it.key }
        kidBox.visibility = if (Rules.kidChoiceShown(kidKeys)) View.VISIBLE else View.GONE
        if (!Rules.kidChoiceShown(kidKeys)) selectedKid = Rules.kidForWidget(kidKeys)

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
        val sections = Section.values().filter { it in selectedSections }
        WidgetPrefs.save(this, widgetId, WidgetSpec(kid, if (kid == old.kid) old.index else 0,
            if (sections.size == Section.values().size) emptyList() else sections.map { it.key },
            compact = selectedCompact && (kind == WidgetKind.TIMETABLE || kind == WidgetKind.COMBINED),
            overdue = selectedOverdue && (kind == WidgetKind.HOMEWORK || kind == WidgetKind.COMBINED),
            hideExcused = selectedHideExcused, hideRead = selectedHideRead))
        WidgetRenderer.renderOne(this, widgetId, kind)
        Scheduler.ensurePeriodic(this)
        Scheduler.refreshIfStale(this)
        val ctx = applicationContext
        CrashLog.thread(ctx, "Widgets zeichnen (Widget eingerichtet)") { WidgetRenderer.renderAll(ctx) }   // setzt auch den nächsten Weckzeitpunkt
        setResult(RESULT_OK, resultIntent())
        finish()
    }
}
