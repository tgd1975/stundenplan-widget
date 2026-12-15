import XCTest
@testable import StundenplanMac

/**
 * Größe und Bildschirme gegen die gemeinsamen Fälle (gemeinsam/faelle/anordnung.json, erzeugt von der Referenz in linux/).
 * Der Mac rechnet in Punkten und hat keinen Maßstab je Bildschirm; die Fälle mit Maßstab ≠ 100 prüfen trotzdem den Kern
 * (`Arrangement.topLefts` mit `gap`), den Windows später mit seinen Maßstäben benutzt. Der Abschnitt `zuordnung` gilt auch am Mac:
 * bei „Frei“ gehört ein Widget zu dem Bildschirm, auf dem sein Mittelpunkt liegt, sonst zum Hauptbildschirm
 * (`Monitors.ofWindow`, `Placement.visible` nutzt dieselbe Regel; docs/DESIGN.md).
 */
final class GemeinsamAnordnungTests: XCTestCase {
    private static let doc: JSON = {
        do { return try JSON.parse(Gemeinsam.text("faelle/anordnung.json")) } catch { fatalError("faelle/anordnung.json: kein JSON") }
    }()

    private func section(_ json: JSON?, _ name: String, atLeast: Int) -> [JSON] {
        let list = json?[name]?.arrayValue ?? []
        XCTAssertGreaterThanOrEqual(list.count, atLeast, "Abschnitt \(name) fehlt oder ist zu kurz")
        return list
    }

    private func int(_ json: JSON?) -> Int { Int(asLong(json)) }

    private func bool(_ json: JSON?) -> Bool {
        if case .bool(let b)? = json { return b }
        return false
    }

    private func monitors(_ json: JSON?) -> [Monitor] {
        (json?.arrayValue ?? []).map { m in
            let w = (m["arbeitsbereich"]?.arrayValue ?? []).map { CGFloat(asLong($0)) }
            return Monitor(width: int(m["breite"]), height: int(m["hoehe"]), x: int(m["x"]), y: int(m["y"]),
                           primary: bool(m["haupt"]), scale: int(m["skalierung"]),
                           workArea: CGRect(x: w[0], y: w[1], width: w[2], height: w[3]))
        }
    }

    private func sizes(_ json: JSON?) -> [CGSize] {
        (json?.arrayValue ?? []).map { f in
            let n = (f.arrayValue ?? []).map { CGFloat(asLong($0)) }
            return CGSize(width: n[0], height: n[1])
        }
    }

    // ------------------------------------------------------------------ Größe

    func testRangeOfTheSize() {
        let b = Self.doc["groesse"]?["bereich"]
        XCTAssertEqual([Groesse.min, Groesse.max, Groesse.step, Groesse.standard],
                       [int(b?["min"]), int(b?["max"]), int(b?["schritt"]), int(b?["vorgabe"])])
    }

    func testNormalizeTheSize() {
        for f in section(Self.doc["groesse"], "normieren", atLeast: 15) {
            XCTAssertEqual(Groesse.norm(f["eingabe"]), int(f["ergebnis"]), "\(String(describing: f["eingabe"]))")
        }
    }

    func testPixelsRoundHalfUpAndMirrorNegatives() {
        let cases = section(Self.doc["groesse"], "pixel", atLeast: 30)
        for f in cases {
            XCTAssertEqual(Groesse.scaled(int(f["wert"]), percent: int(f["prozent"])), int(f["ergebnis"]), "\(f)")
        }
        XCTAssertEqual(Set(cases.map { int($0["prozent"]) }), [80, 100, 130])
        XCTAssertTrue(cases.filter { int($0["prozent"]) == 100 }.allSatisfy { int($0["wert"]) == int($0["ergebnis"]) })
        XCTAssertTrue(cases.contains { int($0["wert"]) < 0 })
    }

    func testWindowSizeIsRoundedOnce() {
        let cases = section(Self.doc, "fenster", atLeast: 10)
        for f in cases {
            XCTAssertEqual(Groesse.windowScaled(int(f["grundwert"]), scale: int(f["groesse"]), percent: int(f["massstab"])),
                           int(f["ergebnis"]), "\(f)")
        }
        // 352 × 130 % × 150 %: einmal gerundet 686, zweimal (462 und dann 687) wäre falsch
        XCTAssertEqual(Groesse.windowScaled(352, scale: 130, percent: 150), 686)
    }

    // ------------------------------------------------------------------ Bildschirme

    func testScreensKeyPositionAndChoice() {
        let cases = section(Self.doc, "bildschirme", atLeast: 10)
        for f in cases {
            let mons = monitors(f["bildschirme"])
            let stored = asStr(f["gespeichert"])
            let e = f["ergebnis"]
            guard let chosen = Monitors.choose(mons, stored: stored) else {
                XCTAssertEqual(e?["liste"]?.arrayValue?.count, 0, "\(asStr(f["name"]))")
                XCTAssertEqual(e?["wirksam"], JSON.null, "\(asStr(f["name"]))")
                continue
            }
            let main = mons[Monitors.mainIndex(mons)!]
            let list = Monitors.ordered(mons).map { i -> JSON in
                let isMain = i == Monitors.mainIndex(mons)
                return .object(["nummer": .int(Int64(Monitors.number(mons, i))),
                                "schluessel": .string(isMain ? "" : Monitors.key(mons[i], main: main)),
                                "lage": .string(isMain ? "" : Monitors.side(mons[i], main: main).rawValue)])
            }
            XCTAssertEqual(e?["liste"], .array(list), "\(asStr(f["name"]))")
            XCTAssertEqual(e?["wirksam"], .object(["nummer": .int(Int64(Monitors.number(mons, chosen.index))),
                                                   "gefunden": .bool(chosen.found)]), "\(asStr(f["name"]))")
        }
        let names = Set(cases.map { asStr($0["name"]) })
        XCTAssertTrue(["zweiter_links_gewaehlt", "zweiter_rechts_gewaehlt", "zweiter_oben_gewaehlt", "gespeicherter_fehlt",
                       "gleiche_monitore_unterscheidbar"].allSatisfy(names.contains))
    }

    func testUnplugAndReplug() {
        let cases = section(Self.doc, "abstecken", atLeast: 2)
        for f in cases {
            let stored = asStr(f["gespeichert"])
            var found: [Bool] = []
            for step in section(f, "schritte", atLeast: 3) {
                let mons = monitors(step["bildschirme"])
                let chosen = Monitors.choose(mons, stored: stored)
                let e = step["ergebnis"]
                XCTAssertEqual(chosen.map { Monitors.number(mons, $0.index) }, int(e?["bildschirm"]), "\(asStr(f["name"]))")
                XCTAssertEqual(chosen?.found, bool(e?["gefunden"]), "\(asStr(f["name"]))")
                XCTAssertEqual(stored, asStr(e?["gespeichert_danach"]))   // die Einstellung bleibt, wie sie war
                found.append(chosen?.found ?? false)
            }
            XCTAssertEqual(found, [true, false, true], "\(asStr(f["name"]))")   // angesteckt, abgesteckt, wieder angesteckt
        }
    }

    func testWindowBelongsToTheScreenOfItsCenter() {
        let cases = section(Self.doc, "zuordnung", atLeast: 5)
        for f in cases {
            let mons = monitors(f["bildschirme"])
            let w = (f["fenster"]?.arrayValue ?? []).map { int($0) }
            let index = Monitors.ofWindow(mons, x: w[0], y: w[1], width: w[2], height: w[3])
            XCTAssertEqual(index.map { Monitors.number(mons, $0) }, int(f["ergebnis"]?["bildschirm"]), "\(asStr(f["name"]))")
        }
        XCTAssertNil(Monitors.ofWindow([], x: 0, y: 0, width: 100, height: 100))
    }

    // ------------------------------------------------------------------ Anordnung

    func testArrangementOnTheChosenScreen() {
        let cases = section(Self.doc, "anordnung", atLeast: 25)
        for f in cases {
            let name = asStr(f["name"])
            let mons = monitors(f["bildschirme"])
            guard let chosen = Monitors.choose(mons, stored: asStr(f["gespeichert"])),
                  let kind = LayoutKind(rawValue: asStr(f["layout"])), let side = LayoutSide(rawValue: asStr(f["seite"]))
            else { XCTFail(name); continue }
            let m = mons[chosen.index]
            let gap = CGFloat(Groesse.scaled(24, percent: m.scale))
            let e = f["ergebnis"]
            XCTAssertEqual([Monitors.number(mons, chosen.index), int(e?["rand"])], [int(e?["bildschirm"]), Int(gap)], name)
            XCTAssertEqual(chosen.found, bool(e?["gefunden"]), name)
            let corners = Arrangement.topLefts(kind, side: side, columns: int(f["spalten"]), sizes: sizes(f["fenster"]),
                                               area: m.workArea, gap: gap)
            if kind == .free {
                XCTAssertEqual(e?["ecken"], JSON.null, name)   // „frei“: nichts zu rechnen
                XCTAssertEqual(corners, [], name)
            } else {
                XCTAssertEqual(corners, (e?["ecken"]?.arrayValue ?? []).map { p in
                    let n = (p.arrayValue ?? []).map { CGFloat(asLong($0)) }
                    return CGPoint(x: n[0], y: n[1])
                }, name)
            }
        }
    }

    /**
     * Dieselben Ecken über die Koordinaten von AppKit: Die Bildschirme kommen als `frame` und `visibleFrame` herein (y nach oben,
     * Hauptbildschirm zuerst am Ursprung), heraus kommen die Ursprünge der Fenster (linke untere Ecke).
     */
    func testAppKitCoordinatesGiveTheSameCorners() {
        var checked = 0
        defer { XCTAssertGreaterThanOrEqual(checked, 20, "zu wenige Fälle in AppKit-Koordinaten geprüft") }
        for f in section(Self.doc, "anordnung", atLeast: 25) {
            let name = asStr(f["name"])
            let given = monitors(f["bildschirme"])
            guard let kind = LayoutKind(rawValue: asStr(f["layout"])), let side = LayoutSide(rawValue: asStr(f["seite"])),
                  given.first?.primary == true, given.first?.x == 0, given.first?.y == 0, kind != .free
            else { continue }   // alle Fälle der Anordnung haben den Hauptbildschirm zuerst am Ursprung
            let top = CGFloat(given[0].height)
            let screens = given.map { m -> (frame: CGRect, visible: CGRect) in
                (CGRect(x: CGFloat(m.x), y: top - CGFloat(m.y + m.height), width: CGFloat(m.width), height: CGFloat(m.height)),
                 CGRect(x: m.workArea.minX, y: top - m.workArea.maxY, width: m.workArea.width, height: m.workArea.height))
            }
            var back = Monitors.list(screens)
            XCTAssertEqual(back.map { [$0.width, $0.height, $0.x, $0.y] }, given.map { [$0.width, $0.height, $0.x, $0.y] }, name)
            XCTAssertEqual(back.map { $0.workArea }, given.map { $0.workArea }, name)
            XCTAssertEqual(back.map { $0.primary }, given.indices.map { $0 == 0 }, name)
            XCTAssertEqual(given[0].appKitWorkArea(mainMaxY: top), screens[0].visible, name)
            for i in back.indices { back[i].scale = given[i].scale }   // der Mac rechnet in Punkten: Maßstab immer 100, die Fälle nicht
            guard let chosen = Monitors.choose(back, stored: asStr(f["gespeichert"])) else { XCTFail(name); continue }
            let gap = CGFloat(Groesse.scaled(24, percent: back[chosen.index].scale))
            let sizes = self.sizes(f["fenster"])
            let origins = Arrangement.windowOrigins(kind, side: side, columns: int(f["spalten"]), sizes: sizes,
                                                    area: back[chosen.index].workArea, mainMaxY: top, gap: gap)
            let expected = zip(f["ergebnis"]?["ecken"]?.arrayValue ?? [], sizes).map { p, size -> CGPoint in
                let n = (p.arrayValue ?? []).map { CGFloat(asLong($0)) }
                return CGPoint(x: n[0], y: top - n[1] - size.height)   // Ecke oben links, y nach unten → Ursprung unten links
            }
            XCTAssertEqual(origins, expected, name)
            checked += 1
        }
    }

    /** Unabhängig vom Erwarteten: Keine zwei Fenster überlappen sich. */
    func testNoTwoWindowsOverlap() {
        for f in section(Self.doc, "anordnung", atLeast: 25) {
            let corners = (f["ergebnis"]?["ecken"]?.arrayValue ?? []).map { p -> CGPoint in
                let n = (p.arrayValue ?? []).map { CGFloat(asLong($0)) }
                return CGPoint(x: n[0], y: n[1])
            }
            let rects = zip(corners, sizes(f["fenster"])).map { CGRect(origin: $0, size: $1) }
            for (i, a) in rects.enumerated() {
                for b in rects[(i + 1)...] { XCTAssertFalse(a.intersects(b), "\(asStr(f["name"])): \(a) \(b)") }
            }
        }
    }
}
