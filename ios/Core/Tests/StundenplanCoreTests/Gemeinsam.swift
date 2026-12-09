import Foundation

/*
 * Die gemeinsamen Daten aller Plattformen (gemeinsam/, RF-5): Testfälle und fiktive Namen. Nur Foundation, damit die
 * Datei auch im Mac-Paket gilt (dort als Verweis). Die Wurzel des Repos wird vom Pfad dieser Datei aus gesucht.
 */
enum Gemeinsam {
    static let root: URL = {
        var u = URL(fileURLWithPath: #filePath).deletingLastPathComponent()
        while !FileManager.default.fileExists(atPath: u.appendingPathComponent("gemeinsam/fiktiv.json").path) {
            let parent = u.deletingLastPathComponent()
            if parent == u { fatalError("gemeinsam/ nicht gefunden") }
            u = parent
        }
        return u
    }()

    /** Text einer Datei unter gemeinsam/ (zum Beispiel "faelle/regeln.json"); eine fehlende Datei ist ein Fehler. */
    static func text(_ path: String) -> String {
        do { return try String(contentsOf: root.appendingPathComponent("gemeinsam/" + path), encoding: .utf8) }
        catch { fatalError("gemeinsam/\(path) nicht lesbar") }
    }
}

/** Fiktive Werte aus gemeinsam/fiktiv.json (SI-7: Tests nutzen nur diese Namen, Server, Schulen und Geburtstage). */
enum MockDaten {
    private static let doc: [String: Any] = {
        let object = try? JSONSerialization.jsonObject(with: Data(Gemeinsam.text("fiktiv.json").utf8))
        return (object as? [String: Any]) ?? [:]
    }()

    private static func string(_ key: String) -> String { (doc[key] as? String) ?? "" }

    /** "2016-02-29" → "29.02.2016". */
    private static func dotted(_ iso: String) -> String { iso.split(separator: "-").reversed().joined(separator: ".") }

    /** Geburtstag des Schülers (Kennung wie im Mock) als "TT.MM.JJJJ". */
    static func geburtstag(_ id: Int) -> String {
        let kids = doc["schueler"] as? [String: [String: Any]] ?? [:]
        return dotted((kids["\(id)"]?["geburtstag"] as? String) ?? "")
    }

    /** Alle Geburtstage des Mocks (Schüler und Eltern): (Kennung, "JJJJ-MM-TT"). */
    static var geburtstage: [(id: String, datum: String)] {
        let kids = doc["schueler"] as? [String: [String: Any]] ?? [:]
        let parents = doc["eltern"] as? [String: [String: Any]] ?? [:]
        return kids.merging(parents) { a, _ in a }.compactMap { k, v in (v["geburtstag"] as? String).map { (k, $0) } }
            .sorted { $0.id < $1.id }
    }

    static var klasseUnbekannt: String { string("klasse_unbekannt") }
    static var server: String { string("server") }
    static var webuntisVersion: String { string("webuntis_version") }
    static var server2: String { string("server_2") }
    static var schuleBindestrich: String { string("schule_mit_bindestrich") }
    static var schuleLeerzeichen: String { string("schule_mit_leerzeichen") }
    static var schalttag: String { dotted(string("geburtstag_schalttag")) }
}
