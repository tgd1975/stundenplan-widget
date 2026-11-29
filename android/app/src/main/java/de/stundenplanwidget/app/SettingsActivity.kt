package de.stundenplanwidget.app

import android.app.Activity
import android.appwidget.AppWidgetManager
import android.content.Intent
import android.graphics.Color
import android.os.Bundle
import android.util.TypedValue
import android.view.KeyEvent
import android.view.View
import android.view.inputmethod.EditorInfo
import android.widget.ArrayAdapter
import android.widget.Button
import android.widget.CheckBox
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.Spinner
import android.widget.TextView
import java.time.LocalDateTime
import java.util.concurrent.Executors

class SettingsActivity : Activity() {
    private val io = Executors.newSingleThreadExecutor()
    private var widgetId = AppWidgetManager.INVALID_APPWIDGET_ID
    private val intervals = intArrayOf(15, 30, 60, 120, 240)

    private lateinit var search: EditText
    private lateinit var results: LinearLayout
    private lateinit var server: EditText
    private lateinit var school: EditText
    private lateinit var user: EditText
    private lateinit var password: EditText
    private lateinit var klasse: EditText
    private lateinit var interval: Spinner
    private lateinit var shortNames: CheckBox
    private lateinit var showTeacher: CheckBox
    private lateinit var status: TextView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_settings)

        widgetId = intent?.getIntExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, AppWidgetManager.INVALID_APPWIDGET_ID)
            ?: AppWidgetManager.INVALID_APPWIDGET_ID
        val cfg = Settings.load(this)
        // Beim Hinzufügen eines Widgets: Abbrechen entfernt es nur, wenn noch nichts eingerichtet ist.
        if (widgetId != AppWidgetManager.INVALID_APPWIDGET_ID)
            setResult(if (cfg.isComplete) RESULT_OK else RESULT_CANCELED, resultIntent())

        search = v(R.id.search)
        results = v(R.id.results)
        server = v(R.id.server)
        school = v(R.id.school)
        user = v(R.id.user)
        password = v(R.id.password)
        klasse = v(R.id.klasse)
        interval = v(R.id.interval)
        shortNames = v(R.id.short_names)
        showTeacher = v(R.id.show_teacher)
        status = v(R.id.status)

        server.setText(cfg.server)
        school.setText(cfg.school)
        user.setText(cfg.user)
        password.setText(cfg.password)
        klasse.setText(cfg.className)
        shortNames.isChecked = cfg.shortNames
        showTeacher.isChecked = cfg.showTeacher
        interval.adapter = ArrayAdapter(this, android.R.layout.simple_spinner_dropdown_item,
            intervals.map { if (it < 60) "alle $it Minuten" else if (it == 60) "stündlich" else "alle ${it / 60} Stunden" })
        interval.setSelection(intervals.indexOfFirst { it >= cfg.refreshMinutes }.let { if (it < 0) 1 else it })

        v<Button>(R.id.search_btn).setOnClickListener { doSearch() }
        search.setOnEditorActionListener { _, action, ev ->
            if (action == EditorInfo.IME_ACTION_SEARCH || ev?.keyCode == KeyEvent.KEYCODE_ENTER) { doSearch(); true } else false
        }
        server.setOnFocusChangeListener { _, has -> if (!has) parseServerField() }
        v<Button>(R.id.test).setOnClickListener { doTest() }
        v<Button>(R.id.save).setOnClickListener { doSave() }
    }

    override fun onDestroy() {
        io.shutdownNow()
        super.onDestroy()
    }

    private fun <T : View> v(id: Int): T = findViewById<T>(id)!!

    private fun resultIntent() = Intent().putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, widgetId)

    private fun setStatus(text: String, error: Boolean) {
        status.text = text
        status.setTextColor(if (error) WidgetRenderer.RED else currentTextColor())
        status.visibility = if (text.isEmpty()) View.GONE else View.VISIBLE
    }

    private fun currentTextColor(): Int {
        val tv = TypedValue()
        theme.resolveAttribute(android.R.attr.textColorPrimary, tv, true)
        return if (tv.resourceId != 0) getColor(tv.resourceId) else Color.GRAY
    }

    private fun parseServerField() {
        val raw = server.text.toString().trim()
        if (raw.isEmpty()) return
        val s = UntisClient.schoolFromUrl(raw)
        if (s.isNotEmpty()) school.setText(s)
        val norm = UntisClient.normalizeServer(raw)
        if (norm.isNotEmpty()) server.setText(norm.removePrefix("https://"))
    }

    private fun collect(): Config {
        parseServerField()
        return Config(
            server = server.text.toString().trim(),
            school = school.text.toString().trim(),
            user = user.text.toString().trim(),
            password = password.text.toString(),
            className = klasse.text.toString().trim(),
            shortNames = shortNames.isChecked,
            showTeacher = showTeacher.isChecked,
            refreshMinutes = intervals[interval.selectedItemPosition.coerceIn(0, intervals.size - 1)],
        )
    }

    private fun doSearch() {
        val q = search.text.toString()
        setStatus("Suche …", false)
        io.execute {
            val res = runCatching { UntisClient.searchSchools(q) }
            runOnUiThread {
                if (isFinishing) return@runOnUiThread
                results.removeAllViews()
                res.onFailure { setStatus(it.message ?: "Fehler bei der Suche", true) }
                res.onSuccess { list ->
                    setStatus(if (list.isEmpty()) "Keine Schule gefunden." else "${list.size} Treffer – bitte antippen.", list.isEmpty())
                    for (s in list) {
                        val tv = layoutInflater.inflate(R.layout.school_item, results, false) as TextView
                        tv.text = if (s.address.isNotEmpty()) "${s.displayName}\n${s.address}" else s.displayName
                        tv.setOnClickListener { pick(s) }
                        results.addView(tv)
                    }
                }
            }
        }
    }

    private fun pick(s: SchoolInfo) {
        val srv = if (s.serverUrl.isNotEmpty()) UntisClient.normalizeServer(s.serverUrl) else s.server
        server.setText(srv.removePrefix("https://"))
        school.setText(s.loginName)
        results.removeAllViews()
        setStatus("Ausgewählt: ${s.displayName}. Jetzt Benutzername und Passwort eintragen.", false)
        user.requestFocus()
    }

    private fun doTest() {
        val cfg = collect()
        setStatus("Verbinde …", false)
        io.execute {
            val msg = try {
                val list = Repository.fetch(cfg)
                val v = Timetable.pickDay(list, LocalDateTime.now())
                "Verbindung OK. " + if (v != null) "Angezeigt wird: ${v.title} (${v.dateText}) mit ${v.lessons.size} Einträgen."
                else "Keine Stunden in den nächsten zwei Wochen gefunden."
            } catch (e: Exception) {
                "\u0000" + (e.message ?: e.javaClass.simpleName)
            }
            runOnUiThread {
                if (!isFinishing) setStatus(msg.removePrefix("\u0000"), msg.startsWith("\u0000"))
            }
        }
    }

    private fun doSave() {
        val cfg = collect()
        if (!cfg.isComplete) {
            setStatus("Bitte Server, Schulname und Benutzername ausfüllen.", true)
            return
        }
        val old = Settings.load(this)
        Settings.save(this, cfg)
        if (old.cacheKey != cfg.cacheKey || old.password != cfg.password) Repository.clear(this)
        Scheduler.ensurePeriodic(this)
        Scheduler.refreshNow(this, true)
        WidgetRenderer.renderAll(this)
        if (widgetId != AppWidgetManager.INVALID_APPWIDGET_ID) setResult(RESULT_OK, resultIntent())
        finish()
    }
}
