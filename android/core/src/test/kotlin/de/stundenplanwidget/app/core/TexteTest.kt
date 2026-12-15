package de.stundenplanwidget.app.core

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.lang.reflect.Modifier

/** Jede Textfunktion setzt alle ihre Werte ein (GU-11): ein vergessener oder verdrehter Platzhalter fiele sonst erst dem Nutzer auf. */
class TexteTest {
    @Test fun jedeFunktionNenntJedenWertImText() {
        val funktionen = Texte::class.java.declaredMethods.filter {
            !Modifier.isPrivate(it.modifiers) && !it.isSynthetic && it.returnType == String::class.java && it.parameterCount > 0 &&
                it.parameterTypes.all { t -> t == String::class.java || t == Int::class.javaPrimitiveType }
        }
        assertTrue(funktionen.size > 40)
        for (f in funktionen) {
            val werte: List<Any> = f.parameterTypes.mapIndexed { i, t -> if (t == String::class.java) "§${i}§" else (2 + i) as Any }
            val text = f.invoke(Texte, *werte.toTypedArray()) as String
            for (w in werte) assertTrue("${f.name}: $w fehlt in „$text“", text.contains(w.toString()))
            assertFalse("${f.name}: $text", text.contains("\${") || text.contains("{") || text.contains("}"))
        }
    }

    @Test fun einzahlUndMehrzahlDerVerschiebung() {
        assertEquals("1 Tag früher", Texte.verschiebungFrueher(1))
        assertEquals("2 Tage früher", Texte.verschiebungFrueher(2))
        assertEquals("1 Tag später", Texte.verschiebungSpaeter(1))
        assertEquals("2 Tage später", Texte.verschiebungSpaeter(2))
    }
}
