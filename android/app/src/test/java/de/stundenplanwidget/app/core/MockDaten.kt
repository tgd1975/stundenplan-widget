package de.stundenplanwidget.app.core

import java.io.File

/** Fiktive Werte aus tools/mock_untis.py (SI-7: Tests nutzen nur diese Namen, Schulen und Geburtstage). Arbeitsverzeichnis ist app/ (Gradle). */
object MockDaten {
    private val source: String by lazy { File("../../tools/mock_untis.py").readText() }

    fun string(name: String): String = Regex("""^$name = "([^"]*)"""", RegexOption.MULTILINE).find(source)!!.groupValues[1]

    /** Geburtstag des Schülers (STUDENTS-Kennung) als „TT.MM.JJJJ“. */
    fun geburtstag(id: Int): String {
        val body = Regex("""^GEBURTSTAGE = \{(.*)\}""", RegexOption.MULTILINE).find(source)!!.groupValues[1]
        val iso = Regex("""$id: "([^"]*)"""").find(body)!!.groupValues[1]
        return iso.split("-").reversed().joinToString(".")
    }

    /** Geburtstag des Schülers (STUDENTS-Kennung) als „JJJJ-MM-TT“, wie ihn WebUntis liefert. */
    fun geburtstagIso(id: Int): String {
        val body = Regex("""^GEBURTSTAGE = \{(.*)\}""", RegexOption.MULTILINE).find(source)!!.groupValues[1]
        return Regex("""$id: "([^"]*)"""").find(body)!!.groupValues[1]
    }

    val server: String get() = string("FIKTIVER_SERVER")
    val server2: String get() = string("FIKTIVER_SERVER_2")
    val schuleBindestrich: String get() = string("SCHULE_MIT_BINDESTRICH")
    val schuleLeerzeichen: String get() = string("SCHULE_MIT_LEERZEICHEN")

    val schalttag: String get() = string("GEBURTSTAG_SCHALTTAG").split("-").reversed().joinToString(".")
}
