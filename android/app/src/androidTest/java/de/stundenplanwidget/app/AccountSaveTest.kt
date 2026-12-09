package de.stundenplanwidget.app

import android.content.Context
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import de.stundenplanwidget.app.core.UntisException
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith

/** SI-2: Lehnt der Keystore das Passwort ab, wird kein Zugang angelegt oder geändert. */
@RunWith(AndroidJUnit4::class)
class AccountSaveTest {
    private val ctx: Context get() = ApplicationProvider.getApplicationContext()
    private val old = Account(id = "td58a", server = "example.invalid", school = "demo", user = "alt")

    @Before
    @After
    fun clean() {
        Settings.removeAccount(ctx, "td58a")
        Settings.removeAccount(ctx, "td58b")
    }

    @Test
    fun ablehnenderKeystoreAendertNichts() {
        val saved = Settings.saveAccount(ctx, old, "geheim")
        val refuse: (String) -> String = { throw UntisException(0, Crypto.SAVE_FAILED) }
        for (acc in listOf(old.copy(user = "neu"), old.copy(id = "td58b"))) {
            assertThrows(UntisException::class.java) { Settings.saveAccount(ctx, acc, "anders", refuse) }
        }
        val cfg = Settings.load(ctx)
        assertEquals(saved, cfg.account("td58a"))
        assertEquals(null, cfg.account("td58b"))
        assertEquals("geheim", Settings.password(saved))
    }
}
