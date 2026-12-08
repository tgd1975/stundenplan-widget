package de.stundenplanwidget.app.core

import java.net.InetAddress
import java.net.Socket
import javax.net.ssl.HttpsURLConnection
import javax.net.ssl.SSLSocket
import javax.net.ssl.SSLSocketFactory

/*
 * SI-5 (docs/entwicklung/sicherheit.md): mindestens TLS 1.2. Android 8 und 9 handeln sonst auch
 * TLS 1.0/1.1 aus, wenn ein Server nichts Neueres anbietet.
 *
 * Die Fabrik schränkt nur die Protokolle ein. Zertifikat und Rechnername prüft weiter das System:
 * kein eigener TrustManager, kein HostnameVerifier.
 */
internal class Tls12SocketFactory(private val system: SSLSocketFactory) : SSLSocketFactory() {

    private fun restrict(socket: Socket): Socket {
        // Kein SSL-Socket: lieber abbrechen als unbeschränkt verbinden.
        val s = socket as SSLSocket
        s.enabledProtocols = s.supportedProtocols.filter { it in PROTOCOLS }.toTypedArray()
        return s
    }

    override fun getDefaultCipherSuites(): Array<String> = system.defaultCipherSuites
    override fun getSupportedCipherSuites(): Array<String> = system.supportedCipherSuites

    override fun createSocket(): Socket = restrict(system.createSocket())
    override fun createSocket(s: Socket, host: String, port: Int, autoClose: Boolean): Socket =
        restrict(system.createSocket(s, host, port, autoClose))
    override fun createSocket(host: String, port: Int): Socket = restrict(system.createSocket(host, port))
    override fun createSocket(host: String, port: Int, localHost: InetAddress, localPort: Int): Socket =
        restrict(system.createSocket(host, port, localHost, localPort))
    override fun createSocket(host: InetAddress, port: Int): Socket = restrict(system.createSocket(host, port))
    override fun createSocket(address: InetAddress, port: Int, localAddress: InetAddress, localPort: Int): Socket =
        restrict(system.createSocket(address, port, localAddress, localPort))

    companion object {
        val PROTOCOLS = setOf("TLSv1.2", "TLSv1.3")

        /** Eine Instanz für alle Verbindungen, damit Android sie wiederverwenden kann. */
        val instance by lazy { Tls12SocketFactory(HttpsURLConnection.getDefaultSSLSocketFactory()) }
    }
}
