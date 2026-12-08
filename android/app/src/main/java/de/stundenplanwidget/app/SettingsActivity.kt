package de.stundenplanwidget.app

import android.app.Activity
import android.app.AlertDialog
import android.appwidget.AppWidgetManager
import android.content.Intent
import android.os.Bundle
import android.text.InputType
import android.text.SpannableStringBuilder
import android.text.Spanned
import android.text.style.ForegroundColorSpan
import android.text.style.RelativeSizeSpan
import android.util.TypedValue
import android.view.View
import android.widget.AdapterView
import android.widget.ArrayAdapter
import android.widget.Button
import android.widget.CheckBox
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.RadioButton
import android.widget.RadioGroup
import android.widget.Spinner
import android.widget.TextView
import de.stundenplanwidget.app.core.Feste
import de.stundenplanwidget.app.core.Kid
import de.stundenplanwidget.app.core.Present
import de.stundenplanwidget.app.core.Texte
import java.util.concurrent.Executors

/** Zugänge (Liste), Kinder (Anzeigename, Geburtstag), Anzeige und Design. */
class SettingsActivity : Activity() {
    private val io = Executors.newSingleThreadExecutor()
    private val intervals = intArrayOf(15, 30, 60, 120, 240)
    private val offsets = intArrayOf(-2, -1, 0, 1, 2)
    private var ready = false

    private lateinit var accounts: LinearLayout
    private lateinit var noAccounts: TextView
    private lateinit var kidsBox: LinearLayout
    private lateinit var kids: LinearLayout
    private lateinit var interval: Spinner
    private lateinit var shortNames: CheckBox
    private lateinit var showTeacher: CheckBox
    private lateinit var themeStandard: RadioButton
    private lateinit var themeSeasonal: RadioButton
    private lateinit var offsetBox: LinearLayout
    private lateinit var islamicOffset: Spinner
    private lateinit var status: TextView
    private val festivalButtons = LinkedHashMap<String, RadioButton>()   // "" = keines
    private val designButtons = linkedMapOf<String, RadioButton>()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        if (CrashLog.exists(this)) {   // nach einem Absturz zuerst den Bericht zeigen
            startActivity(Intent(this, CrashActivity::class.java))
            finish()
            return
        }
        setContentView(R.layout.activity_settings)

        // Früher war diese Activity die Konfiguration des Widgets – ein so gestartetes Widget behalten.
        val widgetId = intent?.getIntExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, AppWidgetManager.INVALID_APPWIDGET_ID)
            ?: AppWidgetManager.INVALID_APPWIDGET_ID
        if (widgetId != AppWidgetManager.INVALID_APPWIDGET_ID)
            setResult(RESULT_OK, Intent().putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, widgetId))

        accounts = v(R.id.accounts)
        noAccounts = v(R.id.no_accounts)
        kidsBox = v(R.id.kids_box)
        kids = v(R.id.kids)
        interval = v(R.id.interval)
        shortNames = v(R.id.short_names)
        showTeacher = v(R.id.show_teacher)
        themeStandard = v(R.id.theme_standard)
        themeSeasonal = v(R.id.theme_seasonal)
        offsetBox = v(R.id.offset_box)
        islamicOffset = v(R.id.islamic_offset)
        status = v(R.id.status)
        // Sätze aus zwei Texten (Hauptsatz und Hinweis), mit einem Leerzeichen angehängt
        v<TextView>(R.id.intro).text = Texte.einstEinleitung + " " + Texte.hinweisWidgetHinzufuegen
        v<TextView>(R.id.footer).text = Texte.hinweisWidgetKindWaehlen + " " + Texte.einstZugangsdatenGeraet
        shortNames.text = Texte.einstKuerzelStattNamen + " (" + Texte.einstKuerzelHinweis + ")"
        v<TextView>(R.id.islamic_offset_label).text = Texte.einstRamadanVerschieben + " (" + Texte.einstRamadanHinweis + ")"

        val cfg = Settings.load(this)
        interval.adapter = ArrayAdapter(this, android.R.layout.simple_spinner_dropdown_item,
            intervals.map { if (it < 60) Texte.intervallMinuten(it) else if (it == 60) Texte.intervallStuendlich else Texte.intervallStunden(it / 60) })
        interval.setSelection(intervals.indexOfFirst { it >= cfg.refreshMinutes }.let { if (it < 0) 1 else it })
        shortNames.isChecked = cfg.shortNames
        showTeacher.isChecked = cfg.showTeacher

        val festivals = v<RadioGroup>(R.id.festivals)
        for (f in listOf("") + Feste.FESTIVALS) {
            val rb = RadioButton(this)
            rb.id = View.generateViewId()
            rb.text = if (f.isEmpty()) Texte.einstFestKeines else Feste.FESTIVAL_NAMES[f]
            festivals.addView(rb)
            festivalButtons[f] = rb
        }
        (festivalButtons[cfg.festival] ?: festivalButtons.getValue("")).isChecked = true
        for (rb in festivalButtons.values) rb.setOnCheckedChangeListener { _, checked -> if (checked) saveTheme() }
        islamicOffset.adapter = ArrayAdapter(this, android.R.layout.simple_spinner_dropdown_item,
            offsets.map { when { it == 0 -> Texte.verschiebungKeine; it > 0 -> Texte.verschiebungSpaeter(it); else -> Texte.verschiebungFrueher(-it) } })
        islamicOffset.setSelection(offsets.indexOf(cfg.islamicOffset).coerceAtLeast(0))
        val designs = themeStandard.parent as RadioGroup
        designButtons["standard"] = themeStandard
        designButtons["saisonal"] = themeSeasonal
        for ((key, name) in Feste.COLOR_THEMES) {
            val rb = RadioButton(this)
            rb.id = View.generateViewId()
            rb.text = name
            designs.addView(rb)
            designButtons[key] = rb
        }
        (designButtons[cfg.theme] ?: themeStandard).isChecked = true
        updateThemeVisibility()

        val onDisplay = { saveDisplay() }
        shortNames.setOnCheckedChangeListener { _, _ -> onDisplay() }
        showTeacher.setOnCheckedChangeListener { _, _ -> onDisplay() }
        interval.onItemSelectedListener = selected { onDisplay() }
        islamicOffset.onItemSelectedListener = selected { saveTheme() }
        for (rb in designButtons.values) rb.setOnCheckedChangeListener { _, checked -> if (checked) saveTheme() }

        v<Button>(R.id.about).setOnClickListener { startActivity(Intent(this, AboutActivity::class.java)) }
        v<Button>(R.id.add_account).setOnClickListener { startActivity(Intent(this, AccountActivity::class.java)) }
        v<Button>(R.id.refresh_now).setOnClickListener {
            CrashLog.guard(this, "Sofort abrufen") {
                if (!Settings.load(this).isComplete) {
                    setStatus(Texte.diagnoseOhneZugang, true)
                } else {
                    Scheduler.refreshNow(this, true)
                    setStatus(Texte.einstLadeNeu, false)
                    render()
                }
            }
        }
        ready = true
    }

    override fun onResume() {
        super.onResume()
        if (!ready) return
        try {
            showAccounts()
        } catch (e: Throwable) {
            CrashLog.record(this, "Einstellungen anzeigen", e, fatal = false)
            setStatus(Texte.fehlerAnzeigen(e.javaClass.simpleName, e.message.orEmpty()), true)
        }
    }

    override fun onDestroy() {
        io.shutdownNow()
        super.onDestroy()
    }

    private fun <T : View> v(id: Int): T = findViewById<T>(id)!!

    private fun selected(f: () -> Unit) = object : AdapterView.OnItemSelectedListener {
        override fun onItemSelected(parent: AdapterView<*>?, view: View?, position: Int, id: Long) = f()
        override fun onNothingSelected(parent: AdapterView<*>?) {}
    }

    private fun setStatus(text: String, error: Boolean) {
        status.text = text
        status.setTextColor(if (error) getColor(R.color.cancel) else getColor(R.color.ink))
        status.visibility = if (text.isEmpty()) View.GONE else View.VISIBLE
    }

    private fun render() {
        val ctx = applicationContext
        io.execute { CrashLog.guard(ctx, "Widgets zeichnen (Einstellungen)") { WidgetRenderer.renderAll(ctx) } }
    }

    private fun saveDisplay() {
        if (!ready) return
        Settings.saveDisplay(this, shortNames.isChecked, showTeacher.isChecked,
            intervals[interval.selectedItemPosition.coerceIn(0, intervals.size - 1)])
        Scheduler.ensurePeriodic(this)
        render()
    }

    private fun saveTheme() {
        updateThemeVisibility()
        if (!ready) return
        Settings.saveTheme(this, designButtons.entries.firstOrNull { it.value.isChecked }?.key ?: "standard",
            festivalButtons.entries.firstOrNull { it.value.isChecked }?.key.orEmpty(), offsets[islamicOffset.selectedItemPosition.coerceIn(0, offsets.size - 1)])
        render()
    }

    private fun updateThemeVisibility() {
        val islamic = festivalButtons["ramadan"]?.isChecked == true
        offsetBox.visibility = if (islamic) View.VISIBLE else View.GONE
    }

    /** Zweizeiliger Listeneintrag: Titel und gedämpfte Unterzeile. */
    private fun listItem(parent: LinearLayout, title: String, sub: String, subError: Boolean, onClick: () -> Unit) {
        val tv = layoutInflater.inflate(R.layout.school_item, parent, false) as TextView
        val sb = SpannableStringBuilder(title)
        if (sub.isNotEmpty()) {
            val start = sb.length
            sb.append("\n").append(sub)
            sb.setSpan(ForegroundColorSpan(if (subError) getColor(R.color.cancel) else getColor(R.color.muted)), start, sb.length, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE)
            sb.setSpan(RelativeSizeSpan(0.87f), start, sb.length, Spanned.SPAN_EXCLUSIVE_EXCLUSIVE)
        }
        tv.text = sb
        tv.setOnClickListener { onClick() }
        parent.addView(tv)
    }

    private fun showAccounts() {
        val cfg = Settings.load(this)
        accounts.removeAllViews()
        for (acc in cfg.accounts) {
            val data = Repository.load(this, acc)
            val sub = when {
                data.error.isNotEmpty() -> Texte.fehlerZeile(data.error)
                data.children.isNotEmpty() -> data.children.joinToString(", ") { c ->
                    (cfg.aliases["${acc.id}:${c.child.id}"] ?: c.child.name).let { n -> if (c.child.className.isNotEmpty()) Texte.einstKindMitZusatz(n, c.child.className) else n }
                }
                data.fetchedAt > 0 -> Texte.zugangKeineKinder
                else -> Texte.zugangKeineDaten
            }
            listItem(accounts, acc.label, sub, data.error.isNotEmpty()) {
                startActivity(Intent(this, AccountActivity::class.java).putExtra(AccountActivity.EXTRA_ACCOUNT, acc.id))
            }
        }
        noAccounts.visibility = if (cfg.accounts.isEmpty()) View.VISIBLE else View.GONE

        kids.removeAllViews()
        val all = Present.allKids(Repository.views(this, cfg), cfg.aliases)
        for (k in all) {
            val bday = cfg.birthdays[k.key].orEmpty()
            val sub = listOfNotNull(
                k.data.child.className.takeIf { it.isNotEmpty() }?.let { Texte.einstKindKlasse(it) },
                k.data.child.name.takeIf { it != k.name },
                cfg.account(k.accountId)?.label?.takeIf { cfg.accounts.size > 1 },
                bday.takeIf { it.isNotEmpty() }?.let { Texte.einstKindGeburtstagZeile(it) },
            ).joinToString(" · ")
            listItem(kids, k.name, sub, false) { editKid(k) }
        }
        kidsBox.visibility = if (all.isEmpty()) View.GONE else View.VISIBLE
    }

    private fun dp(v: Int) = TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v.toFloat(), resources.displayMetrics).toInt()

    private fun editKid(k: Kid) {
        val cfg = Settings.load(this)
        val box = LinearLayout(this)
        box.orientation = LinearLayout.VERTICAL
        box.setPadding(dp(20), dp(8), dp(20), 0)
        fun label(t: String) = TextView(this).apply { text = t; setTextColor(getColor(R.color.muted)); textSize = 13f; setPadding(0, dp(8), 0, 0) }
        val name = EditText(this).apply {
            setText(cfg.aliases[k.key] ?: "")
            hint = k.data.child.name
            inputType = InputType.TYPE_CLASS_TEXT or InputType.TYPE_TEXT_FLAG_CAP_WORDS
            isSingleLine = true
        }
        val bday = EditText(this).apply {
            setText(cfg.birthdays[k.key] ?: "")
            hint = Texte.einstGeburtstagPlatzhalter
            inputType = InputType.TYPE_CLASS_DATETIME or InputType.TYPE_DATETIME_VARIATION_DATE
            isSingleLine = true
        }
        box.addView(label(Texte.einstAnzeigename + " (" + Texte.einstAnzeigenameHinweis(k.data.child.name) + ")"))
        box.addView(name)
        box.addView(label(Texte.einstGeburtstag + " (" + Texte.einstGeburtstagZweck + ")"))
        box.addView(bday)
        val dialog = AlertDialog.Builder(this)
            .setTitle(k.name)
            .setView(box)
            .setPositiveButton(Texte.speichern, null)
            .setNegativeButton(Texte.einstAbbrechen, null)
            .create()
        dialog.setOnShowListener {
            dialog.getButton(AlertDialog.BUTTON_POSITIVE)?.setOnClickListener {
                val b = bday.text.toString().trim()
                if (b.isNotEmpty() && Feste.parseBirthday(b) == null) {
                    bday.error = Texte.einstGeburtstagUngueltig
                    return@setOnClickListener
                }
                val alias = name.text.toString().trim().takeIf { it != k.data.child.name }
                Settings.saveKid(this, k.key, alias, b)
                dialog.dismiss()
                showAccounts()
                render()
            }
        }
        dialog.show()
    }
}
