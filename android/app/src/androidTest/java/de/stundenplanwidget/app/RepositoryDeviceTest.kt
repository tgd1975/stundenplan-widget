package de.stundenplanwidget.app

import android.content.Context
import androidx.test.core.app.ApplicationProvider
import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import de.stundenplanwidget.app.core.AccountData
import de.stundenplanwidget.app.core.Refresh
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import java.io.File

/**
 * Plattformschicht auf einem echten Android gegen tools/mock_untis.py (RFB-46): Zwischenspeicher, Abrufplan nach
 * falschen Zugangsdaten, Passwort nur verschlüsselt, Zugang entfernen. Start wie bei DeviceSmokeTest.
 */
@RunWith(AndroidJUnit4::class)
class RepositoryDeviceTest {
    private val ctx: Context get() = ApplicationProvider.getApplicationContext()
    private val mock: String get() = InstrumentationRegistry.getArguments().getString("mock") ?: "http://10.0.2.2:8765"

    @Before
    @After
    fun clean() {
        ctx.getSharedPreferences("settings", Context.MODE_PRIVATE).edit().clear().commit()
        ctx.getSharedPreferences("runtime", Context.MODE_PRIVATE).edit().clear().commit()
        ctx.filesDir.listFiles()?.forEach { it.deleteRecursively() }
    }

    private fun account(password: String) =
        Settings.saveAccount(ctx, Account("rp1", mock, "gym-musterstadt", "eltern"), password)

    /** Nach -8504 kein automatischer Abruf mehr (Kontosperre); die letzten Daten bleiben, dazu der Fehler. */
    @Test
    fun wrongPasswordKeepsOldDataAndStopsAutomaticRefresh() {
        val acc = account("geheim")
        val good = Repository.refresh(ctx, acc)
        assertEquals("", good.error)
        assertEquals(2, good.children.size)

        val bad = Repository.refresh(ctx, account("falsch"))
        assertEquals(-8504, bad.errorCode)
        assertTrue(bad.error.isNotEmpty())
        assertEquals(good.children, bad.children)                      // die alten Daten bleiben stehen
        assertEquals(bad, Repository.load(ctx, acc))                   // … auch im Zwischenspeicher
        // automatisch nie wieder, auch nicht nach Stunden; nur der manuelle Abruf darf
        assertFalse(Repository.due(ctx, acc, minAgeMillis = 0))
        assertFalse(Repository.due(ctx, acc, minAgeMillis = 0, force = false))
        assertTrue(Repository.due(ctx, acc, minAgeMillis = 0, force = true))
    }

    /** Nach -8500 (Schule nicht gefunden) ebenso: kein automatischer Abruf mehr, nur der manuelle (Schutz vor Kontosperre). */
    @Test
    fun unknownSchoolStopsAutomaticRefresh() {
        val acc = Settings.saveAccount(ctx, Account("rp2", mock, "gibt-es-nicht", "eltern"), "geheim")
        val failed = Repository.refresh(ctx, acc)
        assertEquals(-8500, failed.errorCode)
        assertTrue(failed.error.isNotEmpty())
        assertEquals(failed, Repository.load(ctx, acc))
        assertFalse(Repository.due(ctx, acc, minAgeMillis = 0))
        assertTrue(Repository.due(ctx, acc, minAgeMillis = 0, force = true))
    }

    /** Nach einem anderen Fehler (Server nicht erreichbar) wartet der Abruf 5 min ab dem Versuch (RFB-9). */
    @Test
    fun failedAttemptWaitsBeforeNextAutomaticRefresh() {
        val acc = Settings.saveAccount(ctx, Account("rp1", "http://127.0.0.1:9", "gym-musterstadt", "eltern"), "geheim")
        val failed = Repository.refresh(ctx, acc)
        assertTrue(failed.error.isNotEmpty()); assertNotEquals(-8504, failed.errorCode)
        assertFalse(Repository.due(ctx, acc, minAgeMillis = 0))
        assertTrue(Repository.due(ctx, acc, minAgeMillis = 0, force = true))
        assertEquals(5 * 60_000L, Refresh.RETRY_MILLIS)
    }

    /** SI-1/SI-6: Das Passwort steht nirgends im Klartext – nicht in den Einstellungen, im Zwischenspeicher, im Fehlerbericht. */
    @Test
    fun passwordIsNeverStoredInPlainText() {
        val acc = account("geheim-0815")
        Repository.refresh(ctx, acc)
        Repository.refresh(ctx, account("falsch-0815"))
        assertTrue(acc.passwordEnc.startsWith("v1:"))
        assertNotEquals("geheim-0815", acc.passwordEnc)
        val dirs = listOf(File(ctx.applicationInfo.dataDir))
        val files = dirs.flatMap { d -> d.walkTopDown().filter { it.isFile }.toList() }
        assertTrue(files.isNotEmpty())
        for (f in files) {
            val text = f.readBytes().toString(Charsets.ISO_8859_1)
            assertFalse("${f.name} enthält das Passwort", "geheim-0815" in text || "falsch-0815" in text)
        }
    }

    /** Zugang entfernen löscht Passwort, Zwischenspeicher und den Zeitpunkt des letzten Versuchs. */
    @Test
    fun removingAnAccountDeletesPasswordAndCache() {
        val acc = account("geheim")
        Repository.refresh(ctx, acc)
        assertTrue(File(ctx.filesDir, "state-rp1.json").exists())
        Settings.removeAccount(ctx, "rp1")
        Repository.delete(ctx, "rp1")
        assertEquals(null, Settings.load(ctx).account("rp1"))
        assertFalse(File(ctx.filesDir, "state-rp1.json").exists())
        val prefs = File(ctx.applicationInfo.dataDir, "shared_prefs").listFiles().orEmpty().joinToString { it.readText() }
        assertFalse(prefs.contains("v1:"))
        assertFalse(prefs.contains("attempt.rp1"))
    }

    /** Version 1 kannte einen Zugang direkt in den Einstellungen; er wird Zugang "1", das Passwort bleibt verschlüsselt, state.json entfällt. */
    @Test
    fun versionOneSettingsBecomeAccountOne() {
        val enc = Crypto.encrypt("geheim-v1")
        ctx.getSharedPreferences("settings", Context.MODE_PRIVATE).edit()
            .putString("server", mock).putString("school", "gym-musterstadt").putString("user", "eltern")
            .putString("class", "5a").putString("password", enc).commit()
        File(ctx.filesDir, "state.json").writeText("{}")
        val cfg = Settings.load(ctx)
        val acc = cfg.accounts.single()
        assertEquals("1", acc.id)
        assertEquals("eltern", acc.user); assertEquals("5a", acc.className); assertEquals(enc, acc.passwordEnc)
        assertEquals("geheim-v1", Crypto.decrypt(acc.passwordEnc))
        assertFalse(File(ctx.filesDir, "state.json").exists())
        val p = ctx.getSharedPreferences("settings", Context.MODE_PRIVATE)
        assertFalse(p.contains("server")); assertFalse(p.contains("password"))
        assertEquals(1, Settings.load(ctx).accounts.size)   // ein zweites Laden übernimmt nichts doppelt
    }

    /** Ein abgebrochener Durchlauf (JobScheduler hat den Job gestoppt) holt keinen weiteren Zugang mehr. */
    @Test
    fun cancelledRunFetchesNothing() {
        val acc = account("geheim")
        UpdateJobService.run(ctx, UpdateJobService.MODE_FORCE, cancelled = { true })
        assertEquals(AccountData(), Repository.load(ctx, acc))
        UpdateJobService.run(ctx, UpdateJobService.MODE_FORCE)
        assertEquals("", Repository.load(ctx, acc).error)
        assertEquals(2, Repository.load(ctx, acc).children.size)
    }
}
