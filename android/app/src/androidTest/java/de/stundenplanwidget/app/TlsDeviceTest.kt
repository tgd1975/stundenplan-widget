package de.stundenplanwidget.app

import androidx.test.ext.junit.runners.AndroidJUnit4
import androidx.test.platform.app.InstrumentationRegistry
import de.stundenplanwidget.app.core.Http
import de.stundenplanwidget.app.core.Untis
import de.stundenplanwidget.app.core.UntisException
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Assume.assumeTrue
import org.junit.Test
import org.junit.runner.RunWith
import java.io.DataInputStream
import java.net.InetAddress
import java.net.ServerSocket
import java.util.Collections
import kotlin.concurrent.thread

/**
 * SI-5: mindestens TLS 1.2, geprüft mit dem TLS des Geräts. Ein Server im Test antwortet auf den
 * ersten Gruß der App (ClientHello) mit einer bestimmten Version; lehnt die App sie ab, schickt sie
 * die Meldung „protocol_version“. Ein Zertifikat braucht es dafür nicht.
 */
@RunWith(AndroidJUnit4::class)
class TlsDeviceTest {
    private val protocolVersion = 70

    /** Je Verbindung die Fehlermeldung der App (Alert), -1 ohne Meldung. [minor]: 1 = TLS 1.0 … 3 = TLS 1.2. */
    private fun alerts(minor: Int): List<Int> {
        val result = Collections.synchronizedList(ArrayList<Int>())
        val server = ServerSocket(0, 50, InetAddress.getByName("127.0.0.1"))
        val serving = thread {
            while (true) {
                val socket = try { server.accept() } catch (_: Exception) { break }
                var alert = -1
                try {
                    socket.use {
                        it.soTimeout = 5000
                        val input = DataInputStream(it.getInputStream())
                        fun record(): Pair<Int, ByteArray> {
                            val type = input.readUnsignedByte()
                            input.readUnsignedShort()
                            return type to ByteArray(input.readUnsignedShort()).also(input::readFully)
                        }
                        record()   // ClientHello
                        val hello = byteArrayOf(0x16, 3, minor.toByte(), 0, 42, 2, 0, 0, 38, 3, minor.toByte()) +
                            ByteArray(32) + byteArrayOf(0, 0xC0.toByte(), 0x14, 0)
                        it.getOutputStream().write(hello)
                        it.shutdownOutput()
                        val (type, data) = record()
                        if (type == 0x15 && data.size == 2) alert = data[1].toInt()
                    }
                } catch (_: Exception) { }
                result.add(alert)
            }
        }
        try {
            Http.http("GET", "https://127.0.0.1:${server.localPort}/", emptyMap())
            throw AssertionError("Verbindung ohne Zertifikat darf nicht gelingen")
        } catch (_: UntisException) {
        } finally {
            Thread.sleep(500)
            server.close()
            serving.join(10000)
        }
        assertTrue("keine Verbindung angekommen", result.isNotEmpty())
        return result.toList()
    }

    @Test fun refusesTls10() = assertEquals(protocolVersion, alerts(1).first())

    @Test fun refusesTls11() = assertEquals(protocolVersion, alerts(2).first())

    /** Gegenprobe: TLS 1.2 nimmt die App an (sie scheitert erst am fehlenden Zertifikat). */
    @Test fun acceptsTls12() = assertFalse(protocolVersion in alerts(3))

    /**
     * Gegen die echten Server, ohne Zugangsdaten; nur von Hand, nicht in der CI:
     * ./gradlew connectedDebugAndroidTest -Pandroid.testInstrumentationRunnerArguments.echt=ja
     */
    @Test fun realServers() {
        assumeTrue(InstrumentationRegistry.getArguments().getString("echt") != null)
        val schools = Untis.searchSchools("akademisches gymnasium")
        assertTrue(schools.isNotEmpty())
        val (status, _) = Http.http("GET", "https://${schools.first().server}/WebUntis/", emptyMap())
        assertTrue("HTTP $status", status in 200..399)
    }
}
