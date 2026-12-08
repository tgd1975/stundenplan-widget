import Foundation

/** Fiktive Werte aus tools/mock_untis.py (SI-7: Tests nutzen nur diese Namen, Schulen und Geburtstage). */
enum MockDaten {
    private static var source: String {
        (try? String(contentsOf: repoRoot.appendingPathComponent("tools/mock_untis.py"), encoding: .utf8)) ?? ""
    }

    /** Eine Textkonstante, zum Beispiel GEBURTSTAG_SCHALTTAG. */
    static func string(_ name: String) -> String {
        let line = source.split(separator: "\n").first { $0.hasPrefix(name + " ") }.map(String.init) ?? ""
        return line.split(separator: "\"").dropFirst().first.map(String.init) ?? ""
    }

    /** "2016-02-29" → "29.02.2016". */
    private static func dotted(_ iso: String) -> String { iso.split(separator: "-").reversed().joined(separator: ".") }

    /** Geburtstag des Schülers (Kennung wie in STUDENTS) als "TT.MM.JJJJ". */
    static func geburtstag(_ id: Int) -> String {
        let line = source.split(separator: "\n").first { $0.hasPrefix("GEBURTSTAGE") }.map(String.init) ?? ""
        let parts = line.components(separatedBy: "\(id): \"")
        return parts.count > 1 ? dotted(String(parts[1].prefix(10))) : ""
    }

    static var server: String { string("FIKTIVER_SERVER") }
    static var server2: String { string("FIKTIVER_SERVER_2") }
    static var schuleBindestrich: String { string("SCHULE_MIT_BINDESTRICH") }
    static var schuleLeerzeichen: String { string("SCHULE_MIT_LEERZEICHEN") }

    static var schalttag: String { dotted(string("GEBURTSTAG_SCHALTTAG")) }
}
