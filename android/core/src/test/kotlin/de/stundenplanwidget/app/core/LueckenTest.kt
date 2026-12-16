package de.stundenplanwidget.app.core

import com.sun.net.httpserver.HttpServer
import org.junit.After
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.net.InetAddress
import java.net.InetSocketAddress
import javax.net.ssl.SSLSocketFactory

/**
 * Randfälle (GU-11): die Schulsuche mit Antworten, die der Mock nicht kennt, die Fabrik für TLS und der Abrufplan mit den
 * Vorgaben der Uhr. Ein Server auf diesem Rechner antwortet mit festen Texten; nichts geht ins Internet (SI-5, SI-7).
 */
class LueckenTest {
    private var server: HttpServer? = null

    @After fun stop() { server?.stop(0); server = null; Http.allowLocalHttp = false }

    /** Ein Server, der auf /s1, /s2 … je (Status, Text) antwortet; liefert die Adressen und zählt die Aufrufe. */
    private fun stub(vararg antworten: Pair<Int, String>): Pair<List<String>, MutableList<String>> {
        val s = HttpServer.create(InetSocketAddress(InetAddress.getByName("127.0.0.1"), 0), 0)
        val gesehen = mutableListOf<String>()
        antworten.forEachIndexed { i, (status, text) ->
            s.createContext("/s${i + 1}") { ex ->
                gesehen += ex.requestURI.path
                val bytes = text.toByteArray(Charsets.UTF_8)
                ex.responseHeaders.add("Content-Type", "application/json")
                ex.sendResponseHeaders(status, bytes.size.toLong())
                ex.responseBody.use { it.write(bytes) }
            }
        }
        s.start()
        server = s
        Http.allowLocalHttp = true
        return antworten.indices.map { "http://127.0.0.1:${s.address.port}/s${it + 1}" } to gesehen
    }

    private fun fehler(block: () -> Unit): UntisException {
        try { block() } catch (e: UntisException) { return e }
        throw AssertionError("kein UntisException")
    }

    // ---------------------------------------------------------------- Schulsuche

    @Test fun suchtextZuKurzRuftNichtsAuf() {
        val e = fehler { Untis.searchSchools(" ab ") }   // die echten Adressen (Vorgabe) werden nie erreicht
        assertEquals(-6003, e.code)
        assertEquals(Texte.fehlerSucheZuKurz, e.message)
    }

    @Test fun fehlerDesServersNenntDenFestenTextNieDieMeldung() {
        val (urls, gesehen) = stub(200 to """{"error": {"code": -8500, "message": "Max Muster"}}""", 200 to """{"result": {"schools": []}}""")
        val e = fehler { Untis.searchSchools("muster", urls, baseUrls = emptyList()) }
        assertEquals(-8500, e.code)
        assertEquals(Http.RPC_ERRORS[-8500], e.message)
        assertFalse(e.fixed, "Max Muster" in e.fixed)
        assertEquals(listOf("/s1"), gesehen)   // ein Fehler des Servers: keine zweite Adresse
    }

    @Test fun fehlerOhneCodeHatDenCodeMinusEins() {
        val (urls, _) = stub(200 to """{"error": {"message": "irgendwas"}}""")
        val e = fehler { Untis.searchSchools("muster", urls, baseUrls = emptyList()) }
        assertEquals(-1, e.code)
        assertEquals("irgendwas", e.message)
        assertEquals(Texte.fehlerWebuntisKurz, e.fixed)   // in der Diagnose steht nie die Meldung des Servers
    }

    @Test fun naechsteAdresseBeiFehlerDesServersDannTreffer() {
        val (urls, gesehen) = stub(503 to "{}", 200 to """{"result": {"schools": [{"displayName": "Gymnasium", "loginName": "gym-test", "server": "a.test", "serverUrl": "https://a.test", "address": "Ort"}]}}""")
        val schools = Untis.searchSchools("muster", urls, baseUrls = emptyList())
        assertEquals(listOf("/s1", "/s2"), gesehen)
        assertEquals(listOf("gym-test"), schools.map { it.loginName })
    }

    @Test fun statusAb400MitLesbarerAntwortIstEinFehlerUndDieLetzteAdresseZaehlt() {
        val (urls, gesehen) = stub(503 to "{}", 404 to "{}")
        val e = fehler { Untis.searchSchools("muster", urls, baseUrls = emptyList()) }
        assertEquals(404, e.code)
        assertEquals(listOf("/s1", "/s2"), gesehen)
    }

    @Test fun ohneAdresseSagtDieSucheNichtErreichbar() {
        val e = fehler { Untis.searchSchools("muster", emptyList(), baseUrls = emptyList()) }
        assertEquals(Texte.fehlerSucheNichtErreichbar, e.message)
    }

    @Test fun antwortOhneObjektIstUnerwartet() {
        val (urls, _) = stub(200 to "[1, 2]")
        val e = fehler { Untis.searchSchools("muster", urls, baseUrls = emptyList()) }
        assertEquals(0, e.code)   // wie eine fehlende Verbindung: die nächste Adresse (hier keine) bekommt das Wort
    }

    // ---------------------------------------------------------------- TLS, Abrufplan, Bereiche

    @Test fun fabrikGibtDieSchluesselfolgenDesSystemsWeiter() {
        val system = SSLSocketFactory.getDefault() as SSLSocketFactory
        val f = Tls12SocketFactory(system)
        assertArrayEquals(system.defaultCipherSuites, f.defaultCipherSuites)
        assertArrayEquals(system.supportedCipherSuites, f.supportedCipherSuites)
    }

    @Test fun abrufplanMitDerUhrDesSystems() {
        val jetzt = System.currentTimeMillis()
        assertTrue(Refresh.due(AccountData(), 0, 60_000))                       // nie geladen
        assertFalse(Refresh.due(AccountData(fetchedAt = jetzt), 0, 3_600_000))  // eben geladen, Uhr und Zeitzone aus der Vorgabe
    }

    @Test fun bereichNachSchluessel() {
        assertEquals(Section.EXAMS, Section.of("exams"))
        assertNull(Section.of("gibt-es-nicht"))
        assertNull(Section.of(null))
    }
}
