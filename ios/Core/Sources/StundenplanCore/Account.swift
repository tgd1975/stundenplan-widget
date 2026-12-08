import Foundation

/** Ein WebUntis-Zugang (Schüler- oder Eltern-Konto). Das Passwort liegt im Schlüsselspeicher (SI-1). */
struct Account: Codable, Equatable, Identifiable {
    var id: String
    var server = ""
    var school = ""
    var user = ""
    var className = ""     // optional: Klassenplan, falls der Schülerplan gesperrt ist

    var isComplete: Bool { !server.isBlank && !school.isBlank && !user.isBlank }
    var cacheKey: String { "\(server)|\(school)|\(user)|\(className)" }
    var label: String { "\(user) @ \(school)" }

    init(id: String, server: String = "", school: String = "", user: String = "", className: String = "") {
        self.id = id
        self.server = server
        self.school = school
        self.user = user
        self.className = className
    }

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        id = try c.decode(String.self, forKey: .id)
        server = try c.decodeIfPresent(String.self, forKey: .server) ?? ""
        school = try c.decodeIfPresent(String.self, forKey: .school) ?? ""
        user = try c.decodeIfPresent(String.self, forKey: .user) ?? ""
        className = try c.decodeIfPresent(String.self, forKey: .className) ?? ""
    }
}

/** Server-Adresse vor Speichern, Verbindungstest und Abruf prüfen (SI-5, Regel im Datenkern). */
enum ServerRule {
    static func check(_ server: String) throws {
        let address = Untis.normalizeServer(server)
        if address.isEmpty { throw UntisError(0, Texte.fehlerServerAdresseUngueltig) }
        if !Untis.urlAllowed(address) { throw UntisError(0, Untis.httpsOnly) }
    }
}
