package de.stundenplanwidget.app.core

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.time.LocalDateTime

/** Widget-Inhalte: Kinderwahl, Wechsel, Fehler, Design – ohne Android. */
class PresentTest {
    private val now = LocalDateTime.of(2026, 11, 30, 7, 0)
    private val max = ChildData(Child(1234, "Max Muster", 71, "8b"), lessons = Faelle.webuntisStunden(),
        homework = listOf(Homework(1, "Englisch", 20261201, text = "Vokabeln"), Homework(2, "Deutsch", 20261203, completed = true)),
        exams = listOf(Exam(1, 20261202, 800, 930, "Mathematik", "Schularbeit", text = "Brüche", rooms = "101")),
        classreg = listOf(ClassregItem("absence", 20261125, 800, 1310, title = "Krankheit", status = "offen", excused = false),
            ClassregItem("entry", 20261127, title = "Hausübung vergessen", subject = "Deutsch")))
    private val mia = ChildData(Child(1235, "Mia Muster", 52, "5a"), errors = mapOf("homework" to "Keine Berechtigung (von der Schule nicht freigegeben)."))
    private val eltern = AccountView("a1", "eltern", AccountData(listOf(max, mia),
        listOf(Message(31, "message", 20261129, subject = "Elternabend", unread = true)), fetchedAt = 1))

    private fun screen(kind: WidgetKind, spec: WidgetSpec = WidgetSpec(), accounts: List<AccountView> = listOf(eltern),
                       aliases: Map<String, String> = emptyMap(), look: Look = Look(), loading: Boolean = false) =
        Present.screen(kind, accounts, aliases, Display(), spec, now, loading, look)

    @Test fun switchingBetweenChildren() {
        val a = screen(WidgetKind.TIMETABLE)
        assertEquals("Heute", a.title); assertEquals("Max Muster", a.kidName); assertEquals("1/2", a.kidPos)
        assertTrue(a.canSwitch); assertEquals(5, a.rows.size); assertEquals(RowType.LESSON, a.rows[0].type)
        val b = screen(WidgetKind.TIMETABLE, WidgetSpec(index = 1))
        assertEquals("Mia Muster", b.kidName); assertEquals("2/2", b.kidPos); assertTrue(b.rows.isEmpty())
        assertEquals("Max Muster", screen(WidgetKind.TIMETABLE, WidgetSpec(index = 2)).kidName)    // ringsum
        assertEquals("Mia Muster", screen(WidgetKind.TIMETABLE, WidgetSpec(index = -1)).kidName)
    }

    /**
     * Entfall (RFE-3, wie unter Linux): Fach durchgestrichen und rot, Balken und Pill rot, der Rest der Zeile in faded –
     * auch wenn die Stunde schon vorbei ist, das Rot bleibt. Laufende Stunde mit Balken in accent.
     */
    @Test fun cancelledAndCurrentLessons() {
        val day = DayView(java.time.LocalDate.of(2026, 12, 7), true, "Heute", "", listOf(
            Lesson(20261207, 800, 845, "D", "Deutsch", periodFrom = "1"),
            Lesson(20261207, 850, 935, "M", "Mathematik", periodFrom = "2"),
            Lesson(20261207, 950, 1035, "E", "Englisch", code = "cancelled", periodFrom = "3"),
            Lesson(20261207, 750, 840, "B", "Biologie", code = "cancelled", periodFrom = "0")))
        val rows = Present.timetableRows(day, Display(), LocalDateTime.of(2026, 12, 7, 9, 0))
        val (past, current, cancelled, pastCancelled) = rows
        assertTrue(past.faded); assertEquals(Accent.NONE, past.bar)
        assertTrue(current.current); assertFalse(current.faded); assertEquals(Accent.BLUE, current.bar)
        assertTrue(cancelled.faded); assertTrue(cancelled.strike); assertEquals(Accent.RED, cancelled.titleAccent)
        assertEquals(Accent.RED, cancelled.bar); assertEquals("Entfall" to Accent.RED, cancelled.pill to cancelled.pillAccent)
        assertTrue(pastCancelled.faded); assertTrue(pastCancelled.strike); assertEquals(Accent.RED, pastCancelled.titleAccent)
        assertEquals(Accent.RED, pastCancelled.bar); assertEquals(Accent.RED, pastCancelled.pillAccent)
        assertEquals(Accent.NONE, cancelled.detailAccent); assertEquals(Accent.NONE, cancelled.rightAccent)
    }

    private val tag7 = LocalDateTime.of(2026, 12, 7, 10, 20)
    private val plan = DayView(java.time.LocalDate.of(2026, 12, 7), true, "Heute", "", listOf(
        Lesson(20261207, 745, 830, "D", "Deutsch", "BER", "Berger", room = "201", periodFrom = "1", periodTo = "1"),
        Lesson(20261207, 830, 915, "M", "Mathematik", room = "201", code = "cancelled", periodFrom = "2", periodTo = "2"),
        Lesson(20261207, 915, 1000, "E", "Englisch", "BER", "Berger", "KRA", true, "201", code = "irregular", periodFrom = "3", periodTo = "3"),
        Lesson(20261207, 1000, 1045, "GWK", "GWK", room = "203", roomOrg = "302", roomChanged = true, code = "irregular", periodFrom = "4", periodTo = "5"),
        Lesson(20261207, 1045, 1130, "Ph", "Physik", room = "PH2", lsType = "ex", periodFrom = "6", periodTo = "6")))

    /** Kompakte Sicht: eine Zeile je Stunde (Nummer, „von–bis“, Fach, Raum, Pill), die zweite Zeile fällt weg. */
    @Test fun compactTimetableRows() {
        val rows = Present.timetableRows(plan, Display(), tag7, "a1", compact = true)
        assertTrue(rows.all { it.compact && it.end.isEmpty() && it.detail.isEmpty() && it.accountId == "a1" })
        assertEquals(listOf("07:45–08:30", "08:30–09:15", "09:15–10:00", "10:00–10:45", "10:45–11:30"), rows.map { it.start })
        assertEquals(listOf("1", "2", "3", "4–5", "6"), rows.map { it.period })
        assertEquals(listOf("", "Entfall", "Vertretung", "Raum", "Prüfung"), rows.map { it.pill })
        assertEquals(listOf(Accent.NONE, Accent.RED, Accent.ORANGE, Accent.ORANGE, Accent.PURPLE), rows.map { it.pillAccent })
        assertEquals(listOf(Accent.NONE, Accent.RED, Accent.ORANGE, Accent.ORANGE, Accent.PURPLE), rows.map { it.bar })
        assertTrue(rows[3].current); assertFalse(rows[2].current)           // Balken der laufenden mit Änderung: orange, Hervorhebung bleibt
        assertTrue(rows[0].faded); assertTrue(rows[1].faded); assertTrue(rows[1].strike)
        assertEquals(Accent.ORANGE, rows[3].rightAccent); assertEquals("203", rows[3].right)
        assertEquals(Accent.RED, rows[1].titleAccent)
        // ausführlich bleibt der Standard
        val full = Present.timetableRows(plan, Display(), tag7)
        assertFalse(full[0].compact); assertEquals("07:45", full[0].start); assertEquals("08:30", full[0].end)
        assertEquals("Berger", full[0].detail)
    }

    @Test fun compactWithoutGridHidesPeriod() {
        val ohne = plan.copy(lessons = plan.lessons.map { it.copy(periodFrom = "", periodTo = "") })
        assertTrue(Present.timetableRows(ohne, Display(), tag7, compact = true).all { it.period == null })
    }

    @Test fun compactDefaultByKind() {
        assertTrue(WidgetSpec.compactFor(WidgetKind.COMBINED, null))          // neues Sammelwidget: kompakt
        assertFalse(WidgetSpec.compactFor(WidgetKind.TIMETABLE, null))        // Stundenplan: ausführlich
        assertFalse(WidgetSpec.compactFor(WidgetKind.COMBINED, false))        // gespeichertes Aus bleibt aus
        assertTrue(WidgetSpec.compactFor(WidgetKind.TIMETABLE, true))
    }

    @Test fun compactSettingInScreens() {
        val tag = LocalDateTime.of(2026, 11, 30, 10, 20)
        val spec = WidgetSpec(compact = true)
        val s = Present.screen(WidgetKind.TIMETABLE, listOf(eltern), emptyMap(), Display(), spec, tag)
        assertTrue(s.rows.all { it.compact })
        assertFalse(Present.screen(WidgetKind.TIMETABLE, listOf(eltern), emptyMap(), Display(), WidgetSpec(), tag).rows.any { it.compact })
        val sammel = Present.screen(WidgetKind.COMBINED, listOf(eltern), emptyMap(), Display(), WidgetSpec(compact = true, sections = listOf("timetable")), tag)
        assertTrue(sammel.rows.filter { it.type == RowType.LESSON }.all { it.compact })
    }

    /** Laufende Stunde bei knappem Platz oben: Index der Zeile im Screen (Android scrollt dorthin). */
    @Test fun focusRowOfTheRunningLesson() {
        val tag = LocalDateTime.of(2026, 11, 30, 10, 20)
        val s = Present.screen(WidgetKind.TIMETABLE, listOf(eltern), emptyMap(), Display(), WidgetSpec(), tag)
        assertEquals(Rules.lessonFocus(Rules.pickDay(max.lessons, tag)!!.lessons, tag), s.focus)
        assertTrue(s.focus >= 0)
        val sammel = Present.screen(WidgetKind.COMBINED, listOf(eltern), emptyMap(), Display(), WidgetSpec(sections = listOf("timetable")), tag)
        assertEquals(RowType.LESSON, sammel.rows[sammel.focus].type)
        assertEquals(s.rows[s.focus].title, sammel.rows[sammel.focus].title)
        assertEquals(-1, Present.screen(WidgetKind.HOMEWORK, listOf(eltern), emptyMap(), Display(), WidgetSpec(), tag).focus)
        // morgen: keine Hervorhebung, kein Fokus
        val abends = Present.screen(WidgetKind.TIMETABLE, listOf(eltern), emptyMap(), Display(), WidgetSpec(), LocalDateTime.of(2026, 11, 30, 20, 0))
        assertEquals(-1, abends.focus)
    }

    /** Überfällige Hausübungen: Einstellung je Widget; zuerst, rot; Standard wie bisher. */
    @Test fun overdueHomework() {
        val kind = ChildData(Child(1234, "Max Muster", 71, "8b"), homework = listOf(
            Homework(1, "M", 20261204, text = "alt"), Homework(2, "D", 20261208, text = "morgen"),
            Homework(3, "E", 20261129, text = "zu alt"), Homework(4, "B", 20261205, completed = true)))
        val acc = listOf(AccountView("a1", "eltern", AccountData(listOf(kind), fetchedAt = 1)))
        val heute = LocalDateTime.of(2026, 12, 7, 9, 0)
        val aus = Present.screen(WidgetKind.HOMEWORK, acc, emptyMap(), Display(), WidgetSpec(), heute)
        assertEquals(listOf("D"), aus.rows.map { it.title })
        val an = Present.screen(WidgetKind.HOMEWORK, acc, emptyMap(), Display(), WidgetSpec(overdue = true), heute)
        assertEquals(listOf("M", "D"), an.rows.map { it.title })
        assertEquals(Accent.RED, an.rows[0].bar); assertEquals(Accent.RED, an.rows[0].leftAccent); assertEquals("Fr 04.12.", an.rows[0].left)
        assertEquals(Accent.ORANGE, an.rows[1].bar)
        val sammel = Present.screen(WidgetKind.COMBINED, acc, emptyMap(), Display(), WidgetSpec(overdue = true, sections = listOf("homework")), heute)
        assertEquals(listOf("M", "D"), sammel.rows.filter { it.type == RowType.ITEM }.map { it.title })
    }

    /** „Entschuldigte ausblenden“ (Vorgabe 7 Tage) und „Gelesene ausblenden“ (Vorgabe 14), je Widget; 0 = nie. */
    @Test fun hideExcusedAndRead() {
        val kind = ChildData(Child(1234, "Max Muster", 71, "8b"), classreg = listOf(
            ClassregItem("absence", 20261201, title = "Zahnarzt", excused = true),      // 6 Tage her
            ClassregItem("absence", 20261129, title = "Feier", excused = true),         // 8 Tage
            ClassregItem("absence", 20261117, title = "Krankheit", excused = false),
            ClassregItem("late", 20261116, title = "Bus")))
        val msgs = listOf(Message(1, "message", 20261124, 800, "Wandertag"),           // 13 Tage her
            Message(2, "message", 20261122, 800, "Schulfest"),                          // 15 Tage
            Message(3, "message", 20261001, 800, "Alt, ungelesen", unread = true))
        val acc = listOf(AccountView("a1", "eltern", AccountData(listOf(kind), msgs, fetchedAt = 1)))
        val heute = LocalDateTime.of(2026, 12, 7, 9, 0)
        fun titles(k: WidgetKind, spec: WidgetSpec) =
            Present.screen(k, acc, emptyMap(), Display(), spec, heute).rows.filter { it.type == RowType.ITEM }.joinToString(" | ") { it.title }
        assertEquals("Abwesend: Zahnarzt | Abwesend: Krankheit | Verspätung: Bus", titles(WidgetKind.ABSENCES, WidgetSpec()))
        for (n in listOf(14, 0))
            assertEquals("Abwesend: Zahnarzt | Abwesend: Feier | Abwesend: Krankheit | Verspätung: Bus", titles(WidgetKind.ABSENCES, WidgetSpec(hideExcused = n)))
        assertEquals("Abwesend: Krankheit | Verspätung: Bus", titles(WidgetKind.ABSENCES, WidgetSpec(hideExcused = 3)))
        assertEquals("Wandertag | Alt, ungelesen", titles(WidgetKind.MESSAGES, WidgetSpec()))
        assertEquals("Alt, ungelesen", titles(WidgetKind.MESSAGES, WidgetSpec(hideRead = 7)))
        assertEquals("Wandertag | Schulfest | Alt, ungelesen", titles(WidgetKind.MESSAGES, WidgetSpec(hideRead = 0)))
        // Sammelwidget: beide Einstellungen wirken in ihrem Abschnitt (gekürzte Zeilen zählen bei „+ N weitere“ mit)
        fun eintraege(spec: WidgetSpec) = Present.screen(WidgetKind.COMBINED, acc, emptyMap(), Display(), spec, heute).rows
            .sumOf { if (it.type == RowType.ITEM) 1 else if (it.type == RowType.MORE) it.count else 0 }
        val bereiche = listOf("absences", "messages")
        assertEquals(5, eintraege(WidgetSpec(sections = bereiche)))
        assertEquals(7, eintraege(WidgetSpec(sections = bereiche, hideExcused = 0, hideRead = 0)))
        assertEquals(7, Rules.hideDays(null, 7)); assertEquals(14, Rules.hideDays(5, 14)); assertEquals(0, Rules.hideDays(0, 14))
    }

    @Test fun fixedChildHasNoArrows() {
        val s = screen(WidgetKind.HOMEWORK, WidgetSpec("a1:1234"))
        assertEquals("Max Muster", s.kidName); assertEquals("", s.kidPos); assertFalse(s.canSwitch)
        assertEquals(listOf("Englisch", "✓ Deutsch"), s.rows.map { it.title })
        assertEquals(Accent.ORANGE, s.rows[0].bar); assertEquals("morgen", s.rows[0].left); assertTrue(s.rows[1].faded)
        assertEquals("Mia Muster", screen(WidgetKind.HOMEWORK, WidgetSpec("mia")).kidName)   // Namensanfang wie in Python
    }

    @Test fun singleChildHidesKidRow() {
        val one = AccountView("a2", "max", AccountData(listOf(max), fetchedAt = 1))
        val s = screen(WidgetKind.EXAMS, accounts = listOf(one))
        assertEquals("", s.kidName); assertEquals("Tests", s.title)
        assertEquals(Row(RowType.ITEM, "Mathematik", bar = Accent.PURPLE, left = "Mi 02.12.", leftAccent = Accent.PURPLE,
            right = "08:00", detail = "Schularbeit · Brüche · 101", accountId = "a2"), s.rows.single())
    }

    /** TD-54: Bereich mit Fehler – der Hinweis bleibt, die rote Zeile steht darunter (wie Linux und Windows). */
    @Test fun sectionErrorStandsBelowEmptyText() {
        val s = screen(WidgetKind.HOMEWORK, WidgetSpec("a1:1235"))
        assertTrue(s.rows.isEmpty())
        assertEquals("Keine offenen Hausübungen.", s.empty)
        assertEquals("⚠ Hausübungen: Keine Berechtigung (von der Schule nicht freigegeben).", s.error)
        assertEquals("Keine Tests in den nächsten Wochen.", screen(WidgetKind.EXAMS, WidgetSpec("a1:1235")).empty)
        assertEquals("", screen(WidgetKind.EXAMS, WidgetSpec("a1:1235")).error)
    }

    /** Stundenplan ohne Stunden und mit Fehler: nur die rote Zeile, „keine Stunden“ wüssten wir nicht (wie Linux und Windows). */
    @Test fun timetableErrorWithoutLessonsHasNoEmptyText() {
        val broken = AccountView("a1", "eltern", AccountData(
            listOf(ChildData(Child(1, "Max Muster", 1, "1a"), errors = mapOf("timetable" to "Keine Verbindung"))), fetchedAt = 1))
        val s = screen(WidgetKind.TIMETABLE, accounts = listOf(broken))
        assertEquals("", s.empty); assertEquals("⚠ Stundenplan: Keine Verbindung", s.error)
        val ok = AccountView("a1", "eltern", AccountData(listOf(ChildData(Child(1, "Max Muster", 1, "1a"))), fetchedAt = 1))
        assertEquals("Keine Stunden in den nächsten zwei Wochen.", screen(WidgetKind.TIMETABLE, accounts = listOf(ok)).empty)
    }

    /** TD-54: Zugangsfehler im Fuß für alle Zugänge, auch bei einem fest gewählten Kind eines anderen Zugangs. */
    @Test fun accountErrorsOfAllAccountsInEveryWidget() {
        val broken = AccountView("b", "mutter", AccountData(error = "Benutzername oder Passwort falsch.", errorCode = -8504))
        val s = screen(WidgetKind.HOMEWORK, WidgetSpec("a1:1234"), accounts = listOf(eltern, broken))
        assertEquals("⚠ mutter: Benutzername oder Passwort falsch.", s.error)
        assertEquals(listOf("Englisch", "✓ Deutsch"), s.rows.map { it.title })
    }

    /** Liste: Überschrift je Bereich, Stundenplan ganz, sonst höchstens drei und „+ N weitere“; Kopf mit Vorname und Datum. */
    @Test fun combinedList() {
        val s = screen(WidgetKind.COMBINED)
        assertEquals("Heute", s.title); assertEquals("Mo, 30.11.", s.date); assertEquals("Max Muster", s.kidName)
        assertEquals("1/2", s.kidPos); assertTrue(s.canSwitch)
        val heads = s.rows.filter { it.type == RowType.SECTION }.map { it.title }
        assertEquals(listOf("Stundenplan – Heute (Mo, 30.11.)", "Hausübungen", "Tests", "Klassenbucheinträge",
            "Abwesenheiten", "Mitteilungen"), heads)
        assertTrue(s.rows.filter { it.type == RowType.SECTION }.all { it.titleAccent == Accent.BLUE })
        assertEquals(5, s.rows.count { it.type == RowType.LESSON })       // Stundenplan vollständig
        assertEquals(0, s.rows.count { it.type == RowType.MORE })
        assertEquals(listOf("Englisch", "✓ Deutsch"), rowsOf(s, "Hausübungen"))
        assertEquals(listOf("Hausübung vergessen"), rowsOf(s, "Klassenbucheinträge"))
        assertEquals(listOf("Elternabend"), rowsOf(s, "Mitteilungen"))
        // Mia: nichts in den Bereichen – Hinweis, darunter die Fehlerzeile des Bereichs in Rot (TD-54)
        val mia = screen(WidgetKind.COMBINED, WidgetSpec(index = 1))
        assertEquals("Heute", mia.title); assertEquals("Mia Muster", mia.kidName)
        // ohne Kinderzeile (ein Kind): Vorname und das Datum von heute
        val one = screen(WidgetKind.COMBINED, accounts = listOf(AccountView("a2", "max", AccountData(listOf(max), fetchedAt = 1))))
        assertEquals("Max", one.title); assertEquals("Mo, 30.11.", one.date); assertEquals("", one.kidName)
        val hint = mia.rows[mia.rows.indexOfFirst { it.title == "Hausübungen" } + 1]
        assertEquals(RowType.NOTE, hint.type); assertEquals(Accent.GRAY, hint.titleAccent)
        assertEquals("Keine offenen Hausübungen.", hint.title)
        val note = mia.rows[mia.rows.indexOfFirst { it.title == "Hausübungen" } + 2]
        assertEquals(RowType.NOTE, note.type); assertEquals(Accent.RED, note.titleAccent)
        assertEquals("⚠ Hausübungen: Keine Berechtigung (von der Schule nicht freigegeben).", note.title)
        assertEquals(Section.EXAMS.title, mia.rows[mia.rows.indexOfFirst { it.title == "Hausübungen" } + 3].title)   // gleich danach der nächste Abschnitt
        val tests = mia.rows[mia.rows.indexOfFirst { it.title == "Tests" } + 1]
        assertEquals("Keine Tests in den nächsten Wochen.", tests.title); assertEquals(Accent.GRAY, tests.titleAccent)
        assertEquals("", mia.error)   // nichts mehr gesammelt am Ende
    }

    @Test fun combinedListCutsWithMore() {
        val many = max.copy(homework = (1..5).map { Homework(it.toLong(), "Fach$it", 20261201 + it, text = "T$it") },
            classreg = emptyList())
        val s = screen(WidgetKind.COMBINED, WidgetSpec(sections = listOf("homework", "classreg")),
            accounts = listOf(AccountView("a1", "eltern", AccountData(listOf(many), fetchedAt = 1))))
        assertEquals(3, s.rows.count { it.type == RowType.ITEM })
        val more = s.rows.single { it.type == RowType.MORE }
        assertEquals("+ 2 weitere", more.title)
        assertEquals(RowType.ITEM, s.rows[s.rows.indexOf(more) - 1].type)
        assertEquals(listOf("Hausübungen", "Klassenbucheinträge"), s.rows.filter { it.type == RowType.SECTION }.map { it.title })
    }

    private fun rowsOf(s: Screen, heading: String): List<String> {
        val i = s.rows.indexOfFirst { it.type == RowType.SECTION && it.title == heading }
        return s.rows.drop(i + 1).takeWhile { it.type != RowType.SECTION }.map { it.title }
    }

    /** Gewählte Bereiche: feste Reihenfolge, Unbekanntes fällt weg, keiner (oder nur Unbekanntes) = alle. */
    @Test fun combinedChosenSections() {
        val spec = WidgetSpec(sections = listOf("messages", "absences", "classreg", "quatsch"))
        assertEquals(listOf(Section.CLASSREG, Section.ABSENCES, Section.MESSAGES), spec.shownSections)
        val s = screen(WidgetKind.COMBINED, spec)
        assertEquals(listOf("Klassenbucheinträge", "Abwesenheiten", "Mitteilungen"), s.rows.filter { it.type == RowType.SECTION }.map { it.title })
        assertEquals(Section.values().toList(), WidgetSpec(sections = listOf("quatsch")).shownSections)
        assertEquals(Section.values().toList(), WidgetSpec().shownSections)
    }

    @Test fun classregAndAbsencesSeparate() {
        val c = screen(WidgetKind.CLASSREG)
        assertEquals("Klassenbucheinträge", c.title); assertEquals(listOf("Hausübung vergessen"), c.rows.map { it.title })
        assertEquals("Deutsch", c.rows[0].right)
        val a = screen(WidgetKind.ABSENCES)
        assertEquals("Abwesenheiten", a.title); assertEquals(listOf("Abwesend: Krankheit"), a.rows.map { it.title })
        assertEquals("offen", a.rows[0].right); assertEquals(Accent.RED, a.rows[0].bar)
        assertEquals("Keine aktuellen Abwesenheiten.", screen(WidgetKind.ABSENCES, WidgetSpec("a1:1235")).empty)
        assertEquals("Keine Abwesenheiten in den letzten 30 Tagen.", screen(WidgetKind.ABSENCES, WidgetSpec("a1:1235", hideExcused = 0)).empty)
        // Fehler nur im betroffenen Bereich
        val noAbs = AccountView("a3", "max", AccountData(listOf(max.copy(errors = mapOf("absences" to "Keine Berechtigung."))), fetchedAt = 1))
        assertEquals("⚠ Abwesenheiten: Keine Berechtigung.", screen(WidgetKind.ABSENCES, accounts = listOf(noAbs)).error)
        assertEquals("Keine aktuellen Abwesenheiten.", screen(WidgetKind.ABSENCES, accounts = listOf(noAbs)).empty)
        assertEquals("", screen(WidgetKind.CLASSREG, accounts = listOf(noAbs)).error)
    }

    @Test fun classregNotOfferedIsNoError() {
        val off = AccountView("a3", "max", AccountData(listOf(max.copy(classreg = emptyList(),
            errors = mapOf("classreg" to Rules.CLASSREG_NOT_OFFERED))), fetchedAt = 1))
        val s = screen(WidgetKind.CLASSREG, accounts = listOf(off))
        assertEquals(Rules.CLASSREG_NOT_OFFERED, s.empty); assertEquals("", s.error)
        val c = screen(WidgetKind.COMBINED, WidgetSpec(sections = listOf("classreg")), accounts = listOf(off))
        assertEquals(Rules.CLASSREG_NOT_OFFERED, c.rows.single { it.type == RowType.NOTE }.title); assertEquals("", c.error)
    }

    @Test fun messagesWidget() {
        val msgs = listOf(Message(1, "news", 20261130, subject = "Schulfrei", preview = "Lehrerkonferenz"),
            Message(31, "message", 20261129, 1015, "Elternabend", "Schmidt", "Liebe Eltern", unread = true),
            Message(30, "message", 20261121, 800, "Wandertag", "Direktion", "Schuhe"),
            Message(20, "message", 20261001, 800, "Alt und gelesen", "Direktion"),
            Message(19, "message", 20260901, 800, "Alt, ungelesen", "Direktion", unread = true))
        val acc = AccountView("a1", "eltern", AccountData(listOf(max, mia), msgs, fetchedAt = 1))
        val s = screen(WidgetKind.MESSAGES, accounts = listOf(acc))
        assertEquals("Mitteilungen", s.title); assertFalse(s.canSwitch); assertEquals("", s.kidName)
        assertEquals(listOf("Schulfrei", "Elternabend", "Wandertag", "Alt, ungelesen"), s.rows.map { it.title })
        assertEquals(listOf("★", "✉", "✉", "✉"), s.rows.map { it.icon })
        assertEquals(listOf(Accent.BLUE, Accent.BLUE, Accent.NONE, Accent.BLUE), s.rows.map { it.bar })
        assertEquals("Schmidt", s.rows[1].right); assertEquals("gestern", s.rows[1].left)
        val broken = AccountView("a1", "eltern", AccountData(listOf(max), messagesError = "Keine Berechtigung.", fetchedAt = 1))
        val e = screen(WidgetKind.MESSAGES, accounts = listOf(broken))
        assertEquals("Keine neuen Mitteilungen.", e.empty)   // Hinweis, darunter die rote Zeile (TD-54)
        assertEquals("Keine Mitteilungen in den letzten 30 Tagen.", screen(WidgetKind.MESSAGES, WidgetSpec(hideRead = 0), accounts = listOf(broken)).empty)
        assertEquals("⚠ Mitteilungen: Keine Berechtigung.", e.error)
        val withRows = AccountView("a1", "eltern", AccountData(listOf(max), msgs, messagesError = "Keine Berechtigung.", fetchedAt = 1))
        assertEquals("⚠ Mitteilungen: Keine Berechtigung.", screen(WidgetKind.MESSAGES, accounts = listOf(withRows)).error)
    }

    @Test fun overviewAllTogether() {
        val s = screen(WidgetKind.OVERVIEW)
        assertEquals("Übersicht", s.title); assertEquals("Max, Mia", s.kidName); assertFalse(s.canSwitch)
        assertEquals("Elternabend", s.rows[0].title); assertEquals("✉", s.rows[0].icon)
        assertEquals(Accent.BLUE, s.rows[0].iconAccent)
        assertTrue(s.rows.any { it.left == "Max" && it.icon == "✗" && it.iconAccent == Accent.RED })
        val renamed = screen(WidgetKind.OVERVIEW, aliases = mapOf("a1:1234" to "Maximilian"))
        assertEquals("Maximilian, Mia", renamed.kidName)
        val single = screen(WidgetKind.OVERVIEW, WidgetSpec("a1:1234"))
        assertEquals("Max", single.kidName); assertTrue(single.rows.all { it.left.isEmpty() })
    }

    @Test fun errorsAndSetup() {
        val setup = screen(WidgetKind.TIMETABLE, accounts = emptyList())
        assertEquals(EmptyAction.SETUP, setup.action)
        val broken = AccountView("b", "max", AccountData(error = "Benutzername oder Passwort falsch.", errorCode = -8504))
        val s = screen(WidgetKind.TIMETABLE, accounts = listOf(eltern, broken))
        assertEquals("⚠ max: Benutzername oder Passwort falsch.", s.error)
        assertEquals("", screen(WidgetKind.TIMETABLE, accounts = listOf(eltern, broken), loading = true).error)
        assertEquals("⚠ Benutzername oder Passwort falsch.", screen(WidgetKind.HOMEWORK, accounts = listOf(broken)).error)
        val missing = screen(WidgetKind.EXAMS, WidgetSpec("a1:9999"))
        assertEquals(EmptyAction.CONFIGURE, missing.action)
        // Zugang des Kindes noch ohne Daten: nicht "nicht gefunden", sondern laden
        val pending = screen(WidgetKind.EXAMS, WidgetSpec("b:1234"), accounts = listOf(eltern, broken))
        assertEquals(EmptyAction.REFRESH, pending.action)
    }

    /** Leer- und Hinweistexte: Hauptsatz und Bedienhinweis je Plattform, mit einem Leerzeichen (RFB-27). */
    @Test fun emptyTextsHaveHintAfterMainSentence() {
        assertEquals("Noch nicht eingerichtet: tippen, um einen WebUntis-Zugang einzurichten.",
            screen(WidgetKind.TIMETABLE, accounts = emptyList()).empty)
        assertEquals("Kein passendes Kind gefunden. Zum Einrichten tippen.", screen(WidgetKind.EXAMS, WidgetSpec("a1:9999")).empty)
        // nichts da: immer derselbe Satz – ob der Abruf läuft, fehlschlug oder nie stattfand
        val none = AccountView("n", "max", AccountData())
        val expected = "Noch keine Daten. Tippen zum Laden."
        assertEquals(expected, screen(WidgetKind.EXAMS, accounts = listOf(none)).empty)
        assertEquals(expected, screen(WidgetKind.EXAMS, accounts = listOf(none), loading = true).empty)
        val failed = AccountView("n", "max", AccountData(error = "Keine Verbindung", errorCode = 0))
        assertEquals(expected, screen(WidgetKind.EXAMS, accounts = listOf(failed)).empty)
    }

    /** RFB-22: Übersicht und Mitteilungen geben jeder Zeile den Zugang, aus dem sie kommt – nicht den ersten. */
    @Test fun rowsCarryTheirOwnAccount() {
        val other = AccountView("a2", "mutter", AccountData(listOf(ChildData(Child(77, "Lea Muster", 9, "3c"))),
            listOf(Message(5, "message", 20261129, subject = "Ausflug", unread = true)), fetchedAt = 1))
        val both = listOf(eltern, other)
        val msgs = screen(WidgetKind.MESSAGES, accounts = both)
        assertEquals(mapOf("Elternabend" to "a1", "Ausflug" to "a2"), msgs.rows.associate { it.title to it.accountId })
        val overview = screen(WidgetKind.OVERVIEW, accounts = both)
        assertEquals(mapOf("Elternabend" to "a1", "Ausflug" to "a2"),
            overview.rows.filter { it.icon == "✉" }.associate { it.title to it.accountId })
        assertTrue(overview.rows.all { it.accountId.isNotEmpty() })
        // Einträge eines Kindes gehören zu dessen Zugang
        assertTrue(overview.rows.filter { it.left == "Max" }.all { it.accountId == "a1" })
    }

    /** RFB-22: Fehlt das fest gewählte Kind, zeigen Übersicht und Mitteilungen den Hinweis – nicht die Einträge aller Zugänge. */
    @Test fun missingKidShowsHintInOverviewAndMessages() {
        for (kind in listOf(WidgetKind.OVERVIEW, WidgetKind.MESSAGES)) {
            val s = screen(kind, WidgetSpec("a1:9999"))
            assertTrue("$kind", s.rows.isEmpty())
            assertEquals("$kind", "Kein passendes Kind gefunden. Zum Einrichten tippen.", s.empty)
            assertEquals("$kind", EmptyAction.CONFIGURE, s.action)
        }
    }

    @Test fun themeFollowsDisplayedChild() {
        val look = Look(ThemeSettings("saisonal", ""), mapOf("a1:1235" to "30.11."))   // nur Tag und Monat
        assertEquals("herbst", screen(WidgetKind.TIMETABLE, look = look).theme.key)                 // Max wird gezeigt
        val mias = screen(WidgetKind.TIMETABLE, WidgetSpec(index = 1), look = look).theme
        assertEquals("geburtstag" to "geburtstag", mias.key to mias.ornament)
        assertEquals("geburtstag", screen(WidgetKind.OVERVIEW, look = look).theme.key)               // alle Kinder
        assertEquals("herbst", screen(WidgetKind.OVERVIEW, WidgetSpec("a1:1234"), look = look).theme.key)
        assertEquals("standard", screen(WidgetKind.OVERVIEW).theme.key)
    }

    // ------------------------------------------------------------------ Nächste Stunde

    private val dienstag = LocalDateTime.of(2026, 12, 15, 8, 50)
    private val stunden = listOf(
        Lesson(20261215, 750, 840, "D", "Deutsch", "WEB", "Weber", room = "210", periodFrom = "1", periodTo = "1"),
        Lesson(20261215, 845, 935, "M", "Mathematik", "MUE", "Müller", room = "204", periodFrom = "2", periodTo = "2"),
        Lesson(20261215, 950, 1040, "E", "Englisch", "SCH", "Schmidt", room = "112", roomOrg = "105", roomChanged = true, code = "irregular", periodFrom = "3", periodTo = "3"),
        Lesson(20261215, 1050, 1140, "PH", "Physik", "BEC", room = "PH1", code = "cancelled", periodFrom = "4", periodTo = "4"))
    private val kind = AccountView("a2", "max", AccountData(listOf(ChildData(Child(7, "Max Muster", 1, "8b"), lessons = stunden)),
        fetchedAt = java.time.ZoneId.systemDefault().let { LocalDateTime.of(2026, 12, 15, 8, 12).atZone(it).toInstant().toEpochMilli() }))

    private fun next(jetzt: LocalDateTime, size: NextSize = NextSize(), accounts: List<AccountView> = listOf(kind), spec: WidgetSpec = WidgetSpec()) =
        Present.screen(WidgetKind.NEXT, accounts, emptyMap(), Display(), spec, jetzt, false, Look(), size)

    @Test fun nextLessonRowsCarrySignAndWord() {
        val s = next(dienstag)
        assertEquals("Nächste Stunde", s.title); assertEquals("Stand 08:12", s.status)
        assertEquals(listOf("Jetzt", "Dann", "Danach"), s.rows.map { it.left })
        val (jetzt, dann, danach) = s.rows
        assertTrue(jetzt.current); assertEquals(Accent.BLUE, jetzt.bar); assertEquals("2. Stunde, bis 09:35", jetzt.detail)
        assertEquals("Müller", jetzt.extra); assertEquals("204", jetzt.right)
        // ⇄ mit Wort, Raum orange
        assertEquals("⇄ Raum 112 statt 105", dann.note); assertEquals(Accent.ORANGE, dann.noteAccent)
        assertEquals(Accent.ORANGE, dann.rightAccent); assertEquals(Accent.ORANGE, dann.bar)
        // ✗ mit Wort, Fach durchgestrichen und rot
        assertTrue(danach.strike); assertEquals(Accent.RED, danach.titleAccent); assertEquals("✗ Entfall", danach.right)
        assertEquals(Accent.RED, danach.rightAccent); assertEquals(Accent.RED, danach.bar); assertEquals("", danach.note)
        assertEquals(RowType.NEXT, jetzt.type)
        // das Kind steht im Kopf (nur ein Kind: kein Name, kein Wechsel)
        assertEquals("", s.kidName); assertFalse(s.canSwitch)
    }

    @Test fun smallFormShowsTwoRowsAndTheStandOnlyFromYesterday() {
        val klein = NextSize.of(150, 140)
        assertTrue(klein.small); assertTrue(klein.narrow)
        val s = next(dienstag, klein)
        assertEquals(listOf("Jetzt", "Dann"), s.rows.map { (it.left.ifEmpty { it.detail.ifEmpty { it.note } }).substringBefore(" ").substringBefore(" · ") })
        assertEquals("", s.status)   // heute: kein Stand in den kleinen Formen
        assertEquals("Jetzt · bis 09:35", s.rows[0].detail)   // schmal: Beschriftung und Ende in einer Zeile, ohne die Nummer der Stunde
        val gestern = AccountView("a2", "max", AccountData(kind.data.children, fetchedAt = kind.data.fetchedAt - 86_400_000L))
        assertEquals("Stand gestern 08:12", next(dienstag, klein, listOf(gestern)).status)
        assertEquals("Stand gestern 08:12", next(dienstag, accounts = listOf(gestern)).status)
        // groß: Stand immer
        assertEquals("Stand 08:12", next(dienstag, NextSize.of(0, 0)).status)
        // schmal und entfallen: „✗ Entfall“ unter dem Fach, rot
        val entfall = next(LocalDateTime.of(2026, 12, 15, 10, 0), klein).rows[1]
        assertEquals("", entfall.right); assertEquals("Dann ✗ Entfall", entfall.note); assertEquals(Accent.RED, entfall.noteAccent)
        assertEquals("✗ Entfall", next(LocalDateTime.of(2026, 12, 15, 10, 0)).rows[1].right)   // sonst rechts
        // schmal und geändert: Beschriftung, Zeichen und Wort in einer Zeile unter dem Fach, der Raum bleibt rechts
        val aender = next(LocalDateTime.of(2026, 12, 15, 9, 40), klein).rows[1]
        assertEquals("Englisch", aender.title); assertEquals("112", aender.right); assertEquals("", aender.detail)
        assertEquals("Dann ⇄ Raum 112", aender.note); assertEquals(Accent.ORANGE, aender.noteAccent)
        // Pause statt Jetzt, schmal: die Beschriftung steht vor der Zeit, keine Lehrkraft
        val pause = next(LocalDateTime.of(2026, 12, 15, 9, 40), klein)
        assertEquals(listOf("Pause bis 09:50", "Englisch"), pause.rows.map { it.title })
        assertEquals("", pause.rows[1].detail); assertEquals("Dann ⇄ Raum 112", pause.rows[1].note); assertEquals("", pause.rows[1].extra); assertEquals("", pause.rows[1].left)
    }

    @Test fun headingAndEmptyTexts() {
        val schluss = next(LocalDateTime.of(2026, 12, 15, 18, 0))
        // keine weiteren Stunden geladen: nur „Schluss für heute“, als fette Überschrift in ink (wie auf allen Plattformen), kein Hinweis
        assertEquals("", schluss.empty); assertEquals(listOf(RowType.SECTION), schluss.rows.map { it.type })
        assertEquals("Schluss für heute", schluss.rows[0].title); assertEquals(Accent.NONE, schluss.rows[0].titleAccent)
        // mit einem weiteren Schultag: Überschrift, Dann, Danach – klein nur Überschrift und Dann
        val morgen = AccountView("a4", "max", AccountData(listOf(ChildData(Child(7, "Max Muster"), lessons = stunden + listOf(
            Lesson(20261216, 750, 840, "BIO", "Biologie", periodFrom = "1", periodTo = "1"), Lesson(20261216, 845, 935, "M", "Mathematik", periodFrom = "2", periodTo = "2"))))))
        val abends = LocalDateTime.of(2026, 12, 15, 18, 0)
        assertEquals(listOf(RowType.SECTION, RowType.NEXT, RowType.NEXT), next(abends, accounts = listOf(morgen)).rows.map { it.type })
        assertEquals(listOf("Schluss für heute", "Biologie"), next(abends, NextSize.of(0, 150), listOf(morgen)).rows.map { it.title })
        assertEquals("morgen 07:50", next(abends, accounts = listOf(morgen)).rows[1].detail)
        val ohneStunden = AccountView("a3", "max", AccountData(listOf(ChildData(Child(7, "Max Muster")))))
        val leer = next(dienstag, accounts = listOf(ohneStunden))
        assertEquals("", leer.empty); assertEquals(listOf("Keine Stunden in den nächsten zwei Wochen."), leer.rows.map { it.title })
        // „Jetzt“ ist gedämpft wie „Dann“, die Überschrift nicht blau
        val jetzt = next(dienstag).rows
        assertTrue(jetzt.all { it.leftAccent == Accent.NONE })
        assertTrue(next(abends, accounts = listOf(morgen)).rows.filter { it.type == RowType.SECTION }.all { it.titleAccent == Accent.NONE })
    }

    @Test fun noLessonsAndAnErrorShowOnlyTheError() {
        val fehler = AccountView("a3", "max", AccountData(listOf(ChildData(Child(7, "Max Muster"), errors = mapOf("timetable" to "Keine Berechtigung")))))
        val s = next(dienstag, accounts = listOf(fehler))
        assertTrue(s.rows.isEmpty()); assertEquals("", s.empty); assertTrue(s.error.contains("Keine Berechtigung"))
    }

    @Test fun nextSizeFromWidgetDimensions() {
        assertEquals(NextSize(NextSize.ALL_ROWS, false), NextSize.of(0, 0))          // unbekannt: groß
        assertEquals(NextSize(NextSize.SMALL_ROWS, true), NextSize.of(146, 146))     // 2 × 2 Zellen
        assertEquals(NextSize(NextSize.SMALL_ROWS, false), NextSize.of(300, 146))    // breit und niedrig
        assertEquals(NextSize(NextSize.ALL_ROWS, false), NextSize.of(300, 260))      // 4 × 3 Zellen
    }

    @Test fun nextWidgetChangesWithTheShownKid() {
        val zwei = AccountView("a1", "eltern", AccountData(listOf(
            ChildData(Child(1, "Max Muster"), lessons = stunden), ChildData(Child(2, "Mia Muster"))), fetchedAt = 1))
        // Max: die nächste Änderung ist das Ende der 2. Stunde; Mia hat keine Stunden: Mitternacht
        assertEquals(LocalDateTime.of(2026, 12, 15, 9, 35), Present.nextChangeOf(listOf(zwei), emptyMap(), WidgetSpec(index = 0), dienstag))
        assertEquals(LocalDateTime.of(2026, 12, 16, 0, 0), Present.nextChangeOf(listOf(zwei), emptyMap(), WidgetSpec(index = 1), dienstag))
        assertEquals(LocalDateTime.of(2026, 12, 16, 0, 0), Present.nextChangeOf(emptyList(), emptyMap(), WidgetSpec(), dienstag))
    }

    @Test fun narrowFormShowsTheFirstNameOfTheKid() {
        val zwei = AccountView("a1", "eltern", AccountData(listOf(
            ChildData(Child(1, "Max Muster"), lessons = stunden), ChildData(Child(2, "Mia Muster"))), fetchedAt = 1))
        assertEquals("Max Muster", next(dienstag, NextSize(), listOf(zwei)).kidName)
        assertEquals("Max", next(dienstag, NextSize.of(146, 146), listOf(zwei)).kidName)
        assertEquals("1/2", next(dienstag, NextSize.of(146, 146), listOf(zwei)).kidPos)
    }
}
