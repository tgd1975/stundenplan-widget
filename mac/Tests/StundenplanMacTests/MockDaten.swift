import Foundation

/** Fiktive Namen aus tools/mock_untis.py (SI-7: Tests nutzen nur diese Server und Schulen). */
enum MockDaten {
    private static let repoRoot = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent()
        .deletingLastPathComponent().deletingLastPathComponent()

    private static var source: String {
        (try? String(contentsOf: repoRoot.appendingPathComponent("tools/mock_untis.py"), encoding: .utf8)) ?? ""
    }

    /** Eine Textkonstante aus dem Mock, zum Beispiel FIKTIVER_SERVER. */
    static func string(_ name: String) -> String {
        let line = source.split(separator: "\n").first { $0.hasPrefix(name + " ") }.map(String.init) ?? ""
        return line.split(separator: "\"").dropFirst().first.map(String.init) ?? ""
    }

    static var server: String { string("FIKTIVER_SERVER") }
}
