package de.stundenplanwidget.app

import android.app.Activity
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Intent
import android.graphics.Typeface
import android.os.Bundle
import android.util.TypedValue
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import android.widget.Toast

/** Zeigt das Fehlerprotokoll nach einem Absturz – zum Kopieren oder Teilen. */
class CrashActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val report = CrashLog.read(this)
        val crashed = report.startsWith("Absturz")
        fun dp(v: Int) = TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v.toFloat(), resources.displayMetrics).toInt()

        val box = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(dp(20), dp(20), dp(20), dp(20)) }
        box.addView(TextView(this).apply {
            text = if (crashed) "Die App ist abgestürzt" else "Es ist ein Fehler aufgetreten"
            textSize = 22f
            setTypeface(typeface, Typeface.BOLD)
            setTextColor(getColor(R.color.ink))
        })
        box.addView(TextView(this).apply {
            text = "Bitte diesen Bericht kopieren oder teilen und als Fehlermeldung schicken " +
                "(github.com/tgd1975/stundenplan-widget/issues). Er enthält keine Passwörter – " +
                "bitte vor dem Teilen trotzdem kurz durchsehen."
            textSize = 14f
            setTextColor(getColor(R.color.muted))
            setPadding(0, dp(8), 0, dp(12))
        })
        val buttons = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        fun button(label: String, onClick: () -> Unit) = Button(this).apply { text = label; setOnClickListener { onClick() } }
        buttons.addView(button("Kopieren") {
            getSystemService(ClipboardManager::class.java)?.setPrimaryClip(ClipData.newPlainText("Absturzbericht", report))
            Toast.makeText(this, "Bericht kopiert", Toast.LENGTH_SHORT).show()
        })
        buttons.addView(button("Teilen") {
            val send = Intent(Intent.ACTION_SEND).setType("text/plain")
                .putExtra(Intent.EXTRA_SUBJECT, "Stundenplan-Widget: Fehlerbericht")
                .putExtra(Intent.EXTRA_TEXT, report)
            startActivity(Intent.createChooser(send, "Bericht teilen"))
        })
        buttons.addView(button("Weiter") {
            CrashLog.clear(this)
            startActivity(Intent(this, SettingsActivity::class.java))
            finish()
        })
        box.addView(buttons)
        box.addView(TextView(this).apply {
            text = report
            textSize = 11f
            typeface = Typeface.MONOSPACE
            setTextIsSelectable(true)
            setTextColor(getColor(R.color.ink))
            setPadding(0, dp(16), 0, 0)
        })
        setContentView(ScrollView(this).apply { fitsSystemWindows = true; addView(box) })
    }
}
