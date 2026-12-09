package de.stundenplanwidget.app.core

import org.junit.Assert.assertEquals
import org.junit.Test
import java.math.BigDecimal
import java.math.BigInteger

/** Was die gemeinsamen Fälle nicht sagen können: JVM-Zahlentypen und die volle Entitätentabelle. */
class ParseTest {
    /** HTML 4 kennt 252 benannte Zeichen; Stichproben quer durch die Tabelle (Referenz: Pythons html.unescape). */
    @Test fun htmlFourEntitiesAreDecoded() {
        assertEquals("© ® € £ ¥ § ° ± × ÷", Parse.unescape("&copy; &reg; &euro; &pound; &yen; &sect; &deg; &plusmn; &times; &divide;"))
        assertEquals("α β γ Ω ∑ ∞ → ♥", Parse.unescape("&alpha; &beta; &gamma; &Omega; &sum; &infin; &rarr; &hearts;"))
        assertEquals("ÀÅÆÇÈÉÑÕØÞßÿ", Parse.unescape("&Agrave;&Aring;&AElig;&Ccedil;&Egrave;&Eacute;&Ntilde;&Otilde;&Oslash;&THORN;&szlig;&yuml;"))
        assertEquals(" ", Parse.unescape("&nbsp;"))
        assertEquals("' \"", Parse.unescape("&apos; &quot;"))
        assertEquals("&unbekannt; &#99999999999;", Parse.unescape("&unbekannt; &#99999999999;"))
    }

    @Test fun dateRejectsNumbersThatWouldWrapAroundIntoRange() {
        val wraps = BigInteger.TWO.pow(64).add(BigInteger.valueOf(20261207))
        assertEquals(0, Parse.date(wraps))
        assertEquals(0, Parse.date(BigDecimal(wraps)))
        assertEquals(0, Parse.date(Double.NaN))
        assertEquals(0, Parse.date(Double.POSITIVE_INFINITY))
        assertEquals(20261207, Parse.date(BigDecimal("20261207")))
        assertEquals(20261207, Parse.date(20261207.0))
    }
}
