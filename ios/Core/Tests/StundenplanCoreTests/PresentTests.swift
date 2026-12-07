import XCTest
@testable import StundenplanCore

/** Widget-Inhalte: Kinderwahl, Wechsel, Reiter, Fehler, Design – entspricht PresentTest.kt. */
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

    func testSectionErrorReplacesEmptyText() {
        let s = screen(.homework, WidgetSpec(kid: "a1:1235"))
        XCTAssertTrue(s.rows.isEmpty); XCTAssertTrue(s.emptyIsError)
        XCTAssertEqual(s.empty, "⚠ Hausübungen: Keine Berechtigung (von der Schule nicht freigegeben).")
        XCTAssertEqual(screen(.exams, WidgetSpec(kid: "a1:1235")).empty, "Keine Tests in den nächsten Wochen.")
    }

    func testCombinedTabs() {
        XCTAssertEqual(screen(.combined).section, "timetable")
        XCTAssertEqual(screen(.combined).tabs, Rules.sections)
        let s = screen(.combined, WidgetSpec(section: "classreg"))
        XCTAssertEqual(s.section, "classreg"); XCTAssertEqual(s.title, "Klassenbucheinträge")
        XCTAssertEqual(s.rows.map { $0.title }, ["Hausübung vergessen"])
        let a = screen(.combined, WidgetSpec(section: "absences"))
        XCTAssertEqual(a.title, "Abwesenheiten"); XCTAssertEqual(a.rows.map { $0.title }, ["Abwesend: Krankheit"])
        XCTAssertEqual(a.rows[0].rightAccent, .red); XCTAssertEqual(a.rows[0].detail, "08:00–13:10")
        XCTAssertEqual(screen(.combined, WidgetSpec(section: "quatsch")).section, "timetable")
    }

    /** Gewählte Reiter: feste Reihenfolge, aktiver Reiter fällt auf den ersten zurück. */
    func testCombinedChosenTabs() {
        let spec = WidgetSpec(section: "timetable", tabs: ["messages", "absences", "classreg", "quatsch"])
        let s = screen(.combined, spec)
        XCTAssertEqual(s.tabs, ["classreg", "absences", "messages"]); XCTAssertEqual(s.section, "classreg")
        var onMessages = spec
        onMessages.section = "messages"
        let m = screen(.combined, onMessages)
        XCTAssertEqual(m.title, "Mitteilungen"); XCTAssertEqual(m.rows.map { $0.title }, ["Elternabend"])
        XCTAssertEqual(WidgetSpec(tabs: ["quatsch"]).shownTabs, Rules.sections)
    }

    func testClassregAndAbsencesSeparate() {
        let c = screen(.classreg)
        XCTAssertEqual(c.title, "Klassenbucheinträge"); XCTAssertEqual(c.rows.map { $0.title }, ["Hausübung vergessen"])
        XCTAssertEqual(c.rows[0].right, "Deutsch")
        let a = screen(.absences)
        XCTAssertEqual(a.title, "Abwesenheiten"); XCTAssertEqual(a.rows.map { $0.title }, ["Abwesend: Krankheit"])
        XCTAssertEqual(a.rows[0].right, "offen"); XCTAssertEqual(a.rows[0].bar, .red)
        XCTAssertEqual(screen(.absences, WidgetSpec(kid: "a1:1235")).empty, "Keine Abwesenheiten in den letzten 30 Tagen.")
        // Fehler nur im betroffenen Bereich
        var maxNoAbs = max
        maxNoAbs.errors = ["absences": "Keine Berechtigung."]
        let noAbs = AccountView(id: "a3", user: "max", data: AccountData(children: [maxNoAbs], fetchedAt: 1))
        XCTAssertEqual(screen(.absences, accounts: [noAbs]).error, "⚠ Abwesenheiten: Keine Berechtigung.")
        XCTAssertEqual(screen(.classreg, accounts: [noAbs]).error, "")
    }

    func testClassregNotOfferedIsNoError() {
        var off = max
        off.classreg = []
        off.errors = ["classreg": Rules.classregNotOffered]
        let acc = AccountView(id: "a3", user: "max", data: AccountData(children: [off], fetchedAt: 1))
        let s = screen(.classreg, accounts: [acc])
        XCTAssertEqual(s.empty, Rules.classregNotOffered); XCTAssertFalse(s.emptyIsError); XCTAssertEqual(s.error, "")
        let c = screen(.combined, WidgetSpec(section: "classreg"), accounts: [acc])
        XCTAssertEqual(c.empty, Rules.classregNotOffered); XCTAssertFalse(c.emptyIsError)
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
        XCTAssertTrue(e.emptyIsError); XCTAssertEqual(e.empty, "⚠ Mitteilungen: Keine Berechtigung.")
    }

    func testOverviewAllTogether() {
        let s = screen(.overview)
        XCTAssertEqual(s.title, "Übersicht"); XCTAssertEqual(s.kidName, "Max, Mia"); XCTAssertFalse(s.canSwitch)
        XCTAssertEqual(s.rows[0].title, "✉ Elternabend")
        XCTAssertTrue(s.rows.contains { $0.left == "Max" && $0.title.hasPrefix("✗") })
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
        let look = Look(theme: ThemeSettings(theme: "saisonal"), birthdays: ["a1:1235": "30.11.2016"])
        XCTAssertEqual(screen(.timetable, look: look).theme.key, "herbst")                 // Max wird gezeigt
        let mias = screen(.timetable, WidgetSpec(index: 1), look: look).theme
        XCTAssertEqual(mias.key, "geburtstag"); XCTAssertEqual(mias.ornament, "geburtstag")
        XCTAssertEqual(screen(.overview, look: look).theme.key, "geburtstag")               // alle Kinder
        XCTAssertEqual(screen(.overview, WidgetSpec(kid: "a1:1234"), look: look).theme.key, "herbst")
        XCTAssertEqual(screen(.overview).theme.key, "standard")
    }
}
