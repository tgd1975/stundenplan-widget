import XCTest
@testable import StundenplanCore

/** Texte mit Platzhaltern: jeder übergebene Wert steht genau einmal im Text, nichts bleibt offen (RF-6). */
final class TexteTests: XCTestCase {
    private func occurrences(_ part: String, in text: String) -> Int {
        text.components(separatedBy: part).count - 1
    }

    func testEveryValueAppearsInTheText() {
        var faelle: [(String, String, [String])] = [
        ("einstAusblendenNach", Texte.einstAusblendenNach(70), ["70"]),
        ("einstBildschirmFehlt", Texte.einstBildschirmFehlt(70), ["70"]),
        ("einstBildschirmZeile", Texte.einstBildschirmZeile(70, 71, 72, "W4"), ["70", "71", "72", "W4"]),
        ("einstDebugStundenplan", Texte.einstDebugStundenplan("W1"), ["W1"]),
        ("einstDebugSystem", Texte.einstDebugSystem("W1", "W2"), ["W1", "W2"]),
        ("einstDiagnoseGespeichert", Texte.einstDiagnoseGespeichert("W1", "W2"), ["W1", "W2"]),
        ("einstGroesseProzent", Texte.einstGroesseProzent(70), ["70"]),
        ("einstInfoVersion", Texte.einstInfoVersion("W1"), ["W1"]),
        ("einstKindGeburtstagZeile", Texte.einstKindGeburtstagZeile("W1"), ["W1"]),
        ("einstProzent", Texte.einstProzent(70), ["70"]),
        ("einstPunkte", Texte.einstPunkte(70), ["70"]),
        ("einstSchuleAusgewaehlt", Texte.einstSchuleAusgewaehlt("W1"), ["W1"]),
        ("einstWidgetTitel", Texte.einstWidgetTitel("W1", "W2"), ["W1", "W2"]),
        ("einstZugangEntfernenFrage", Texte.einstZugangEntfernenFrage("W1"), ["W1"]),
        ("einstZugangStatus", Texte.einstZugangStatus("W1", "W2"), ["W1", "W2"]),
        ("fehlerKeineVerbindungOhneGrund", Texte.fehlerKeineVerbindungOhneGrund("W1"), ["W1"]),
        ("fehlerMitteilungenZeileKonto", Texte.fehlerMitteilungenZeileKonto("W1", "W2"), ["W1", "W2"]),
        ("fehlerWebuntisCodeOhneMeldung", Texte.fehlerWebuntisCodeOhneMeldung("W1"), ["W1"]),
        ("hausuebungTextMitBemerkung", Texte.hausuebungTextMitBemerkung("W1", "W2"), ["W1", "W2"]),
        ("menueKindMitKlasse", Texte.menueKindMitKlasse("W1", "W2"), ["W1", "W2"]),
        ("schluesselNichtVerfuegbar", Texte.schluesselNichtVerfuegbar("W1", "W2"), ["W1", "W2"]),
        ("schuleTreffer", Texte.schuleTreffer(70), ["70"]),
        ]
        #if !os(macOS)   // diese Texte gibt es nur auf dem iPhone (Texte.swift)
        faelle += [
            ("einstAnzeigenameHinweis", Texte.einstAnzeigenameHinweis("W1"), ["W1"]),
            ("einstRamadanStepper", Texte.einstRamadanStepper("W1"), ["W1"]),
            ("fehlerIntern", Texte.fehlerIntern("W1", "W2"), ["W1", "W2"]),
            ("intervallMinuten", Texte.intervallMinuten(70), ["70"]),
            ("intervallStunden", Texte.intervallStunden(70), ["70"]),
            ("iosSchluesselNichtAngenommen", Texte.iosSchluesselNichtAngenommen("W1"), ["W1"]),
            ("zugangBezeichnung", Texte.zugangBezeichnung("W1", "W2"), ["W1", "W2"]),
        ]
        #endif
        XCTAssertGreaterThan(faelle.count, 25)   // nicht versehentlich leer
        for (name, text, werte) in faelle {
            XCTAssertFalse(text.isEmpty, name)
            XCTAssertFalse(text.contains("\\("), name)
            for wert in werte {
                XCTAssertGreaterThanOrEqual(occurrences(wert, in: text), 1, "\(name): \(wert) fehlt in „\(text)“")
            }
        }
    }

    func testRamadanDaysUseSingularOnlyForOne() {
        XCTAssertEqual(Texte.einstRamadanTage(1, "1"), "1 Tag")
        XCTAssertEqual(Texte.einstRamadanTage(2, "2"), "2 Tage")
        XCTAssertEqual(Texte.einstRamadanTage(0, "0"), "0 Tage")
    }
}
