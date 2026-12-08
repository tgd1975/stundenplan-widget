package de.stundenplanwidget.app

import android.app.Activity
import android.app.AlertDialog
import android.content.ActivityNotFoundException
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Intent
import android.graphics.Typeface
import android.net.Uri
import android.os.Bundle
import android.util.TypedValue
import android.view.View
import android.widget.Button
import android.widget.ScrollView
import android.widget.TextView
import android.widget.Toast
import de.stundenplanwidget.app.core.Diagnose
import de.stundenplanwidget.app.core.Links
import de.stundenplanwidget.app.core.Texte
import de.stundenplanwidget.app.core.Untis
import java.util.concurrent.Executors

/**
 * Info wie unter Linux (linux/einstellungen.py, show_about): Symbol, Version, Beschreibung, Lizenz,
 * Links und „Fehlerbehandlung“ mit den Versionen und der Diagnose.
 *
 * Die Diagnose (core/Diagnose.kt) wird nur im Arbeitsspeicher erzeugt und über den Teilen-Dialog des
 * Systems weitergegeben – es entsteht keine Datei (SI-6, SI-7).
 */
class AboutActivity : Activity() {
    private val io = Executors.newSingleThreadExecutor()
    private lateinit var diagnose: Button
    private lateinit var status: TextView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(R.layout.activity_about)
        diagnose = findViewById(R.id.diagnose)
        status = findViewById(R.id.status)

        findViewById<TextView>(R.id.description).text =
            Texte.einstInfoBeschreibung + "\n\n" + Texte.einstInfoInoffiziell + " " + Texte.einstInfoVersprechen
        findViewById<TextView>(R.id.version).text = Texte.einstInfoVersion(DebugInfo.appVersion(this))
        findViewById<TextView>(R.id.debug_info).text = DebugInfo.text(this)

        link(R.id.link_website, Links.WEBSITE)
        link(R.id.link_guide, Links.ANLEITUNG)
        link(R.id.link_source, Links.QUELLTEXT)
        link(R.id.link_issue, Links.PROBLEM)
        link(R.id.link_device, DebugInfo.geraetLink(this))
        findViewById<View>(R.id.link_license).setOnClickListener { showLicense() }

        val copy = findViewById<Button>(R.id.copy_info)
        val reset = Runnable { copy.text = Texte.einstKopieren }
        copy.setOnClickListener {
            getSystemService(ClipboardManager::class.java)?.setPrimaryClip(ClipData.newPlainText(Texte.einstInfoVersionen, DebugInfo.text(this)))
            copy.text = Texte.einstKopiert
            copy.removeCallbacks(reset)
            copy.postDelayed(reset, Diagnose.COPIED_MS)   // nach 2 s wieder „Kopieren“
        }
        diagnose.setOnClickListener { createDiagnose() }
    }

    override fun onDestroy() {
        io.shutdownNow()
        super.onDestroy()
    }

    private fun link(id: Int, url: String) {
        findViewById<View>(id).setOnClickListener {
            try {
                startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url)))
            } catch (_: ActivityNotFoundException) {
                Toast.makeText(this, Texte.fehlerKeinBrowser(url), Toast.LENGTH_LONG).show()
            }
        }
    }

    private fun dp(v: Int) = TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v.toFloat(), resources.displayMetrics).toInt()

    private fun mono(text: String) = TextView(this).apply {
        this.text = text
        textSize = 12f
        typeface = Typeface.MONOSPACE
        setTextIsSelectable(true)
        setTextColor(getColor(R.color.ink))
    }

    private fun showLicense() {
        val text = resources.openRawResource(R.raw.lizenz).bufferedReader(Charsets.UTF_8).use { it.readText() }
        val box = ScrollView(this).apply {
            setPadding(dp(20), dp(8), dp(20), 0)
            addView(TextView(this@AboutActivity).apply {
                this.text = text
                textSize = 13f
                setTextColor(getColor(R.color.ink))
            })
        }
        AlertDialog.Builder(this).setTitle(Texte.dialogLizenzTitel).setView(box).setPositiveButton(Texte.einstSchliessen, null).show()
    }

    private fun setStatus(text: String, error: Boolean) {
        status.text = text
        status.setTextColor(if (error) getColor(R.color.cancel) else getColor(R.color.ink))
        status.visibility = if (text.isEmpty()) View.GONE else View.VISIBLE
    }

    /** Wie cmd_diagnose: je vollständigem Zugang ein Abruf mit Mitschnitt, Antworten anonymisiert. */
    private fun createDiagnose() {
        val cfg = Settings.load(this)
        val accounts = cfg.complete
        if (accounts.isEmpty()) {
            setStatus(Texte.diagnoseOhneZugang, true)
            return
        }
        diagnose.isEnabled = false
        setStatus(Texte.diagnoseLaeuft, false)
        io.execute {
            val ids = HashMap<String, Int>()   // Kennung → Ersatznummer, für den ganzen Bericht (SI-7)
            val report = try {
                Diagnose.report(accounts.mapIndexed { i, acc ->
                    Diagnose.accountEntry(i + 1, ids) { trace ->
                        // wartet auf einen laufenden Abruf dieses Zugangs: nur eine Sitzung je Konto (RFB-7)
                        SessionLock.exclusive(acc) {
                            Untis.fetchAccount(acc.server, acc.school, acc.user, Settings.passwordChecked(acc), acc.className, trace = trace)
                        }
                    }
                })
            } catch (_: Throwable) {
                // Fester Satz wie in der Referenz: weder Klassenname noch Text der Ausnahme (SI-7), auch nicht im Fehlerbericht
                runOnUiThread { done(); setStatus(Texte.diagnoseFehler, true) }
                return@execute
            }
            runOnUiThread { done(); showReport(report) }
        }
    }

    private fun done() {
        if (isDestroyed) return
        diagnose.isEnabled = true
        setStatus("", false)
    }

    private fun showReport(report: String) {
        if (isDestroyed) return
        val box = ScrollView(this).apply {
            setPadding(dp(20), dp(8), dp(20), 0)
            addView(android.widget.LinearLayout(this@AboutActivity).apply {
                orientation = android.widget.LinearLayout.VERTICAL
                addView(TextView(this@AboutActivity).apply {
                    text = Texte.diagnoseNachher
                    textSize = 14f
                    setTextColor(getColor(R.color.ink))
                    setPadding(0, 0, 0, dp(12))
                })
                addView(mono(report))
            })
        }
        AlertDialog.Builder(this)
            .setTitle(Texte.dialogDiagnoseTitel)
            .setView(box)
            .setPositiveButton(Texte.einstTeilen) { _, _ ->
                val send = Intent(Intent.ACTION_SEND).setType("text/plain")
                    .putExtra(Intent.EXTRA_SUBJECT, Texte.teilenBetreffDiagnose)
                    .putExtra(Intent.EXTRA_TEXT, report)
                startActivity(Intent.createChooser(send, Texte.teilenTitelDiagnose))
            }
            .setNegativeButton(Texte.einstSchliessen, null)
            .show()
    }
}
