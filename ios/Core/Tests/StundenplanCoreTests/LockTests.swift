#if !os(macOS)
import XCTest
@testable import StundenplanCore

/**
 * Sperrbildschirm am iPhone (GU-9): was Rechteck, Kreis und Zeile über der Uhr zeigen. Beispieldaten aus `Demo` (fiktiv, SI-7) am
 * Montag, 7.12.2026: Max (8b, Mo: M M · D entfällt · E mit Raumwechsel · BIO BIO · SP SP) und Mia (5a).
 */
final class LockTests: XCTestCase {
    private func at(_ h: Int, _ m: Int, day: Int = 7) -> DateTime { DateTime(2026, 12, day, h, m) }

    private func card(_ kind: WidgetKind, _ now: DateTime, kid: String = WidgetSpec.all, overdue: Bool = false,
                      accounts: [AccountView]? = nil, display: Display = Display()) -> LockCard {
        Lock.card(kind, accounts ?? Demo.accounts(now), [:], display, WidgetSpec(kid: kid, overdue: overdue), now)
    }

    private func texts(_ c: LockCard) -> [String] { c.lines.map { $0.text } }

    /** Die Beispieldaten, mit einer Änderung an den Daten des Zugangs. */
    private func demo(_ now: DateTime, _ edit: (inout AccountData) -> Void) -> [AccountView] {
        let a = Demo.accounts(now)[0]
        var d = a.data
        edit(&d)
        return [AccountView(id: a.id, user: a.user, data: d)]
    }

    /** Nur Max: ein Kind, also kein Vorname (SBE-6). */
    private func onlyMax(_ now: DateTime) -> [AccountView] { demo(now) { $0.children = [$0.children[0]] } }

    // ---- Nächste Stunde

    func testNaechsteStundeInDerStunde() {
        let c = card(.next, at(10, 40))
        XCTAssertEqual(texts(c), ["Jetzt Englisch · 203 ⇄", "bis 11:20, dann", "Biologie · BIO1"])
        XCTAssertEqual(c.lines.map { $0.bold }, [true, false, true])
        XCTAssertEqual(c.circle, LockCircle(top: "Dann", middle: "BIO", bottom: "BIO1"))
        XCTAssertEqual(c.inline, "BIO 11:40 · BIO1")
    }

    func testNaechsteStundeInDerPauseMitEntfallUndRaumwechsel() {
        let c = card(.next, at(9, 50))
        XCTAssertEqual(texts(c), ["Pause bis 10:35", "dann", "Englisch · 203 ⇄"])
        XCTAssertEqual(c.circle, LockCircle(top: "Dann", middle: "E", bottom: "203 ⇄"))
        XCTAssertEqual(c.inline, "E 10:35 · 203 ⇄")
    }

    func testEntfallStehtMitZeichenUndWort() {
        // 09:00: die nächste Stunde ist die entfallene Deutschstunde
        let c = card(.next, at(9, 0))
        XCTAssertEqual(texts(c)[2], "✗ Deutsch · Entfall")
        XCTAssertEqual(c.circle, LockCircle(top: "Dann", middle: "D", bottom: "✗"))
        XCTAssertEqual(c.inline, "✗ D 09:50")
    }

    func testNaechsteStundeVorDerSchule() {
        let c = card(.next, at(6, 30))
        XCTAssertEqual(texts(c), ["1–2. Stunde 08:00", "Mathematik · 101", "Danach ✗ Deutsch · Entfall"])
        XCTAssertEqual(c.lines.map { $0.bold }, [true, true, false])
        XCTAssertEqual(c.circle.top, "Dann")
    }

    func testNaechsteStundeNachSchlussUndAmWochenende() {
        let after = card(.next, at(16, 0))
        XCTAssertEqual(after.lines[0], LockLine(text: "Schluss für heute", bold: true))
        XCTAssertEqual(after.circle.top, "morgen")
        XCTAssertTrue(after.inline.contains("morgen"))
        let weekend = card(.next, at(10, 0, day: 12))
        XCTAssertTrue(weekend.lines[0].text.hasPrefix("Keine Stunden bis "))
        XCTAssertEqual(weekend.circle.top, "Mo")
    }

    func testNaechsteStundeOhneStundenUndOhneZugang() {
        let a = demo(at(10, 0)) { $0.children[0].lessons = [] }
        let c = card(.next, at(10, 0), accounts: a)
        XCTAssertEqual(c.lines[0].text, Texte.leerStundenplan)
        XCTAssertEqual(c.inline, Texte.sperrKeineStunden)
        XCTAssertEqual(c.circle, LockCircle(middle: "–"))
        let none = Lock.card(.next, [], [:], Display(), WidgetSpec(), at(10, 0))
        XCTAssertEqual(texts(none), ["Nächste Stunde", Texte.leerNichtEingerichtet + " " + Texte.hinweisNichtEingerichtet])
    }

    // ---- Name nur bei mehreren Kindern

    func testVornameNurBeiMehrerenKindern() {
        XCTAssertEqual(card(.next, at(10, 40)).name, "Max")
        XCTAssertEqual(card(.next, at(10, 40), kid: "demo:1235").name, "Mia")
        XCTAssertEqual(card(.next, at(10, 40), accounts: onlyMax(at(10, 40))).name, "")
        for kind in Lock.kinds { XCTAssertEqual(card(kind, at(10, 40), accounts: onlyMax(at(10, 40))).name, "", kind.key) }
    }

    // ---- Stundenplan

    func testStundenplanAbDerLaufendenStunde() {
        let c = card(.timetable, at(10, 40))
        XCTAssertEqual(texts(c), ["Stundenplan ab 4.", "4 Englisch · 203 ⇄", "5–6 Biologie · 7–8 Sport"])
        XCTAssertEqual(c.lines.map { $0.bold }, [true, false, false])
    }

    func testStundenplanMitEntfallUndAnderemTag() {
        let c = card(.timetable, at(9, 0))
        XCTAssertEqual(texts(c), ["Stundenplan ab 1.", "1–2 Mathematik · 101", "3 ✗ Deutsch · 4 Englisch ⇄"])
        // 09:40: die Mathestunde ist vorbei, die entfallene Deutschstunde steht oben (✗ mit Wort in „Entfall“ nur im Rechteck von „Nächste Stunde“)
        XCTAssertEqual(texts(card(.timetable, at(9, 40)))[0], "Stundenplan ab 3.")
        XCTAssertEqual(texts(card(.timetable, at(9, 40)))[1], "3 ✗ Deutsch")
        let tomorrow = card(.timetable, at(16, 0))
        XCTAssertEqual(texts(tomorrow)[0], "Stundenplan morgen ab 1.")
    }

    func testStundenplanKurzeNamenUndLeer() {
        XCTAssertEqual(texts(card(.timetable, at(10, 40), display: Display(shortNames: true)))[1], "4 E · 203 ⇄")
        let a = demo(at(10, 0)) { $0.children[0].lessons = [] }
        XCTAssertEqual(texts(card(.timetable, at(10, 0), accounts: a)), ["Stundenplan", Texte.leerStundenplan])
    }

    // ---- Tests

    func testTestsNaechsterUndZahlDieserWoche() {
        let c = card(.exams, at(10, 0))
        XCTAssertEqual(texts(c), ["Test Mi 09.12.", "Mathematik · Schularbeit", "1 diese Woche"])
        XCTAssertEqual(c.circle, LockCircle(top: "Tests", middle: "1", bottom: "Woche"))
    }

    func testTestsKeinerDieseWocheUndKeiner() {
        // der nächste Test liegt erst in der Woche danach: die Zeile mit der Zahl fehlt
        let later = demo(at(10, 0)) { $0.children[0].exams = [Exam(id: 7, date: 20261216, start: 800, subject: "Englisch", kind: "Test")] }
        let fr = card(.exams, at(10, 0), accounts: later)
        XCTAssertEqual(texts(fr), ["Test Mi 16.12.", "Englisch · Test"])
        XCTAssertEqual(fr.circle.middle, "0")
        let a = demo(at(10, 0)) { $0.children[0].exams = [] }
        let none = card(.exams, at(10, 0), accounts: a)
        XCTAssertEqual(texts(none), ["Tests", Texte.leerTests])
        XCTAssertEqual(none.circle, LockCircle(top: "Tests", middle: "0", bottom: "Woche"))
    }

    // ---- Hausübungen

    func testHausuebungenBisMorgenUndBisFreitag() {
        let c = card(.homework, at(10, 0))
        XCTAssertEqual(texts(c), ["Hausübungen bis morgen", "Englisch", "1 bis Freitag"])
        XCTAssertEqual(c.circle, LockCircle(top: "HÜ", middle: "1", bottom: "morgen"))
        let late = card(.homework, at(10, 0), overdue: true)
        // Überfälliges trägt ohne Farbe ein Wort; Kreis und Zeile zählen dieselben Einträge
        XCTAssertEqual(texts(late), ["Hausübungen bis morgen", "Biologie, Englisch", "1 überfällig", "1 bis Freitag"])
        XCTAssertEqual(late.circle.middle, "2")
        XCTAssertFalse(texts(c).contains { $0.contains("überfällig") })
    }

    func testHausuebungenNichtsBisMorgen() {
        let a = demo(at(10, 0)) { $0.children[0].homework = [Homework(id: 9, subject: "Physik", dueDate: 20261210)] }
        let c = card(.homework, at(10, 0), accounts: a)
        XCTAssertEqual(texts(c), ["Hausübungen bis morgen", "Nichts bis morgen", "1 bis Freitag"])
        XCTAssertEqual(c.circle.middle, "0")
        let many = demo(at(10, 0)) { $0.children[0].homework = (1...5).map { Homework(id: Int64($0), subject: "F\($0)", dueDate: 20261208) } }
        XCTAssertEqual(texts(card(.homework, at(10, 0), accounts: many))[1], "F1, F2, F3 + 2 weitere")
    }

    func testHausuebungenZaehlenEintraegeNichtFaecher() {
        let two = demo(at(10, 0)) {
            $0.children[0].homework = [Homework(id: 1, subject: "Englisch", dueDate: 20261208), Homework(id: 2, subject: "Englisch", dueDate: 20261208)]
        }
        let c = card(.homework, at(10, 0), accounts: two)
        XCTAssertEqual(texts(c), ["Hausübungen bis morgen", "Englisch, Englisch"])
        XCTAssertEqual(c.circle.middle, "2")
        let many = demo(at(10, 0)) { $0.children[0].homework = (1...5).map { Homework(id: Int64($0), subject: "Englisch", dueDate: 20261208) } }
        let m = card(.homework, at(10, 0), accounts: many)
        XCTAssertEqual(texts(m)[1], "Englisch, Englisch, Englisch + 2 weitere")
        XCTAssertEqual(m.circle.middle, "5")
    }

    func testStundenplanAnAnderemTagMitWochentag() {
        // Freitag nach Schluss: der nächste Schultag ist der Montag, also der Wochentag statt „morgen“
        let c = card(.timetable, at(17, 0, day: 11))
        XCTAssertEqual(texts(c)[0], "Stundenplan Montag ab 1.")
    }

    // ---- Stand, Fehler, nichts Heikles

    func testStandUndFehlerAlsHinweiszeile() {
        let fetched = Int64(DateTime(2026, 12, 6, 16, 30).date().timeIntervalSince1970 * 1000)
        let a = demo(at(10, 0)) { $0.fetchedAt = fetched }
        let c = card(.exams, at(10, 0), accounts: a)
        XCTAssertEqual(c.lines.last, LockLine(text: "Stand gestern 16:30", note: true))
        let broken = demo(at(10, 0)) { $0.fetchedAt = fetched; $0.error = "Anmeldung fehlgeschlagen (keine Sitzung erhalten)." }
        let e = card(.exams, at(10, 0), accounts: broken)
        XCTAssertEqual(e.lines.suffix(2).map { $0.text }, ["Stand gestern 16:30", Texte.sperrFehler])
        XCTAssertFalse(e.lines.contains { $0.text.contains("Anmeldung fehlgeschlagen") }, "keine Einzelheiten am Sperrbildschirm")
    }

    func testNurDieVierArtenUndNichtsHeikles() {
        XCTAssertEqual(Lock.kinds, [.next, .timetable, .exams, .homework])
        // Klassenbuch, Abwesenheiten, Mitteilungen, Übersicht und Sammel zeigen nie Inhalte (SBE-5)
        for kind in [WidgetKind.classreg, .absences, .messages, .overview, .combined] {
            let c = card(kind, at(10, 0))
            let all = (texts(c) + [c.inline, c.circle.middle]).joined(separator: "|")
            for secret in ["Krankheit", "Elternabend", "Schulfrei", "Hausübung vergessen", "Lob"] { XCTAssertFalse(all.contains(secret), "\(kind.key): \(secret)") }
            XCTAssertEqual(c.lines.count, 1, kind.key)
        }
    }
}
#endif
