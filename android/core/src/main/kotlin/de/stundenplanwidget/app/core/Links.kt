package de.stundenplanwidget.app.core

/** Adressen der Info-Seite (wie WEBSITE und ISSUES in linux/stundenplan.py). Alle https (SI-5). */
object Links {
    const val WEBSITE = "https://tgd1975.github.io/stundenplan-widget/"
    const val ANLEITUNG = WEBSITE + "anleitung/android/"
    const val QUELLTEXT = "https://github.com/tgd1975/stundenplan-widget"
    const val PROBLEM = "https://github.com/tgd1975/stundenplan-widget/issues/new/choose"

    const val GERAET_TEXT = "Auf meinem Gerät geprüft"
    const val GERAET_VORLAGE = "https://github.com/tgd1975/stundenplan-widget/issues/new?template=geraet.yml"
    /** Wert des Felds „Plattform“ in .github/ISSUE_TEMPLATE/geraet.yml (wie im Platzhalter dort). */
    const val PLATTFORM = "Android"

    /**
     * Adresse der Issue-Vorlage geraet.yml, schon ausgefüllt (wie geraet_link in linux/stundenplan.py; die Namen sind die
     * ids der Felder). Werte getrimmt, UTF-8, jedes Byte außer A-Z a-z 0-9 - . _ ~ als %XX; ein leerer Wert fällt weg.
     * Nie Rechner-, Benutzername, Seriennummer oder Zugang (SI-7).
     */
    fun geraetLink(plattform: String, geraet: String, system: String, version: String): String {
        val sb = StringBuilder(GERAET_VORLAGE)
        for ((name, wert) in listOf("plattform" to plattform, "geraet" to geraet, "system" to system, "version" to version)) {
            val v = wert.trim()
            if (v.isNotEmpty()) sb.append('&').append(name).append('=').append(prozent(v))
        }
        return sb.toString()
    }

    /** Hersteller und Modell zu einem Gerätenamen; steht der Hersteller schon am Anfang des Modells, nicht doppelt. */
    fun geraetModell(hersteller: String?, produkt: String?): String {
        val h = (hersteller ?: "").trim()
        val p = (produkt ?: "").trim()
        return if (h.isEmpty() || p.lowercase().startsWith(h.lowercase())) p else "$h $p".trim()
    }

    /** Eigene Kodierung statt Uri.encode: das lässt ( ) ' * ! stehen, die anderen Plattformen kodieren sie. */
    private fun prozent(text: String): String {
        val sb = StringBuilder()
        for (b in text.toByteArray(Charsets.UTF_8)) {
            val c = b.toInt() and 0xFF
            val ch = c.toChar()
            if (c < 128 && (ch in 'A'..'Z' || ch in 'a'..'z' || ch in '0'..'9' || ch == '-' || ch == '.' || ch == '_' || ch == '~')) sb.append(ch)
            else sb.append('%').append("0123456789ABCDEF"[c shr 4]).append("0123456789ABCDEF"[c and 15])
        }
        return sb.toString()
    }
}
