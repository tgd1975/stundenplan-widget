package de.stundenplanwidget.app.core

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import java.time.LocalDateTime

/** Widget-Inhalte: Kinderwahl, Wechsel, Reiter, Fehler, Design – ohne Android. */
class PresentTest {
    private val now = LocalDateTime.of(2026, 11, 30, 7, 0)
    private val max = ChildData(Child(1234, "Max Muster", 71, "8b"), lessons = RulesTest.lessons,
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

    /** Gestaltung: Entfall in cancel, durchgestrichen, nicht ausgegraut; laufende Stunde mit Balken in accent. */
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
        assertFalse(cancelled.faded); assertTrue(cancelled.strike); assertEquals(Accent.RED, cancelled.titleAccent)
        assertEquals(Accent.RED, cancelled.bar); assertEquals("Entfall" to Accent.RED, cancelled.pill to cancelled.pillAccent)
        assertTrue(pastCancelled.faded); assertTrue(pastCancelled.strike); assertEquals(Accent.NONE, pastCancelled.titleAccent)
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

    @Test fun sectionErrorReplacesEmptyText() {
        val s = screen(WidgetKind.HOMEWORK, WidgetSpec("a1:1235"))
        assertTrue(s.rows.isEmpty()); assertTrue(s.emptyIsError)
        assertEquals("⚠ Hausübungen: Keine Berechtigung (von der Schule nicht freigegeben).", s.empty)
        assertEquals("Keine Tests in den nächsten Wochen.", screen(WidgetKind.EXAMS, WidgetSpec("a1:1235")).empty)
    }

    @Test fun combinedTabs() {
        assertEquals("timetable", screen(WidgetKind.COMBINED).section)
        assertEquals(Rules.SECTIONS, screen(WidgetKind.COMBINED).tabs)
        val s = screen(WidgetKind.COMBINED, WidgetSpec(section = "classreg"))
        assertEquals("classreg", s.section); assertEquals("Klassenbucheinträge", s.title)
        assertEquals(listOf("Hausübung vergessen"), s.rows.map { it.title })
        val a = screen(WidgetKind.COMBINED, WidgetSpec(section = "absences"))
        assertEquals("Abwesenheiten", a.title); assertEquals(listOf("Abwesend: Krankheit"), a.rows.map { it.title })
        assertEquals(Accent.RED, a.rows[0].rightAccent); assertEquals("08:00–13:10", a.rows[0].detail)
        assertEquals("timetable", screen(WidgetKind.COMBINED, WidgetSpec(section = "quatsch")).section)
    }

    /** Gewählte Reiter: feste Reihenfolge, aktiver Reiter fällt auf den ersten zurück. */
    @Test fun combinedChosenTabs() {
        val spec = WidgetSpec(section = "timetable", tabs = listOf("messages", "absences", "classreg", "quatsch"))
        val s = screen(WidgetKind.COMBINED, spec)
        assertEquals(listOf("classreg", "absences", "messages"), s.tabs); assertEquals("classreg", s.section)
        val m = screen(WidgetKind.COMBINED, spec.copy(section = "messages"))
        assertEquals("Mitteilungen", m.title); assertEquals(listOf("Elternabend"), m.rows.map { it.title })
        assertEquals(Rules.SECTIONS, WidgetSpec(tabs = listOf("quatsch")).shownTabs)
    }

    @Test fun classregAndAbsencesSeparate() {
        val c = screen(WidgetKind.CLASSREG)
        assertEquals("Klassenbucheinträge", c.title); assertEquals(listOf("Hausübung vergessen"), c.rows.map { it.title })
        assertEquals("Deutsch", c.rows[0].right)
        val a = screen(WidgetKind.ABSENCES)
        assertEquals("Abwesenheiten", a.title); assertEquals(listOf("Abwesend: Krankheit"), a.rows.map { it.title })
        assertEquals("offen", a.rows[0].right); assertEquals(Accent.RED, a.rows[0].bar)
        assertEquals("Keine Abwesenheiten in den letzten 30 Tagen.", screen(WidgetKind.ABSENCES, WidgetSpec("a1:1235")).empty)
        // Fehler nur im betroffenen Bereich
        val noAbs = AccountView("a3", "max", AccountData(listOf(max.copy(errors = mapOf("absences" to "Keine Berechtigung."))), fetchedAt = 1))
        assertEquals("⚠ Abwesenheiten: Keine Berechtigung.", screen(WidgetKind.ABSENCES, accounts = listOf(noAbs)).error)
        assertEquals("", screen(WidgetKind.CLASSREG, accounts = listOf(noAbs)).error)
    }

    @Test fun classregNotOfferedIsNoError() {
        val off = AccountView("a3", "max", AccountData(listOf(max.copy(classreg = emptyList(),
            errors = mapOf("classreg" to Rules.CLASSREG_NOT_OFFERED))), fetchedAt = 1))
        val s = screen(WidgetKind.CLASSREG, accounts = listOf(off))
        assertEquals(Rules.CLASSREG_NOT_OFFERED, s.empty); assertFalse(s.emptyIsError); assertEquals("", s.error)
        val c = screen(WidgetKind.COMBINED, WidgetSpec(section = "classreg"), accounts = listOf(off))
        assertEquals(Rules.CLASSREG_NOT_OFFERED, c.empty); assertFalse(c.emptyIsError)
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
        assertTrue(e.emptyIsError); assertEquals("⚠ Mitteilungen: Keine Berechtigung.", e.empty)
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

    @Test fun themeFollowsDisplayedChild() {
        val look = Look(ThemeSettings("saisonal", ""), mapOf("a1:1235" to "30.11."))   // nur Tag und Monat
        assertEquals("herbst", screen(WidgetKind.TIMETABLE, look = look).theme.key)                 // Max wird gezeigt
        val mias = screen(WidgetKind.TIMETABLE, WidgetSpec(index = 1), look = look).theme
        assertEquals("geburtstag" to "geburtstag", mias.key to mias.ornament)
        assertEquals("geburtstag", screen(WidgetKind.OVERVIEW, look = look).theme.key)               // alle Kinder
        assertEquals("herbst", screen(WidgetKind.OVERVIEW, WidgetSpec("a1:1234"), look = look).theme.key)
        assertEquals("standard", screen(WidgetKind.OVERVIEW).theme.key)
    }
}
