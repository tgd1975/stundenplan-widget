package de.stundenplanwidget.app

import android.content.Context
import android.content.Intent
import android.os.Parcel
import android.util.SparseArray
import android.view.View
import android.widget.EditText
import androidx.test.core.app.ActivityScenario
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

/** RFB-16 (SI-3): Beim Ändern eines Zugangs bleibt das Passwortfeld leer und legt nichts im Instance-State ab. */
@RunWith(AndroidJUnit4::class)
class PasswordFieldTest {
    private val ctx: Context get() = ApplicationProvider.getApplicationContext()
    private val acc = Account(id = "rf3a", server = "example.invalid", school = "demo", user = "eltern")

    @Before
    @After
    fun clean() {
        Settings.removeAccount(ctx, "rf3a")
    }

    @Test
    fun passwortKommtNichtInsFeldUndNichtInDenInstanceState() {
        Settings.saveAccount(ctx, acc, "geheim-im-keystore")
        val intent = Intent(ctx, AccountActivity::class.java).putExtra(AccountActivity.EXTRA_ACCOUNT, "rf3a")
        ActivityScenario.launch<AccountActivity>(intent).use { scenario ->
            scenario.onActivity { activity ->
                val field = activity.findViewById<EditText>(R.id.password)
                assertEquals("", field.text.toString())                 // das gespeicherte Passwort kommt nicht zurück
                assertEquals("unverändert", field.hint.toString())
                assertFalse(field.isSaveEnabled)

                field.setText("gerade-getippt")
                val state = SparseArray<android.os.Parcelable>()
                activity.findViewById<View>(android.R.id.content).saveHierarchyState(state)
                val parcel = Parcel.obtain()
                try {
                    parcel.writeSparseArray(state)
                    val text = String(parcel.marshall(), Charsets.UTF_16LE) + String(parcel.marshall(), Charsets.UTF_8)
                    assertFalse(text.contains("gerade-getippt"))        // nichts davon im Instance-State
                    assertFalse(text.contains("geheim-im-keystore"))
                } finally {
                    parcel.recycle()
                }
            }
        }
    }
}
