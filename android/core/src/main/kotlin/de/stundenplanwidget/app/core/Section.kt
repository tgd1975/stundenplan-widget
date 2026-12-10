package de.stundenplanwidget.app.core

/**
 * Die Bereiche, die ein Widget zeigen kann: Schlüssel, Titel und Text ohne Einträge an einer Stelle (RFB-37).
 * Begriffe wie in WebUntis: Klassenbucheinträge und Abwesenheiten sind getrennt; [MESSAGES] gilt für den Zugang,
 * nicht für ein Kind. Die Reihenfolge der Konstanten ist die der Sammel-Liste.
 *
 * Die Schlüssel bleiben Zeichenketten – sie stehen im Zwischenspeicher (ChildData.errors) und in den Einstellungen
 * der Widgets. Was zu einem Bereich in der Oberfläche gehört, steht in der Plattformschicht
 * als `when` über diese Aufzählung: ein neuer Bereich ohne Zweig lässt den Bau scheitern.
 */
enum class Section(val key: String, val title: String, val empty: String) {
    TIMETABLE("timetable", Texte.bereichStundenplan, Texte.leerStundenplan),
    HOMEWORK("homework", Texte.bereichHausuebungen, Texte.leerHausuebungen),
    EXAMS("exams", Texte.bereichTests, Texte.leerTests),
    CLASSREG("classreg", Texte.bereichKlassenbuch, Texte.leerKlassenbuch),
    ABSENCES("absences", Texte.bereichAbwesenheiten, Texte.leerAbwesenheiten),
    MESSAGES("messages", Texte.bereichMitteilungen, Texte.leerMitteilungen);

    companion object {
        fun of(key: String?): Section? = values().firstOrNull { it.key == key }

        /** Die Bereiche zu den Schlüsseln, in der festen Reihenfolge; unbekannte fallen weg. */
        fun ofKeys(keys: Collection<String>): List<Section> = values().filter { it.key in keys }
    }
}
