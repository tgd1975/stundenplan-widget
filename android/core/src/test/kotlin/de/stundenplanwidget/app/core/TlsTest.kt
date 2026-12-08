package de.stundenplanwidget.app.core

import org.junit.Assert.assertTrue
import org.junit.Test
import java.net.InetAddress
import java.net.ServerSocket
import java.net.Socket
import javax.net.ssl.SSLSocket
import javax.net.ssl.SSLSocketFactory

/** SI-5: Jeder Socket der Fabrik erlaubt nur TLS 1.2 und neuer. Den Handschlag prüft TlsDeviceTest. */
class TlsTest {
    /** Wie ein altes Android: alles eingeschaltet, was der Socket überhaupt kann. */
    private class Old(private val real: SSLSocketFactory) : SSLSocketFactory() {
        private fun open(s: Socket) = (s as SSLSocket).also { it.enabledProtocols = it.supportedProtocols }
        override fun getDefaultCipherSuites(): Array<String> = real.defaultCipherSuites
        override fun getSupportedCipherSuites(): Array<String> = real.supportedCipherSuites
        override fun createSocket(): Socket = open(real.createSocket())
        override fun createSocket(s: Socket, host: String, port: Int, autoClose: Boolean) =
            open(real.createSocket(s, host, port, autoClose))
        override fun createSocket(host: String, port: Int) = open(real.createSocket(host, port))
        override fun createSocket(host: String, port: Int, localHost: InetAddress, localPort: Int) =
            open(real.createSocket(host, port, localHost, localPort))
        override fun createSocket(host: InetAddress, port: Int) = open(real.createSocket(host, port))
        override fun createSocket(address: InetAddress, port: Int, localAddress: InetAddress, localPort: Int) =
            open(real.createSocket(address, port, localAddress, localPort))
    }

    @Test fun onlyTls12AndNewer() {
        val old = Old(SSLSocketFactory.getDefault() as SSLSocketFactory)
        assertTrue("TLSv1.1" in (old.createSocket() as SSLSocket).enabledProtocols)
        val f = Tls12SocketFactory(old)
        val lo = InetAddress.getByName("127.0.0.1")
        ServerSocket(0, 50, lo).use { server ->
            val port = server.localPort
            val sockets = listOf(
                f.createSocket(),
                f.createSocket(Socket(lo, port), "localhost", port, true),
                f.createSocket("127.0.0.1", port),
                f.createSocket("127.0.0.1", port, lo, 0),
                f.createSocket(lo, port),
                f.createSocket(lo, port, lo, 0),
            )
            for (s in sockets) {
                val enabled = (s as SSLSocket).enabledProtocols.toList()
                assertTrue(enabled.toString(), "TLSv1.2" in enabled && Tls12SocketFactory.PROTOCOLS.containsAll(enabled))
                s.close()
            }
        }
    }
}
