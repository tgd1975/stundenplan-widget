package de.stundenplanwidget.app.core

/**
 * Text eines Fehlers für Protokolle, Absturzberichte und Logcat (SI-7): nur der Typ der Ausnahme und die Aufrufe der
 * Stapelzeilen – nie ihre Meldung (sie kann Namen, Schule, Server oder Texte vom Server enthalten). Eine
 * [UntisException] nennt zusätzlich ihren festen Berichtstext ([UntisException.report]).
 */
object ErrorReport {
    private const val MAX_FRAMES = 40
    private const val MAX_CAUSES = 5

    /** Ersatz für eine Ausnahme, die ans System weitergegeben wird: Typ im Text, Stapel von [e], keine Meldung, keine Ursache. */
    class Sanitized(typeName: String) : RuntimeException(typeName)

    fun sanitized(e: Throwable): Throwable {
        val name = e.javaClass.name + (if (e is UntisException) " (${e.report()})" else "")
        return Sanitized(name).also { it.stackTrace = e.stackTrace }
    }

    fun describe(e: Throwable): String = buildString {
        var cur: Throwable? = e
        var depth = 0
        while (cur != null && depth < MAX_CAUSES) {
            if (depth > 0) append("Caused by: ")
            append(cur.javaClass.name)
            if (cur is UntisException) append(" (").append(cur.report()).append(')')
            append('\n')
            for (frame in cur.stackTrace.take(MAX_FRAMES)) append("\tat ").append(frame).append('\n')
            cur = cur.cause?.takeIf { it !== cur }
            depth++
        }
    }.trimEnd()
}
