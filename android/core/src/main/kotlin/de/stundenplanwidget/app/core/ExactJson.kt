package de.stundenplanwidget.app.core

/**
 * Eine Zahl aus einer JSON-Antwort mit ihrem Rohtext: beliebig groß oder klein, in jeder Schreibweise (Exponent,
 * Nachkommastellen). org.json macht daraus ein Long oder ein Double und verliert dabei Stellen (1e400 wird
 * Infinity); die Diagnose braucht aber den genauen Wert, um gleiche Kennungen gleich zu nummerieren (SI-7).
 */
class JsonNumber(val text: String) {
    override fun toString() = text
}

/**
 * Ein strenger JSON-Leser für die Diagnose: behält die Reihenfolge der Schlüssel (LinkedHashMap) und liest Zahlen als
 * [JsonNumber] (Rohtext). Liefert Map, List, String, Boolean, [JsonNumber] oder null. Fehler (kein JSON, zu tief
 * verschachtelt) als IllegalArgumentException.
 */
object ExactJson {
    private const val MAX_DEPTH = 500
    private val NUMBER = Regex("-?(0|[1-9][0-9]*)(\\.[0-9]+)?([eE][+-]?[0-9]+)?")

    fun parse(text: String): Any? {
        val p = Parser(text)
        val v = p.value(0)
        p.ws()
        require(p.i == text.length) { "Text nach dem JSON" }
        return v
    }

    private class Parser(val s: String) {
        var i = 0

        fun ws() { while (i < s.length && (s[i] == ' ' || s[i] == '\t' || s[i] == '\r' || s[i] == '\n')) i++ }

        private fun peek(): Char { require(i < s.length) { "Ende des Textes" }; return s[i] }

        fun value(depth: Int): Any? {
            require(depth <= MAX_DEPTH) { "zu tief" }
            ws()
            return when (val c = peek()) {
                '{' -> obj(depth)
                '[' -> arr(depth)
                '"' -> str()
                't' -> lit("true", true)
                'f' -> lit("false", false)
                'n' -> lit("null", null)
                else -> if (c == '-' || c in '0'..'9') num() else throw IllegalArgumentException("Zeichen")
            }
        }

        private fun lit(word: String, v: Any?): Any? {
            require(s.startsWith(word, i)) { "Wert" }
            i += word.length
            return v
        }

        private fun obj(depth: Int): Map<String, Any?> {
            val m = LinkedHashMap<String, Any?>()
            i++; ws()
            if (peek() == '}') { i++; return m }
            while (true) {
                ws()
                val k = str()
                ws()
                require(peek() == ':') { "Doppelpunkt" }; i++
                m[k] = value(depth + 1)
                ws()
                when (peek()) { ',' -> i++; '}' -> { i++; return m }; else -> throw IllegalArgumentException("Objekt") }
            }
        }

        private fun arr(depth: Int): List<Any?> {
            val l = ArrayList<Any?>()
            i++; ws()
            if (peek() == ']') { i++; return l }
            while (true) {
                l += value(depth + 1)
                ws()
                when (peek()) { ',' -> i++; ']' -> { i++; return l }; else -> throw IllegalArgumentException("Array") }
            }
        }

        private fun str(): String {
            require(peek() == '"') { "Text" }; i++
            val b = StringBuilder()
            while (true) {
                val c = peek(); i++
                when (c) {
                    '"' -> return b.toString()
                    '\\' -> {
                        val e = peek(); i++
                        when (e) {
                            'n' -> b.append('\n'); 't' -> b.append('\t'); 'r' -> b.append('\r'); 'b' -> b.append('\b')
                            'f' -> b.append('\u000c'); '/' -> b.append('/'); '\\' -> b.append('\\'); '"' -> b.append('"')
                            'u' -> {
                                require(i + 4 <= s.length) { "Escape" }
                                b.append(s.substring(i, i + 4).toInt(16).toChar()); i += 4
                            }
                            else -> throw IllegalArgumentException("Escape")
                        }
                    }
                    else -> b.append(c)
                }
            }
        }

        private fun num(): JsonNumber {
            val start = i
            while (i < s.length && s[i] in "+-0123456789.eE") i++
            val t = s.substring(start, i)
            require(NUMBER.matches(t)) { "Zahl" }
            return JsonNumber(t)
        }
    }
}
