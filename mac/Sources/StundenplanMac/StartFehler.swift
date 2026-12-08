import Foundation

/**
 * Meldung auf stderr, wenn der Start scheitert: fester Satz und Typ des Fehlers, nie seine Beschreibung
 * (sie kann Pfade, Namen oder Server nennen; SI-7).
 */
enum StartFehler {
    static func text(_ error: Error) -> String {
        "StundenplanWidget: Unerwarteter Fehler (\(type(of: error)))"
    }
}
