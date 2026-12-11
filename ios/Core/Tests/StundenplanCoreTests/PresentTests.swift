import XCTest
@testable import StundenplanCore

/** Widget-Inhalte: Kinderwahl, Wechsel, Fehler, Design – entspricht PresentTest.kt. */
final class PresentTests: XCTestCase {
    private let now = DateTime(2026, 11, 30, 7, 0)
    private let max = ChildData(child: Child(id: 1234, name: "Max Muster", classId: 71, className: "8b"), lessons: fixtureLessons,
        homework: [Homework(id: 1, subject: "Englisch", dueDate: 20261201, text: "Vokabeln"),
                   Homework(id: 2, subject: "Deutsch", dueDate: 20261203, completed: true)],
        exams: [Exam(id: 1, date: 20261202, start: 800, end: 930, subject: "Mathematik", kind: "Schularbeit", text: "Brüche", rooms: "101")],
        classreg: [ClassregItem(kind: "absence", date: 20261125, start: 800, end: 1310, title: "Krankheit", status: "offen", excused: false),
                   ClassregItem(kind: "entry", date: 20261127, title: "Hausübung vergessen", subject: "Deutsch")])
    private let mia = ChildData(child: Child(id: 1235, name: "Mia Muster", classId: 52, className: "5a"),
                                errors: ["homework": "Keine Berechtigung (von der Schule nicht freigegeben)."])
    private var eltern: AccountView {
        AccountView(id: "a1", user: "eltern", data: AccountData(children: [max, mia],
            messages: [Message(id: 31, kind: "message", date: 20261129, subject: "Elternabend", unread: true)], fetchedAt: 1))
    }

    private func screen(_ kind: WidgetKind, _ spec: WidgetSpec = WidgetSpec(), accounts: [AccountView]? = nil,
                        aliases: [String: String] = [:], look: Look = Look(), loading: Bool = false) -> Screen {
        Present.screen(kind, accounts ?? [eltern], aliases, Display(), spec, now, loading: loading, look: look)
    }

    func testSwitchingBetweenChildren() {
        let a = screen(.timetable)
        XCTAssertEqual(a.title, "Heute"); XCTAssertEqual(a.kidName, "Max Muster"); XCTAssertEqual(a.kidPos, "1/2")
        XCTAssertTrue(a.canSwitch); XCTAssertEqual(a.rows.count, 5); XCTAssertEqual(a.rows[0].type, .lesson)
        let b = screen(.timetable, WidgetSpec(index: 1))
        XCTAssertEqual(b.kidName, "Mia Muster"); XCTAssertEqual(b.kidPos, "2/2"); XCTAssertTrue(b.rows.isEmpty)
        XCTAssertEqual(screen(.timetable, WidgetSpec(index: 2)).kidName, "Max Muster")    // ringsum
        XCTAssertEqual(screen(.timetable, WidgetSpec(index: -1)).kidName, "Mia Muster")
    }

    /**
     * Entfall (RFE-3, wie unter Linux): Fach durchgestrichen und rot, Balken und Pill rot, der Rest der Zeile in faded –
     * auch wenn die Stunde schon vorbei ist, das Rot bleibt. Laufende Stunde mit Balken in accent (wie PresentTest.kt).
     */
    func testCancelledAndCurrentLessons() {
        let day = DayView(date: Day(2026, 12, 7), isToday: true, title: "Heute", dateText: "", lessons: [
            Lesson(date: 20261207, start: 800, end: 845, subject: "D", subjectLong: "Deutsch", periodFrom: "1"),
            Lesson(date: 20261207, start: 850, end: 935, subject: "M", subjectLong: "Mathematik", periodFrom: "2"),
            Lesson(date: 20261207, start: 950, end: 1035, subject: "E", subjectLong: "Englisch", code: "cancelled", periodFrom: "3"),
            Lesson(date: 20261207, start: 750, end: 840, subject: "B", subjectLong: "Biologie", code: "cancelled", periodFrom: "0")])
        let rows = Present.timetableRows(day, Display(), DateTime(2026, 12, 7, 9, 0))
        XCTAssertEqual(rows.count, 4)
        let (past, current, cancelled, pastCancelled) = (rows[0], rows[1], rows[2], rows[3])
        XCTAssertTrue(past.faded); XCTAssertEqual(past.bar, .none)
        XCTAssertTrue(current.current); XCTAssertFalse(current.faded); XCTAssertEqual(current.bar, .blue)
        for r in [cancelled, pastCancelled] {
            XCTAssertTrue(r.faded); XCTAssertTrue(r.strike); XCTAssertEqual(r.titleAccent, .red)
            XCTAssertEqual(r.bar, .red); XCTAssertEqual(r.pill, Texte.tagEntfall); XCTAssertEqual(r.pillAccent, .red)
            XCTAssertEqual(r.detailAccent, .none); XCTAssertEqual(r.rightAccent, .none)
        }
    }

    /** Leere Anzeige: Hauptsatz und Bedienhinweis wie Android (leer_… + hinweis_…), kein eigener Ersatzsatz. */
    func testEmptyTextsAreMainSentenceAndHint() {
        XCTAssertEqual(screen(.timetable, accounts: []).empty, Texte.leerNichtEingerichtet + " " + Texte.hinweisNichtEingerichtet)
        XCTAssertEqual(screen(.timetable, WidgetSpec(kid: "a1:9999")).empty, Texte.leerKeinKind + " " + Texte.hinweisKind)
        XCTAssertEqual(Present.mitHinweis("A", ""), "A")
    }

    private let tag7 = DateTime(2026, 12, 7, 10, 20)
    private var plan: DayView {
        DayView(date: Day(2026, 12, 7), isToday: true, title: "Heute", dateText: "", lessons: [
            Lesson(date: 20261207, start: 745, end: 830, subject: "D", subjectLong: "Deutsch", teacher: "BER", teacherLong: "Berger", room: "201", periodFrom: "1", periodTo: "1"),
            Lesson(date: 20261207, start: 830, end: 915, subject: "M", subjectLong: "Mathematik", room: "201", code: "cancelled", periodFrom: "2", periodTo: "2"),
            Lesson(date: 20261207, start: 915, end: 1000, subject: "E", subjectLong: "Englisch", teacher: "BER", teacherLong: "Berger", teacherOrg: "KRA", teacherChanged: true, room: "201", code: "irregular", periodFrom: "3", periodTo: "3"),
            Lesson(date: 20261207, start: 1000, end: 1045, subject: "GWK", subjectLong: "GWK", room: "203", roomOrg: "302", roomChanged: true, code: "irregular", periodFrom: "4", periodTo: "5"),
            Lesson(date: 20261207, start: 1045, end: 1130, subject: "Ph", subjectLong: "Physik", room: "PH2", lsType: "ex", periodFrom: "6", periodTo: "6")])
    }

    /** Kompakte Sicht: eine Zeile je Stunde (Nummer, „von–bis“, Fach, Raum, Pill), die zweite Zeile fällt weg. */
    func testCompactTimetableRows() {
        let rows = Present.timetableRows(plan, Display(), tag7, "a1", compact: true)
        XCTAssertTrue(rows.allSatisfy { $0.compact && $0.end.isEmpty && $0.detail.isEmpty && $0.accountId == "a1" })
        XCTAssertEqual(rows.map { $0.start }, ["07:45–08:30", "08:30–09:15", "09:15–10:00", "10:00–10:45", "10:45–11:30"])
        XCTAssertEqual(rows.map { $0.period }, ["1", "2", "3", "4–5", "6"])
        XCTAssertEqual(rows.map { $0.pill }, ["", "Entfall", "Vertretung", "Raum", "Prüfung"])
        XCTAssertEqual(rows.map { $0.pillAccent }, [.none, .red, .orange, .orange, .purple])
        XCTAssertEqual(rows.map { $0.bar }, [.none, .red, .orange, .orange, .purple])
        XCTAssertTrue(rows[3].current); XCTAssertFalse(rows[2].current)
        XCTAssertTrue(rows[0].faded); XCTAssertTrue(rows[1].faded); XCTAssertTrue(rows[1].strike)
        XCTAssertEqual(rows[3].rightAccent, .orange); XCTAssertEqual(rows[3].right, "203"); XCTAssertEqual(rows[1].titleAccent, .red)
        let full = Present.timetableRows(plan, Display(), tag7)    // ausführlich bleibt der Standard
        XCTAssertFalse(full[0].compact); XCTAssertEqual(full[0].start, "07:45"); XCTAssertEqual(full[0].end, "08:30")
        XCTAssertEqual(full[0].detail, "Berger")
    }

    func testCompactWithoutGridHidesPeriod() {
        var ohne = plan
        ohne = DayView(date: ohne.date, isToday: true, title: "Heute", dateText: "", lessons: ohne.lessons.map { var l = $0; l.periodFrom = ""; l.periodTo = ""; return l })
        XCTAssertTrue(Present.timetableRows(ohne, Display(), tag7, compact: true).allSatisfy { $0.period == nil })
    }

    func testCompactSettingInScreens() {
        let tag = DateTime(2026, 11, 30, 10, 20)
        let s = Present.screen(.timetable, [eltern], [:], Display(), WidgetSpec(compact: true), tag)
        XCTAssertTrue(s.rows.allSatisfy { $0.compact }); XCTAssertFalse(s.rows.isEmpty)
        XCTAssertFalse(Present.screen(.timetable, [eltern], [:], Display(), WidgetSpec(), tag).rows.contains { $0.compact })
        let sammel = Present.screen(.combined, [eltern], [:], Display(), WidgetSpec(sections: ["timetable"], compact: true), tag)
        XCTAssertTrue(sammel.rows.filter { $0.type == .lesson }.allSatisfy { $0.compact })
    }

    /** Laufende Stunde bei knappem Platz oben: `Screen.focus`, und `fit` lässt frühere Stunden oben weg (ohne Hinweis). */
    func testFocusAndFitDropEarlierLessons() {
        let tag = DateTime(2026, 11, 30, 10, 20)
        let s = Present.screen(.timetable, [eltern], [:], Display(), WidgetSpec(), tag)
        XCTAssertGreaterThanOrEqual(s.focus, 1)
        XCTAssertTrue(s.rows[s.focus].current)
        let alle = Present.fit(s.rows, 100, focus: s.focus)                      // passt alles: nichts fällt weg
        XCTAssertEqual(alle.shown, s.rows); XCTAssertEqual(alle.hidden, 0)
        let knapp = Present.fit(s.rows, s.rows.count - 1, focus: s.focus)       // eine zu viel: die erste Stunde fällt oben weg
        XCTAssertEqual(knapp.shown, Array(s.rows.dropFirst())); XCTAssertEqual(knapp.hidden, 0)
        let zwei = Present.fit(s.rows, 2, focus: s.focus)                        // die laufende steht oben, der Rest unten gekürzt
        XCTAssertTrue(zwei.shown[0].current)
        XCTAssertEqual(zwei.shown.count, 2); XCTAssertEqual(zwei.hidden, s.rows.count - s.focus - 2)
        let ohne = Present.fit(s.rows, 2)                                        // ohne focus wie bisher
        XCTAssertEqual(ohne.shown, Array(s.rows.prefix(2)))
        let sammel = Present.screen(.combined, [eltern], [:], Display(), WidgetSpec(sections: ["timetable", "homework"]), tag)
        XCTAssertEqual(sammel.rows[sammel.focus].type, .lesson); XCTAssertTrue(sammel.rows[sammel.focus].current)
        let sf = Present.fit(sammel.rows, sammel.rows.count - 1, focus: sammel.focus)
        XCTAssertEqual(sf.shown.first?.type, .section)                           // die Überschrift bleibt
        XCTAssertEqual(sf.shown.count, sammel.rows.count - 1)
        XCTAssertEqual(Present.screen(.homework, [eltern], [:], Display(), WidgetSpec(), tag).focus, -1)
        XCTAssertEqual(Present.screen(.timetable, [eltern], [:], Display(), WidgetSpec(), DateTime(2026, 11, 30, 20, 0)).focus, -1)
    }

    /** Überfällige Hausübungen: Einstellung je Widget; zuerst, rot; Standard wie bisher. */
    func testOverdueHomework() {
        let kind = ChildData(child: Child(id: 1234, name: "Max Muster", classId: 71, className: "8b"), homework: [
            Homework(id: 1, subject: "M", dueDate: 20261204, text: "alt"), Homework(id: 2, subject: "D", dueDate: 20261208, text: "morgen"),
            Homework(id: 3, subject: "E", dueDate: 20261129, text: "zu alt"), Homework(id: 4, subject: "B", dueDate: 20261205, completed: true)])
        let acc = [AccountView(id: "a1", user: "eltern", data: AccountData(children: [kind], fetchedAt: 1))]
        let heute = DateTime(2026, 12, 7, 9, 0)
        XCTAssertEqual(Present.screen(.homework, acc, [:], Display(), WidgetSpec(), heute).rows.map { $0.title }, ["D"])
        let an = Present.screen(.homework, acc, [:], Display(), WidgetSpec(overdue: true), heute)
        XCTAssertEqual(an.rows.map { $0.title }, ["M", "D"])
        XCTAssertEqual(an.rows[0].bar, .red); XCTAssertEqual(an.rows[0].leftAccent, .red); XCTAssertEqual(an.rows[0].left, "Fr 04.12.")
        XCTAssertEqual(an.rows[1].bar, .orange)
        let sammel = Present.screen(.combined, acc, [:], Display(), WidgetSpec(sections: ["homework"], overdue: true), heute)
        XCTAssertEqual(sammel.rows.filter { $0.type == .item }.map { $0.title }, ["M", "D"])
    }

    /** „Entschuldigte ausblenden“ (Vorgabe 7 Tage) und „Gelesene ausblenden“ (Vorgabe 14), je Widget; 0 = nie. */
    func testHideExcusedAndRead() {
        let kind = ChildData(child: Child(id: 1234, name: "Max Muster", classId: 71, className: "8b"), classreg: [
            ClassregItem(kind: "absence", date: 20261201, title: "Zahnarzt", excused: true),      // 6 Tage her
            ClassregItem(kind: "absence", date: 20261129, title: "Feier", excused: true),         // 8 Tage
            ClassregItem(kind: "absence", date: 20261117, title: "Krankheit", excused: false),
            ClassregItem(kind: "late", date: 20261116, title: "Bus")])
        let msgs = [Message(id: 1, kind: "message", date: 20261124, time: 800, subject: "Wandertag"),      // 13 Tage her
                    Message(id: 2, kind: "message", date: 20261122, time: 800, subject: "Schulfest"),      // 15 Tage
                    Message(id: 3, kind: "message", date: 20261001, time: 800, subject: "Alt, ungelesen", unread: true)]
        let acc = [AccountView(id: "a1", user: "eltern", data: AccountData(children: [kind], messages: msgs, fetchedAt: 1))]
        let heute = DateTime(2026, 12, 7, 9, 0)
        func titles(_ k: WidgetKind, _ spec: WidgetSpec) -> String {
            Present.screen(k, acc, [:], Display(), spec, heute).rows.filter { $0.type == .item }.map { $0.title }.joined(separator: " | ")
        }
        XCTAssertEqual(titles(.absences, WidgetSpec()), "Abwesend: Zahnarzt | Abwesend: Krankheit | Verspätung: Bus")
        for n in [14, 0] {
            XCTAssertEqual(titles(.absences, WidgetSpec(hideExcused: n)),
                           "Abwesend: Zahnarzt | Abwesend: Feier | Abwesend: Krankheit | Verspätung: Bus")
        }
        XCTAssertEqual(titles(.absences, WidgetSpec(hideExcused: 3)), "Abwesend: Krankheit | Verspätung: Bus")
        XCTAssertEqual(titles(.messages, WidgetSpec()), "Wandertag | Alt, ungelesen")
        XCTAssertEqual(titles(.messages, WidgetSpec(hideRead: 7)), "Alt, ungelesen")
        XCTAssertEqual(titles(.messages, WidgetSpec(hideRead: 0)), "Wandertag | Schulfest | Alt, ungelesen")
        // Sammelwidget: beide Einstellungen wirken in ihrem Abschnitt (gekürzte Zeilen zählen bei „+ N weitere“ mit)
        func eintraege(_ spec: WidgetSpec) -> Int {
            Present.screen(.combined, acc, [:], Display(), spec, heute).rows
                .reduce(0) { $0 + ($1.type == .item ? 1 : $1.type == .more ? $1.count : 0) }
        }
        XCTAssertEqual(eintraege(WidgetSpec(sections: ["absences", "messages"])), 5)
        XCTAssertEqual(eintraege(WidgetSpec(sections: ["absences", "messages"], hideExcused: 0, hideRead: 0)), 7)
        XCTAssertEqual(Rules.hideDays(nil, 7), 7); XCTAssertEqual(Rules.hideDays(5, 14), 14); XCTAssertEqual(Rules.hideDays(0, 14), 0)
    }

    func testFixedChildHasNoArrows() {
        let s = screen(.homework, WidgetSpec(kid: "a1:1234"))
        XCTAssertEqual(s.kidName, "Max Muster"); XCTAssertEqual(s.kidPos, ""); XCTAssertFalse(s.canSwitch)
        XCTAssertEqual(s.rows.map { $0.title }, ["Englisch", "✓ Deutsch"])
        XCTAssertEqual(s.rows[0].bar, .orange); XCTAssertEqual(s.rows[0].left, "morgen"); XCTAssertTrue(s.rows[1].faded)
        XCTAssertEqual(screen(.homework, WidgetSpec(kid: "mia")).kidName, "Mia Muster")   // Namensanfang wie in Python
    }

    func testSingleChildHidesKidRow() {
        let one = AccountView(id: "a2", user: "max", data: AccountData(children: [max], fetchedAt: 1))
        let s = screen(.exams, accounts: [one])
        XCTAssertEqual(s.kidName, ""); XCTAssertEqual(s.title, "Tests")
        XCTAssertEqual(s.rows, [Row(type: .item, title: "Mathematik", bar: .purple, left: "Mi 02.12.", leftAccent: .purple,
                                    detail: "Schularbeit · Brüche · 101", right: "08:00", accountId: "a2")])
    }

    /** TD-54: Bereich mit Fehler – der Hinweis bleibt, die rote Zeile steht darunter (wie Linux und Windows). */
    func testSectionErrorStandsBelowEmptyText() {
        let s = screen(.homework, WidgetSpec(kid: "a1:1235"))
        XCTAssertTrue(s.rows.isEmpty)
        XCTAssertEqual(s.empty, "Keine offenen Hausübungen.")
        XCTAssertEqual(s.error, "⚠ Hausübungen: Keine Berechtigung (von der Schule nicht freigegeben).")
        XCTAssertEqual(screen(.exams, WidgetSpec(kid: "a1:1235")).empty, "Keine Tests in den nächsten Wochen.")
        XCTAssertEqual(screen(.exams, WidgetSpec(kid: "a1:1235")).error, "")
    }

    /** Stundenplan ohne Stunden und mit Fehler: nur die rote Zeile, „keine Stunden“ wüssten wir nicht (wie Linux und Windows). */
    func testTimetableErrorWithoutLessonsHasNoEmptyText() {
        let child = Child(id: 1, name: "Max Muster", classId: 1, className: "1a")
        let broken = AccountView(id: "a1", user: "eltern", data: AccountData(
            children: [ChildData(child: child, errors: ["timetable": "Keine Verbindung"])], fetchedAt: 1))
        let s = screen(.timetable, accounts: [broken])
        XCTAssertEqual(s.empty, ""); XCTAssertEqual(s.error, "⚠ Stundenplan: Keine Verbindung")
        let ok = AccountView(id: "a1", user: "eltern", data: AccountData(children: [ChildData(child: child)], fetchedAt: 1))
        XCTAssertEqual(screen(.timetable, accounts: [ok]).empty, "Keine Stunden in den nächsten zwei Wochen.")
    }

    /** TD-54: Zugangsfehler im Fuß für alle Zugänge, auch bei einem fest gewählten Kind eines anderen Zugangs. */
    func testAccountErrorsOfAllAccountsInEveryWidget() {
        let broken = AccountView(id: "b", user: "mutter", data: AccountData(error: "Benutzername oder Passwort falsch.", errorCode: -8504))
        let s = screen(.homework, WidgetSpec(kid: "a1:1234"), accounts: [eltern, broken])
        XCTAssertEqual(s.error, "⚠ mutter: Benutzername oder Passwort falsch.")
        XCTAssertEqual(s.rows.map { $0.title }, ["Englisch", "✓ Deutsch"])
    }

    private func rowsOf(_ s: Screen, _ heading: String) -> [String] {
        guard let i = s.rows.firstIndex(where: { $0.type == .section && $0.title == heading }) else { return [] }
        return s.rows[(i + 1)...].prefix { $0.type != .section }.map { $0.title }
    }

    /** Liste: Überschrift je Bereich, Stundenplan ganz, sonst höchstens drei und „+ N weitere“; Kopf mit Vorname und Datum. */
    func testCombinedList() {
        let s = screen(.combined)
        XCTAssertEqual(s.title, "Heute"); XCTAssertEqual(s.date, "Mo, 30.11."); XCTAssertEqual(s.kidName, "Max Muster")
        XCTAssertEqual(s.kidPos, "1/2"); XCTAssertTrue(s.canSwitch)
        let heads = s.rows.filter { $0.type == .section }
        XCTAssertEqual(heads.map { $0.title }, ["Stundenplan – Heute (Mo, 30.11.)", "Hausübungen", "Tests", "Klassenbucheinträge",
                                                "Abwesenheiten", "Mitteilungen"])
        XCTAssertTrue(heads.allSatisfy { $0.titleAccent == .blue })
        XCTAssertEqual(s.rows.filter { $0.type == .lesson }.count, 5)       // Stundenplan vollständig
        XCTAssertEqual(s.rows.filter { $0.type == .more }.count, 0)
        XCTAssertEqual(rowsOf(s, "Hausübungen"), ["Englisch", "✓ Deutsch"])
        XCTAssertEqual(rowsOf(s, "Klassenbucheinträge"), ["Hausübung vergessen"])
        XCTAssertEqual(rowsOf(s, "Mitteilungen"), ["Elternabend"])
        // Mia: nichts in den Bereichen – Hinweis, darunter die Fehlerzeile des Bereichs in Rot (TD-54)
        let mia = screen(.combined, WidgetSpec(index: 1))
        XCTAssertEqual(mia.title, "Heute"); XCTAssertEqual(mia.kidName, "Mia Muster")
        // ohne Kinderzeile (ein Kind): Vorname und das Datum von heute
        let oneAcc = AccountView(id: "a2", user: "max", data: AccountData(children: [max], fetchedAt: 1))
        let one = screen(.combined, accounts: [oneAcc])
        XCTAssertEqual(one.title, "Max"); XCTAssertEqual(one.date, "Mo, 30.11."); XCTAssertEqual(one.kidName, "")
        let headAt = mia.rows.firstIndex(where: { $0.title == "Hausübungen" })!
        let hint = mia.rows[headAt + 1]
        XCTAssertEqual(hint.type, .note); XCTAssertEqual(hint.titleAccent, .gray)
        XCTAssertEqual(hint.title, "Keine offenen Hausübungen.")
        let note = mia.rows[headAt + 2]
        XCTAssertEqual(note.type, .note); XCTAssertEqual(note.titleAccent, .red)
        XCTAssertEqual(note.title, "⚠ Hausübungen: Keine Berechtigung (von der Schule nicht freigegeben).")
        XCTAssertEqual(mia.rows[headAt + 3].title, "Tests")   // gleich danach der nächste Abschnitt
        XCTAssertEqual(mia.error, "")                          // nichts mehr gesammelt am Ende
        let tests = mia.rows[mia.rows.firstIndex(where: { $0.title == "Tests" })! + 1]
        XCTAssertEqual(tests.title, "Keine Tests in den nächsten Wochen."); XCTAssertEqual(tests.titleAccent, .gray)
    }

    func testCombinedListCutsWithMore() {
        var many = max
        many.homework = (1...5).map { Homework(id: Int64($0), subject: "Fach\($0)", dueDate: 20261201 + $0, text: "T\($0)") }
        many.classreg = []
        let acc = AccountView(id: "a1", user: "eltern", data: AccountData(children: [many], fetchedAt: 1))
        let s = screen(.combined, WidgetSpec(sections: ["homework", "classreg"]), accounts: [acc])
        XCTAssertEqual(s.rows.filter { $0.type == .item }.count, 3)
        let more = s.rows.first { $0.type == .more }!
        XCTAssertEqual(more.title, "+ 2 weitere"); XCTAssertEqual(more.count, 2)
        XCTAssertEqual(s.rows[s.rows.firstIndex(of: more)! - 1].type, .item)
        XCTAssertEqual(s.rows.filter { $0.type == .section }.map { $0.title }, ["Hausübungen", "Klassenbucheinträge"])
    }

    /** Widget ohne Scrollen: nach `limit` Zeilen Schluss, keine Überschrift allein am Ende, weggelassene Einträge gezählt. */
    func testFitForNonScrollingWidgets() {
        let s = screen(.combined, WidgetSpec(sections: ["timetable", "homework", "classreg"]))
        // Stundenplan: Überschrift + 5 Stunden, dann Überschrift „Hausübungen“ an Stelle 7 (Index 6)
        let cutAtHeading = Present.fit(s.rows, 7)
        XCTAssertEqual(cutAtHeading.shown.count, 6)                       // die einzelne Überschrift fällt weg
        XCTAssertEqual(cutAtHeading.shown.last?.type, .lesson)
        XCTAssertEqual(cutAtHeading.hidden, 3)                            // 2 Hausübungen und 1 Klassenbucheintrag
        let all = Present.fit(s.rows, 100)
        XCTAssertEqual(all.shown, s.rows); XCTAssertEqual(all.hidden, 0)
        // „+ N weitere“ zählt mit, wenn es nicht mehr zu sehen ist
        var many = max
        many.homework = (1...5).map { Homework(id: Int64($0), subject: "Fach\($0)", dueDate: 20261201 + $0, text: "T\($0)") }
        let acc = AccountView(id: "a1", user: "eltern", data: AccountData(children: [many], fetchedAt: 1))
        let h = screen(.combined, WidgetSpec(sections: ["homework"]), accounts: [acc])
        XCTAssertEqual(Present.fit(h.rows, 2).hidden, 4)                  // Überschrift + 1 Eintrag gezeigt; 2 Einträge und „+ 2 weitere“ fehlen
        XCTAssertEqual(Present.fit(h.rows, 4).hidden, 2)
    }

    /** Eine Fehlerzeile verschwindet nie: fällt ihr Abschnitt weg, kommt sie als Fehler am Fuß zurück (A5). */
    func testFitKeepsErrorLinesOfCutSections() {
        let err = "⚠ Abwesenheiten: Keine Berechtigung (von der Schule nicht freigegeben)."
        let rows = [
            Row(type: .section, title: "Hausübungen", titleAccent: .blue),
            Row(type: .item, title: "Mathe"),
            Row(type: .section, title: "Abwesenheiten", titleAccent: .blue),
            Row(type: .note, title: "Keine Abwesenheiten.", titleAccent: .gray),
            Row(type: .note, title: err, titleAccent: .red),
        ]
        let cut = Present.fit(rows, 2)
        XCTAssertEqual(cut.shown.map { $0.title }, ["Hausübungen", "Mathe"])
        XCTAssertEqual(cut.errors, [err])                                 // der graue Hinweis geht, die rote Zeile nicht
        XCTAssertEqual(Present.fit(rows, 3).errors, [err])                // Überschrift allein am Ende fällt weg
        XCTAssertEqual(Present.fit(rows, 100).errors, [])                 // nichts weggefallen: sie steht an ihrem Abschnitt
        // am Fuß erst die der Abschnitte, dann die der Zugänge – jede für sich
        XCTAssertEqual(Present.footerErrors(cut.errors, "⚠ Konto a: Anmeldung abgelehnt\n⚠ Konto b: Netzfehler"),
                       [err, "⚠ Konto a: Anmeldung abgelehnt", "⚠ Konto b: Netzfehler"])
        XCTAssertEqual(Present.footerErrors([], ""), [])
    }

    /** Fehler der Zugänge nehmen Platz weg, statt abgeschnitten zu werden (A2): lieber ein Eintrag weniger. */
    func testRowLimitLeavesRoomForEveryErrorLine() {
        XCTAssertEqual(Present.rowLimit(compact: true, kidRow: false, errorLines: 0), 4)
        XCTAssertEqual(Present.rowLimit(compact: true, kidRow: false, errorLines: 1), 3)
        XCTAssertEqual(Present.rowLimit(compact: true, kidRow: false, errorLines: 2), 2)
        XCTAssertEqual(Present.rowLimit(compact: true, kidRow: false, errorLines: 9), 1)    // nie unter eine Zeile
        XCTAssertEqual(Present.rowLimit(compact: false, kidRow: true, errorLines: 0), 8)
        XCTAssertEqual(Present.rowLimit(compact: false, kidRow: true, errorLines: 2), 6)
        XCTAssertEqual(Present.rowLimit(compact: false, kidRow: true, errorLines: 9), 3)
    }

    /** Kompakte Stundenzeilen (eine Zeile je Stunde): die Obergrenze ist höher, mehr Stunden passen ins Widget. */
    func testRowLimitIsHigherForOneLineLessons() {
        XCTAssertEqual(Present.rowLimit(compact: true, kidRow: false, errorLines: 0, oneLineLessons: true), 6)
        XCTAssertEqual(Present.rowLimit(compact: true, kidRow: false, errorLines: 1, oneLineLessons: true), 5)
        XCTAssertEqual(Present.rowLimit(compact: false, kidRow: true, errorLines: 0, oneLineLessons: true), 13)
        XCTAssertEqual(Present.rowLimit(compact: false, kidRow: false, errorLines: 0, oneLineLessons: true), 14)
        XCTAssertEqual(Present.rowLimit(compact: false, kidRow: true, errorLines: 9, oneLineLessons: true), 4)
        XCTAssertGreaterThan(Present.rowLimit(compact: false, kidRow: true, errorLines: 0, oneLineLessons: true),
                             Present.rowLimit(compact: false, kidRow: true, errorLines: 0))
        XCTAssertFalse(Present.hasOneLineLessons(Present.timetableRows(plan, Display(), tag7, "a1")))
        XCTAssertTrue(Present.hasOneLineLessons(Present.timetableRows(plan, Display(), tag7, "a1", compact: true)))
        XCTAssertFalse(Present.hasOneLineLessons([]))
    }

    /** Gewählte Bereiche: feste Reihenfolge, Unbekanntes fällt weg, keiner (oder nur Unbekanntes) = alle. */
    func testCombinedChosenSections() {
        let spec = WidgetSpec(sections: ["messages", "absences", "classreg", "quatsch"])
        XCTAssertEqual(spec.shownSections, ["classreg", "absences", "messages"])
        let s = screen(.combined, spec)
        XCTAssertEqual(s.rows.filter { $0.type == .section }.map { $0.title }, ["Klassenbucheinträge", "Abwesenheiten", "Mitteilungen"])
        XCTAssertEqual(WidgetSpec(sections: ["quatsch"]).shownSections, Rules.sections)
        XCTAssertEqual(WidgetSpec().shownSections, Rules.sections)
    }

    func testClassregAndAbsencesSeparate() {
        let c = screen(.classreg)
        XCTAssertEqual(c.title, "Klassenbucheinträge"); XCTAssertEqual(c.rows.map { $0.title }, ["Hausübung vergessen"])
        XCTAssertEqual(c.rows[0].right, "Deutsch")
        let a = screen(.absences)
        XCTAssertEqual(a.title, "Abwesenheiten"); XCTAssertEqual(a.rows.map { $0.title }, ["Abwesend: Krankheit"])
        XCTAssertEqual(a.rows[0].right, "offen"); XCTAssertEqual(a.rows[0].bar, .red)
        XCTAssertEqual(screen(.absences, WidgetSpec(kid: "a1:1235")).empty, "Keine aktuellen Abwesenheiten.")
        XCTAssertEqual(screen(.absences, WidgetSpec(kid: "a1:1235", hideExcused: 0)).empty, "Keine Abwesenheiten in den letzten 30 Tagen.")
        // Fehler nur im betroffenen Bereich
        var maxNoAbs = max
        maxNoAbs.errors = ["absences": "Keine Berechtigung."]
        let noAbs = AccountView(id: "a3", user: "max", data: AccountData(children: [maxNoAbs], fetchedAt: 1))
        XCTAssertEqual(screen(.absences, accounts: [noAbs]).error, "⚠ Abwesenheiten: Keine Berechtigung.")
        XCTAssertEqual(screen(.absences, accounts: [noAbs]).empty, "Keine aktuellen Abwesenheiten.")
        XCTAssertEqual(screen(.classreg, accounts: [noAbs]).error, "")
    }

    func testClassregNotOfferedIsNoError() {
        var off = max
        off.classreg = []
        off.errors = ["classreg": Rules.classregNotOffered]
        let acc = AccountView(id: "a3", user: "max", data: AccountData(children: [off], fetchedAt: 1))
        let s = screen(.classreg, accounts: [acc])
        XCTAssertEqual(s.empty, Rules.classregNotOffered); XCTAssertEqual(s.error, "")
        let c = screen(.combined, WidgetSpec(sections: ["classreg"]), accounts: [acc])
        XCTAssertEqual(c.rows.first { $0.type == .note }?.title, Rules.classregNotOffered); XCTAssertEqual(c.error, "")
    }

    func testMessagesWidget() {
        let msgs = [Message(id: 1, kind: "news", date: 20261130, subject: "Schulfrei", preview: "Lehrerkonferenz"),
                    Message(id: 31, kind: "message", date: 20261129, time: 1015, subject: "Elternabend", sender: "Schmidt",
                            preview: "Liebe Eltern", unread: true),
                    Message(id: 30, kind: "message", date: 20261121, time: 800, subject: "Wandertag", sender: "Direktion", preview: "Schuhe"),
                    Message(id: 20, kind: "message", date: 20261001, time: 800, subject: "Alt und gelesen", sender: "Direktion"),
                    Message(id: 19, kind: "message", date: 20260901, time: 800, subject: "Alt, ungelesen", sender: "Direktion", unread: true)]
        let acc = AccountView(id: "a1", user: "eltern", data: AccountData(children: [max, mia], messages: msgs, fetchedAt: 1))
        let s = screen(.messages, accounts: [acc])
        XCTAssertEqual(s.title, "Mitteilungen"); XCTAssertFalse(s.canSwitch); XCTAssertEqual(s.kidName, "")
        XCTAssertEqual(s.rows.map { $0.title }, ["Schulfrei", "Elternabend", "Wandertag", "Alt, ungelesen"])
        XCTAssertEqual(s.rows.map { $0.icon }, ["★", "✉", "✉", "✉"])
        XCTAssertEqual(s.rows.map { $0.bar }, [.blue, .blue, .none, .blue])
        XCTAssertEqual(s.rows[2].iconAccent, .gray)
        XCTAssertEqual(s.rows[1].right, "Schmidt"); XCTAssertEqual(s.rows[1].left, "gestern")
        XCTAssertEqual(screen(.messages, WidgetSpec(kid: "a1:1234"), accounts: [acc]).kidName, "Max")
        let broken = AccountView(id: "a1", user: "eltern", data: AccountData(children: [max], messagesError: "Keine Berechtigung.", fetchedAt: 1))
        let e = screen(.messages, accounts: [broken])
        XCTAssertEqual(e.empty, "Keine neuen Mitteilungen.")   // Hinweis, darunter die rote Zeile (TD-54)
        XCTAssertEqual(e.error, "⚠ Mitteilungen: Keine Berechtigung.")
        let withRows = AccountView(id: "a1", user: "eltern", data: AccountData(children: [max], messages: [Message(id: 1, kind: "news", date: 20261130, subject: "Schulfrei")],
                                                                              messagesError: "Keine Berechtigung.", fetchedAt: 1))
        XCTAssertEqual(screen(.messages, accounts: [withRows]).error, "⚠ Mitteilungen: Keine Berechtigung.")
    }

    func testOverviewAllTogether() {
        let s = screen(.overview)
        XCTAssertEqual(s.title, "Übersicht"); XCTAssertEqual(s.kidName, "Max, Mia"); XCTAssertFalse(s.canSwitch)
        XCTAssertEqual(s.rows[0].title, "Elternabend"); XCTAssertEqual(s.rows[0].icon, Texte.symbolMitteilung)
        XCTAssertTrue(s.rows.contains { $0.left == "Max" && $0.icon == Texte.symbolEntfall && $0.iconAccent == .red })
        XCTAssertEqual(screen(.overview, aliases: ["a1:1234": "Maximilian"]).kidName, "Maximilian, Mia")
        let single = screen(.overview, WidgetSpec(kid: "a1:1234"))
        XCTAssertEqual(single.kidName, "Max"); XCTAssertTrue(single.rows.allSatisfy { $0.left.isEmpty })
    }

    func testErrorsAndSetup() {
        XCTAssertEqual(screen(.timetable, accounts: []).action, .setup)
        let broken = AccountView(id: "b", user: "max", data: AccountData(error: "Benutzername oder Passwort falsch.", errorCode: -8504))
        XCTAssertEqual(screen(.timetable, accounts: [eltern, broken]).error, "⚠ max: Benutzername oder Passwort falsch.")
        XCTAssertEqual(screen(.timetable, accounts: [eltern, broken], loading: true).error, "")
        XCTAssertEqual(screen(.homework, accounts: [broken]).error, "⚠ Benutzername oder Passwort falsch.")
        XCTAssertEqual(screen(.exams, WidgetSpec(kid: "a1:9999")).action, .configure)
        // Zugang des Kindes noch ohne Daten: nicht "nicht gefunden", sondern laden
        XCTAssertEqual(screen(.exams, WidgetSpec(kid: "b:1234"), accounts: [eltern, broken]).action, .refresh)
    }

    func testThemeFollowsDisplayedChild() {
        let look = Look(theme: ThemeSettings(theme: "saisonal"), birthdays: ["a1:1235": "30.11."])
        XCTAssertEqual(screen(.timetable, look: look).theme.key, "herbst")                 // Max wird gezeigt
        let mias = screen(.timetable, WidgetSpec(index: 1), look: look).theme
        XCTAssertEqual(mias.key, "geburtstag"); XCTAssertEqual(mias.ornament, "geburtstag")
        XCTAssertEqual(screen(.overview, look: look).theme.key, "geburtstag")               // alle Kinder
        XCTAssertEqual(screen(.overview, WidgetSpec(kid: "a1:1234"), look: look).theme.key, "herbst")
        XCTAssertEqual(screen(.overview).theme.key, "standard")
    }

    // ---- Nächste Stunde (docs/DESIGN.md): Zeilen, kleine Form, Stand

    private func naechste(_ t: DateTime, _ spec: WidgetSpec = WidgetSpec(), accounts: [AccountView]? = nil, loading: Bool = false) -> Screen {
        Present.screen(.next, accounts ?? Demo.accounts(t), [:], Display(), spec, t, loading: loading)
    }

    func testNaechsteStundeZeilen() {
        let s = naechste(DateTime(2026, 12, 7, 9, 50))   // die dritte Stunde (Deutsch) entfällt: Pause, dann Englisch mit Raumwechsel
        XCTAssertEqual(s.title, "Nächste Stunde"); XCTAssertEqual(s.kidName, "Max Muster"); XCTAssertTrue(s.canSwitch)
        XCTAssertEqual(s.rows.map { $0.type }, [.next, .next, .next]); XCTAssertEqual(s.rows.map { $0.key }, ["pause", "next", "after"])
        XCTAssertEqual(s.rows[0].left, "Pause"); XCTAssertEqual(s.rows[0].title, "bis 10:35")
        let dann = s.rows[1]
        XCTAssertEqual([dann.left, dann.title, dann.detail, dann.right], ["Dann", "Englisch", "Weber", "203"])
        XCTAssertEqual(dann.rightAccent, .orange); XCTAssertEqual(dann.bar, .orange)
        XCTAssertEqual(dann.change, "⇄ Raum 203 statt 101")   // Zeichen und Wort, nicht nur Farbe
        XCTAssertEqual(s.rows[2].title, "Biologie"); XCTAssertEqual(s.rows[2].change, "")
        XCTAssertEqual(s.status, "Stand 09:40"); XCTAssertFalse(s.statusOld)
        // Klein: die Zeit ohne Stundennummer („bis 11:20“ statt „3.–4. Stunde, bis 11:20“)
        let jetzt = naechste(DateTime(2026, 12, 7, 9, 50), WidgetSpec(index: 1)).rows[0]
        XCTAssertTrue(jetzt.when.contains("Stunde")); XCTAssertEqual(jetzt.whenShort, "bis 11:20")
    }

    /** Entfall: Fach durchgestrichen und rot, „✗ Entfall“ steht mit dem Wort in der Zeile; der laufende Unterricht hat `current`. */
    func testNaechsteStundeEntfallUndJetzt() {
        let mia = naechste(DateTime(2026, 12, 7, 9, 50), WidgetSpec(index: 1))   // Mia: Mathematik läuft, Musik danach entfällt
        XCTAssertEqual(mia.kidName, "Mia Muster")
        XCTAssertEqual(mia.rows.map { $0.key }, ["now", "next"])
        XCTAssertTrue(mia.rows[0].current); XCTAssertEqual(mia.rows[0].title, "Mathematik"); XCTAssertTrue(mia.rows[0].when.contains("bis "))
        let entfall = mia.rows[1]
        XCTAssertTrue(entfall.strike); XCTAssertEqual(entfall.titleAccent, .red); XCTAssertEqual(entfall.bar, .red)
        XCTAssertEqual(entfall.right, "✗ Entfall"); XCTAssertEqual(entfall.rightAccent, .red); XCTAssertEqual(entfall.detail, "")
    }

    func testNaechsteStundeUeberschriftUndKleineForm() {
        let samstag = naechste(DateTime(2026, 12, 12, 10, 0))
        XCTAssertEqual(samstag.rows.map { $0.type }, [.heading, .next, .next])
        XCTAssertEqual(samstag.rows[0].title, "Keine Stunden bis Mo 14.12.")
        XCTAssertEqual(samstag.rows[1].when, "Mo 14.12. 08:00")
        // Klein: vor der Schule, nach Schluss und in den Ferien nur Dann, Überschrift bleibt; Mittel: beides
        XCTAssertEqual(Present.fitNext(samstag.rows, small: true, limit: 4).map { $0.type }, [.heading, .next])
        XCTAssertEqual(Present.fitNext(samstag.rows, small: false, limit: 4).count, 3)
        let vor = naechste(DateTime(2026, 12, 7, 6, 30))
        XCTAssertEqual(vor.rows.map { $0.key }, ["next", "after"]); XCTAssertEqual(vor.rows[0].when, "1–2. Stunde 08:00")   // Doppelstunde
        XCTAssertEqual(Present.fitNext(vor.rows, small: true, limit: 4).map { $0.key }, ["next"])
        // Klein: Jetzt/Pause und Dann
        let pause = naechste(DateTime(2026, 12, 7, 9, 50))
        XCTAssertEqual(Present.fitNext(pause.rows, small: true, limit: 4).map { $0.key }, ["pause", "next"])
        XCTAssertEqual(Present.fitNext(pause.rows, small: true, limit: 1).map { $0.key }, ["pause"])   // knapper Platz: mindestens eine
        XCTAssertEqual(Present.fitNext(pause.rows, small: false, limit: 2).map { $0.key }, ["pause", "next"])
    }

    /** „Stand gestern“ in allen Widgets (stand_text); die kleinen Formen zeigen den Stand nur ab dem Vortag (`statusOld`). */
    func testStandGesternInAllenWidgets() {
        let t = DateTime(2026, 12, 7, 9, 50)
        func fetched(_ at: DateTime) -> [AccountView] {
            var data = Demo.accounts(t)[0].data
            data.fetchedAt = Int64(at.date().timeIntervalSince1970 * 1000)
            return [AccountView(id: "demo", user: "eltern", data: data)]
        }
        var accounts = fetched(DateTime(2026, 12, 6, 16, 30))
        for kind in WidgetKind.allCases {
            let s = Present.screen(kind, accounts, [:], Display(), WidgetSpec(), t)
            XCTAssertEqual(s.status, "Stand gestern 16:30", kind.key)
        }
        XCTAssertTrue(naechste(t, accounts: accounts).statusOld)
        XCTAssertEqual(naechste(t, accounts: accounts, loading: true).status, "Aktualisiere …")
        XCTAssertFalse(naechste(t, accounts: accounts, loading: true).statusOld)
        accounts = fetched(DateTime(2026, 12, 5, 7, 5))
        XCTAssertEqual(naechste(t, accounts: accounts).status, "Stand 05.12. 07:05")
    }

    func testNaechsteStundeFehlerOhneStunden() {
        let child = Child(id: 1, name: "Max Muster", classId: 1, className: "1a")
        let broken = AccountView(id: "a1", user: "eltern", data: AccountData(
            children: [ChildData(child: child, errors: ["timetable": "Keine Verbindung"])], fetchedAt: 1))
        let s = naechste(now, accounts: [broken])
        XCTAssertTrue(s.rows.isEmpty); XCTAssertEqual(s.empty, ""); XCTAssertEqual(s.error, "⚠ Stundenplan: Keine Verbindung")
        let ok = AccountView(id: "a1", user: "eltern", data: AccountData(children: [ChildData(child: child)], fetchedAt: 1))
        let leer = naechste(now, accounts: [ok])
        XCTAssertEqual(leer.rows.map { $0.title }, ["Keine Stunden in den nächsten zwei Wochen."]); XCTAssertEqual(leer.rows[0].type, .heading)
        XCTAssertEqual(naechste(now, accounts: []).action, .setup)
        XCTAssertEqual(WidgetKind.of("next"), .next)
    }

    /// Der Balken der laufenden Stunde: Blau (Akzent) nur ohne Status; Änderung, Prüfung und Entfall behalten ihre Farbe (wie auf allen Plattformen).
    func testBalkenDerLaufendenStundeMitStatus() {
        func row(_ bar: Accent, current: Bool, strike: Bool = false) -> Row { Row(type: .lesson, title: "M", current: current, bar: bar, strike: strike) }
        XCTAssertTrue(row(.none, current: true).barUsesAccent)
        XCTAssertTrue(row(.blue, current: true).barUsesAccent)
        XCTAssertFalse(row(.orange, current: true).barUsesAccent)   // Änderung vor „läuft“
        XCTAssertFalse(row(.purple, current: true).barUsesAccent)
        XCTAssertFalse(row(.red, current: true, strike: true).barUsesAccent)
        XCTAssertFalse(row(.none, current: false).barUsesAccent)
    }
}
