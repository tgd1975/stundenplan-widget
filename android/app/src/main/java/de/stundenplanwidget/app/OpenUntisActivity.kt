package de.stundenplanwidget.app

import android.app.Activity
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import de.stundenplanwidget.app.core.Untis

/** Unsichtbare Zwischen-Activity: öffnet die Untis-Mobile-App oder WebUntis (des Zugangs der Zeile) im Browser. */
class OpenUntisActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val app = packageManager.getLaunchIntentForPackage(UNTIS_APP)
        try {
            if (app != null) {
                startActivity(app)
            } else {
                val cfg = Settings.load(this)
                val acc = cfg.account(intent?.getStringExtra(EXTRA_ACCOUNT))?.takeIf { it.isComplete } ?: cfg.complete.firstOrNull()
                if (acc != null) {
                    startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(Untis.webUrl(acc.server, acc.school))))
                } else {
                    startActivity(Intent(this, SettingsActivity::class.java))
                }
            }
        } catch (_: Exception) { }
        finish()
    }

    companion object {
        const val UNTIS_APP = "com.grupet.web.app"
        const val EXTRA_ACCOUNT = "account"
    }
}
