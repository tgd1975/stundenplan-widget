package de.stundenplanwidget.app

import android.app.Activity
import android.content.Intent
import android.net.Uri
import android.os.Bundle

/** Unsichtbare Zwischen-Activity: öffnet die Untis-Mobile-App oder WebUntis im Browser. */
class OpenUntisActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val app = packageManager.getLaunchIntentForPackage(UNTIS_APP)
        try {
            if (app != null) {
                startActivity(app)
            } else {
                val cfg = Settings.load(this)
                if (cfg.isComplete) {
                    startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(UntisClient(cfg.server, cfg.school).webUrl())))
                } else {
                    startActivity(Intent(this, SettingsActivity::class.java))
                }
            }
        } catch (_: Exception) { }
        finish()
    }

    companion object {
        const val UNTIS_APP = "com.grupet.web.app"
    }
}
