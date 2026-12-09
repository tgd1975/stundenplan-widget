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
import de.stundenplanwidget.app.core.Http
import de.stundenplanwidget.app.core.Rules
import de.stundenplanwidget.app.core.SchoolInfo
import de.stundenplanwidget.app.core.Texte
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
        // Beschriftung und Hinweis sind zwei Texte (Texte.einst…Hinweis), hier in einer Zeile wie bisher
        v<TextView>(R.id.server_label).text = Texte.einstServer + " (" + Texte.einstServerHinweis + ")"
        v<TextView>(R.id.school_label).text = Texte.einstLoginName + " (" + Texte.einstLoginNameHinweis + ")"
        v<TextView>(R.id.klasse_label).text = Texte.einstKlasse + " (" + Texte.einstKlasseHinweis + ")"

        guarded("Zugang anzeigen") {
            val acc = Settings.load(this).account(intent?.getStringExtra(EXTRA_ACCOUNT))
            accountId = acc?.id
            v<TextView>(R.id.heading).text = if (acc == null) Texte.einstZugangHinzufuegenTitel else Texte.einstZugangAendernTitel
            if (acc != null) {
                server.setText(acc.server)
                school.setText(acc.school)
                user.setText(acc.user)
                // Das Passwort kommt nicht zurück ins Feld (RFB-16): ein verdecktes Feld liegt sonst im Instance-State.
                // Leer lassen heißt „unverändert“.
                password.hint = Texte.einstPasswortUnveraendert
                klasse.setText(acc.className)
                v<Button>(R.id.remove).visibility = View.VISIBLE
            }
        }

        v<Button>(R.id.search_btn).setOnClickListener { guarded("Schule suchen") { doSearch() } }
        search.setOnEditorActionListener { _, action, ev ->
            if (action == EditorInfo.IME_ACTION_SEARCH || ev?.keyCode == KeyEvent.KEYCODE_ENTER) { guarded("Schule suchen") { doSearch() }; true } else false
        }
        server.setOnFocusChangeListener { _, has -> if (!has) guarded("Server lesen") { parseServerField() } }
        v<Button>(R.id.test).setOnClickListener { guarded("Zugang testen") { doTest() } }
        v<Button>(R.id.save).setOnClickListener { guarded("Zugang speichern") { doSave() } }
        v<Button>(R.id.remove).setOnClickListener { guarded("Zugang löschen") { doRemove() } }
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
            setStatus(internalError(e), true)
        }
    }

    /**
     * Bildschirmtext zu einem unerwarteten Fehler: Typ und Meldung wie auf den anderen Plattformen (SI-7 gilt für Dateien und
     * Protokolle, nicht für den Bildschirm des Besitzers); der Hinweis auf den Bericht ist Android-eigen (Plattformgrenze).
     */
    private fun internalError(e: Throwable) =
        Texte.fehlerIntern(e.javaClass.simpleName, e.message.orEmpty()) + "\n" + Texte.hinweisBerichtGespeichert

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
        val s = Http.schoolFromUrl(raw)
        if (s.isNotEmpty()) school.setText(s)
        val norm = Http.normalizeServer(raw)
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

    /** Das eingegebene Passwort; leer beim Ändern eines Zugangs: das gespeicherte bleibt (RFB-16). */
    private fun effectivePassword(): String {
        val typed = password.text.toString()
        if (typed.isNotEmpty()) return typed
        val old = Settings.load(this).account(accountId) ?: return ""
        return Settings.password(old)
    }

    private fun doSearch() {
        val q = search.text.toString()
        setStatus(Texte.einstSucheLaeuft, false)
        io.execute {
            val res = runCatching { Untis.searchSchools(q) }
            runOnUiThread {
                if (isFinishing) return@runOnUiThread
                results.removeAllViews()
                res.onFailure { setStatus(it.message ?: Texte.fehlerSucheAllgemein, true) }
                res.onSuccess { list ->
                    setStatus(if (list.isEmpty()) Texte.schuleKeineGefunden else Texte.schuleTreffer(list.size) + " – " + Texte.hinweisTrefferWaehlen, list.isEmpty())
                    for (s in list) {
                        val tv = layoutInflater.inflate(R.layout.school_item, results, false) as TextView
                        tv.text = if (s.address.isNotEmpty()) "${s.displayName}\n${s.address}" else s.displayName
                        tv.setOnClickListener { guarded("Schule wählen") { pick(s) } }
                        results.addView(tv)
                    }
                }
            }
        }
    }

    private fun pick(s: SchoolInfo) {
        val srv = if (s.serverUrl.isNotEmpty()) Http.normalizeServer(s.serverUrl) else s.server
        server.setText(srv.removePrefix("https://"))
        school.setText(s.loginName)
        results.removeAllViews()
        setStatus(Texte.einstSchuleAusgewaehlt(s.displayName) + " " + Texte.hinweisZugangsdatenEintragen, false)
        user.requestFocus()
    }

    private fun doTest() {
        val acc = collect()
        val pw = effectivePassword()
        if (!acc.isComplete) {
            setStatus(Texte.einstAngabenFehlen, true)
            return
        }
        if (pw.isEmpty()) {
            setStatus(Texte.einstPasswortFehlt, true)
            return
        }
        setStatus(Texte.einstVerbinde, false)
        io.execute {
            val result = try {
                // nicht neben einem Abruf oder einer Diagnose dieses Zugangs: sonst zwei Sitzungen (RFB-7)
                val data = SessionLock.exclusive(SessionLock.key(acc)) { Untis.fetchAccount(acc.server, acc.school, acc.user, pw, acc.className) }
                tested = Triple(acc.cacheKey, pw, data)
                Rules.connectionReport(data) to (data.error.isNotEmpty())
            } catch (e: Throwable) {
                tested = null
                if (e is UntisException) (e.message ?: Texte.fehlerWebuntisStandard) to true
                else {
                    CrashLog.record(applicationContext, "Zugang testen", e, fatal = false)
                    internalError(e) to true
                }
            }
            runOnUiThread { if (!isFinishing) setStatus(result.first, result.second) }
        }
    }

    private fun doSave() {
        val input = collect()
        val pw = effectivePassword()
        if (!input.isComplete) {
            setStatus(Texte.einstAngabenFehlen, true)
            return
        }
        if (pw.isEmpty()) {   // SI-2: nie ein Zugang ohne Passwort (der Abruf meldete sonst alle 5 min die Meldung „Kein Passwort“)
            setStatus(Texte.einstPasswortFehlt, true)
            return
        }
        val address = Http.normalizeServer(input.server)
        if (address.isNotEmpty() && !Http.urlAllowed(address)) {
            setStatus(Http.HTTPS_ONLY, true)
            return
        }
        val old = Settings.load(this).account(accountId)
        val acc = input.copy(id = old?.id ?: Settings.newAccountId(this))
        val saved = try {
            Settings.saveAccount(this, acc, pw)
        } catch (e: UntisException) {
            setStatus(e.message.orEmpty(), true)
            return
        }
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
            .setTitle(Texte.einstZugangEntfernenFrage(acc.label))
            .setMessage(Texte.einstZugangEntfernenDetail(acc.label))
            .setPositiveButton(Texte.einstEntfernen) { _, _ ->
                guarded("Zugang löschen (bestätigt)") {
                    Settings.removeAccount(this, id)
                    Repository.delete(this, id)
                    Scheduler.ensurePeriodic(this)
                    CrashLog.thread(this, "Widgets zeichnen (Zugang entfernt)") { WidgetRenderer.renderAll(applicationContext) }
                    finish()
                }
            }
            .setNegativeButton(Texte.einstAbbrechen, null)
            .show()
    }

    companion object {
        const val EXTRA_ACCOUNT = "account"
    }
}
