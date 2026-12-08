package de.stundenplanwidget.app

import de.stundenplanwidget.app.core.UntisException

import android.app.Activity
import android.app.AlertDialog
import android.os.Bundle
import android.view.KeyEvent
import android.view.View
import android.view.inputmethod.EditorInfo
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.TextView
import de.stundenplanwidget.app.core.AccountData
import de.stundenplanwidget.app.core.Rules
import de.stundenplanwidget.app.core.SchoolInfo
import de.stundenplanwidget.app.core.Untis
import java.util.concurrent.Executors

/** Einen Zugang anlegen, ändern, testen oder entfernen. */
class AccountActivity : Activity() {
    private val io = Executors.newSingleThreadExecutor()
    private var accountId: String? = null

    /** Ergebnis von „Verbindung testen“ – wird beim Speichern übernommen, wenn die Eingaben gleich sind. */
    @Volatile private var tested: Triple<String, String, AccountData>? = null

    private lateinit var search: EditText
    private lateinit var results: LinearLayout
    private lateinit var server: EditText
    private lateinit var school: EditText
    private lateinit var user: EditText
    private lateinit var password: EditText
    private lateinit var klasse: EditText
    private lateinit var status: TextView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_account)

        search = v(R.id.search)
        results = v(R.id.results)
        server = v(R.id.server)
        school = v(R.id.school)
        user = v(R.id.user)
        password = v(R.id.password)
        klasse = v(R.id.klasse)
        status = v(R.id.status)

        guarded("Zugang anzeigen") {
            val acc = Settings.load(this).account(intent?.getStringExtra(EXTRA_ACCOUNT))
            accountId = acc?.id
            v<TextView>(R.id.heading).text = if (acc == null) "Zugang hinzufügen" else "Zugang ändern"
            if (acc != null) {
                server.setText(acc.server)
                school.setText(acc.school)
                user.setText(acc.user)
                password.setText(Settings.password(acc))
                klasse.setText(acc.className)
                v<Button>(R.id.remove).visibility = View.VISIBLE
            }
        }

        v<Button>(R.id.search_btn).setOnClickListener { guarded("Schule suchen") { doSearch() } }
        search.setOnEditorActionListener { _, action, ev ->
            if (action == EditorInfo.IME_ACTION_SEARCH || ev?.keyCode == KeyEvent.KEYCODE_ENTER) { guarded("Schule suchen") { doSearch() }; true } else false
        }
        server.setOnFocusChangeListener { _, has -> if (!has) guarded("Server lesen") { parseServerField() } }
        v<Button>(R.id.test).setOnClickListener { guarded("Verbindung testen") { doTest() } }
        v<Button>(R.id.save).setOnClickListener { guarded("Zugang speichern") { doSave() } }
        v<Button>(R.id.remove).setOnClickListener { guarded("Zugang entfernen") { doRemove() } }
    }

    /**
     * Code auf dem Hauptthread, der Eingaben oder Zugangsdaten anfasst: ein Fehler stürzt die App nicht ab (Android
     * schriebe seine Meldung mit Server oder Benutzer in Logcat), sondern kommt als fester Bericht ins Protokoll (SI-7).
     */
    private fun guarded(where: String, block: () -> Unit) {
        try {
            block()
        } catch (e: Throwable) {
            CrashLog.record(applicationContext, where, e, fatal = false)
            setStatus("Interner Fehler (${e.javaClass.simpleName}). Der Bericht erscheint beim nächsten Öffnen der App zum Teilen.", true)
        }
    }

    override fun onDestroy() {
        io.shutdownNow()
        super.onDestroy()
    }

    private fun <T : View> v(id: Int): T = findViewById<T>(id)!!

    private fun setStatus(text: String, error: Boolean) {
        status.text = text
        status.setTextColor(if (error) getColor(R.color.cancel) else getColor(R.color.ink))
        status.visibility = if (text.isEmpty()) View.GONE else View.VISIBLE
    }

    private fun parseServerField() {
        val raw = server.text.toString().trim()
        if (raw.isEmpty()) return
        val s = Untis.schoolFromUrl(raw)
        if (s.isNotEmpty()) school.setText(s)
        val norm = Untis.normalizeServer(raw)
        if (norm.isNotEmpty()) server.setText(norm.removePrefix("https://"))
    }

    private fun collect(): Account {
        parseServerField()
        return Account(
            id = accountId ?: "",
            server = server.text.toString().trim(),
            school = school.text.toString().trim(),
            user = user.text.toString().trim(),
            className = klasse.text.toString().trim(),
        )
    }

    private fun doSearch() {
        val q = search.text.toString()
        setStatus("Suche …", false)
        io.execute {
            val res = runCatching { Untis.searchSchools(q) }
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
        val srv = if (s.serverUrl.isNotEmpty()) Untis.normalizeServer(s.serverUrl) else s.server
        server.setText(srv.removePrefix("https://"))
        school.setText(s.loginName)
        results.removeAllViews()
        setStatus("Ausgewählt: ${s.displayName}. Jetzt Benutzername und Passwort eintragen.", false)
        user.requestFocus()
    }

    private fun doTest() {
        val acc = collect()
        val pw = password.text.toString()
        if (!acc.isComplete) {
            setStatus("Bitte Server, Schulname und Benutzername ausfüllen.", true)
            return
        }
        setStatus("Verbinde …", false)
        io.execute {
            val result = try {
                val data = Untis.fetchAccount(acc.server, acc.school, acc.user, pw, acc.className)
                tested = Triple(acc.cacheKey, pw, data)
                summary(data) to (data.error.isNotEmpty())
            } catch (e: Throwable) {
                tested = null
                if (e is UntisException) (e.message ?: "Fehler") to true
                else {
                    CrashLog.record(applicationContext, "Verbindung testen", e, fatal = false)
                    "Interner Fehler: ${e.javaClass.simpleName}: ${e.message.orEmpty()}\n(Bericht gespeichert – er erscheint beim nächsten Öffnen der App zum Teilen.)" to true
                }
            }
            runOnUiThread { if (!isFinishing) setStatus(result.first, result.second) }
        }
    }

    /** Gefundene Kinder und welche Bereiche verfügbar sind (wie setup in stundenplan.py). */
    private fun summary(data: AccountData): String {
        val sb = StringBuilder("Verbindung OK.")
        for (cd in data.children) {
            sb.append("\n\n✓ ").append(Rules.childSummary(cd))
            if (cd.errors.isNotEmpty())
                sb.append("\n   nicht verfügbar – ").append(cd.errors.entries.joinToString("; ") { "${Rules.SECTION_TITLES[it.key] ?: it.key}: ${it.value}" })
        }
        sb.append("\n\n").append(if (data.messagesError.isNotEmpty()) "Mitteilungen nicht verfügbar – ${data.messagesError}"
        else "✓ ${Rules.messagesSummary(data.messages.size)}")
        if (data.error.isNotEmpty()) sb.append("\n\n⚠ ").append(data.error)
        return sb.toString()
    }

    private fun doSave() {
        val input = collect()
        val pw = password.text.toString()
        if (!input.isComplete) {
            setStatus("Bitte Server, Schulname und Benutzername ausfüllen.", true)
            return
        }
        val address = Untis.normalizeServer(input.server)
        if (address.isNotEmpty() && !Untis.urlAllowed(address)) {
            setStatus(Untis.HTTPS_ONLY, true)
            return
        }
        val old = Settings.load(this).account(accountId)
        val acc = input.copy(id = old?.id ?: Settings.newAccountId(this))
        val saved = Settings.saveAccount(this, acc, pw)
        accountId = saved.id
        if (old == null || old.cacheKey != saved.cacheKey || old.passwordEnc != saved.passwordEnc) {
            // neue Zugangsdaten: alten Stand (und ggf. „Passwort falsch“) verwerfen
            Repository.delete(this, saved.id)
            tested?.let { (key, testedPw, data) ->
                if (key == saved.cacheKey && testedPw == pw && data.children.isNotEmpty()) Repository.save(this, saved, data)
            }
        }
        Scheduler.ensurePeriodic(this)
        Scheduler.refreshIfStale(this)
        CrashLog.thread(this, "Widgets zeichnen (Zugang gespeichert)") { WidgetRenderer.renderAll(applicationContext) }
        finish()
    }

    private fun doRemove() {
        val id = accountId ?: return
        val acc = Settings.load(this).account(id) ?: return
        AlertDialog.Builder(this)
            .setTitle("Zugang entfernen?")
            .setMessage("${acc.label} wird von diesem Gerät entfernt. Widgets mit einem Kind dieses Zugangs zeigen danach einen Hinweis.")
            .setPositiveButton("Entfernen") { _, _ ->
                Settings.removeAccount(this, id)
                Repository.delete(this, id)
                Scheduler.ensurePeriodic(this)
                CrashLog.thread(this, "Widgets zeichnen (Zugang entfernt)") { WidgetRenderer.renderAll(applicationContext) }
                finish()
            }
            .setNegativeButton("Abbrechen", null)
            .show()
    }

    companion object {
        const val EXTRA_ACCOUNT = "account"
    }
}
