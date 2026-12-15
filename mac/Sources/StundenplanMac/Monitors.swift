import Foundation

/*
 * Bildschirme: beschreiben, wählen, Arbeitsbereich – ohne AppKit, damit die Regeln unter Linux im Docker getestet werden können.
 * Vorlage: linux/bildschirm.py; Regeln in docs/DESIGN.md, „Größe und Bildschirme“, Fälle in gemeinsam/faelle/anordnung.json
 * (Abschnitte bildschirme, anordnung, abstecken).
 *
 * Koordinaten wie in den Fällen: Punkte, y wächst nach unten, Ursprung oben links am Hauptbildschirm. AppKit zählt y nach oben
 * (Ursprung unten links); `Monitors.list` und `Monitors.appKitY` rechnen um.
 */

/** Ein Bildschirm: Größe und Lage in Punkten, dazu der Arbeitsbereich (ohne Menüleiste und Dock). */
struct Monitor: Equatable {
    var width: Int
    var height: Int
    /** Lage der linken oberen Ecke, y nach unten. */
    var x: Int
    var y: Int
    /** Der Hauptbildschirm (am Mac der mit der Menüleiste). */
    var primary = false
    /** Maßstab in Prozent. Der Mac rechnet in Punkten und kennt keinen: immer 100 (siehe DESIGN.md). */
    var scale = 100
    /** Arbeitsbereich, y nach unten. */
    var workArea: CGRect

    /** Der Arbeitsbereich in AppKit-Koordinaten (y nach oben), `mainMaxY` = Oberkante des Hauptbildschirms. */
    func appKitWorkArea(mainMaxY: CGFloat) -> CGRect {
        CGRect(x: workArea.minX, y: Monitors.appKitY(workArea.maxY, mainMaxY: mainMaxY), width: workArea.width, height: workArea.height)
    }
}

/** Ein Eintrag der Auswahl „Bildschirm“ im Reiter Anordnung. */
struct ScreenChoice: Equatable {
    /** Gespeicherter Schlüssel; leer = Hauptbildschirm. */
    let key: String
    let number: Int
    let text: String
}

enum Monitors {
    /** Lage zum Hauptbildschirm; die Werte sind die Kennungen der gemeinsamen Fälle (die Texte stehen in `sideText`). */
    enum Side: String {
        case left = "links"   // kennung
        case right = "rechts"   // kennung
        case above = "oben"   // kennung
        case below = "unten"   // kennung
    }

    /** Spiegelt y an der Oberkante des Hauptbildschirms; hin und zurück dieselbe Rechnung. */
    static func appKitY(_ y: CGFloat, mainMaxY: CGFloat) -> CGFloat { mainMaxY - y }

    /**
     * Die Bildschirme aus den Rechtecken von AppKit (`NSScreen.frame` und `visibleFrame`, der Hauptbildschirm zuerst) in
     * Koordinaten mit y nach unten.
     */
    static func list(_ screens: [(frame: CGRect, visible: CGRect)]) -> [Monitor] {
        guard let main = screens.first else { return [] }
        let top = main.frame.maxY
        return screens.enumerated().map { i, s in
            Monitor(width: Int(s.frame.width.rounded()), height: Int(s.frame.height.rounded()),
                    x: Int((s.frame.minX - main.frame.minX).rounded()), y: Int(appKitY(s.frame.maxY, mainMaxY: top).rounded()),
                    primary: i == 0, scale: 100,
                    workArea: CGRect(x: s.visible.minX - main.frame.minX, y: appKitY(s.visible.maxY, mainMaxY: top),
                                     width: s.visible.width, height: s.visible.height))
        }
    }

    /** Index des Hauptbildschirms: der als primär gemeldete, sonst der erste. */
    static func mainIndex(_ mons: [Monitor]) -> Int? {
        mons.firstIndex { $0.primary } ?? (mons.isEmpty ? nil : 0)
    }

    /** Indizes in der Reihenfolge der Plätze „Bildschirm 1“, „Bildschirm 2“ …: der Hauptbildschirm zuerst, die übrigen wie in der Liste. */
    static func ordered(_ mons: [Monitor]) -> [Int] {
        guard let main = mainIndex(mons) else { return [] }
        return [main] + mons.indices.filter { $0 != main }
    }

    /** Der Bildschirm, auf dem der Mittelpunkt eines Fensters (linke obere Ecke x, y, y nach unten) liegt; nil, wenn auf keinem. */
    static func containing(_ mons: [Monitor], x: Int, y: Int, width: Int, height: Int) -> Int? {
        let cx = x + width / 2, cy = y + height / 2
        return ordered(mons).first { i in
            let m = mons[i]
            return m.x <= cx && cx < m.x + m.width && m.y <= cy && cy < m.y + m.height
        }
    }

    /**
     * Der Bildschirm, zu dem ein Fenster gehört: der, auf dem sein Mittelpunkt liegt, sonst der Hauptbildschirm (bei „Frei“
     * bleibt jedes Widget, wo es ist; steht es auf keinem Bildschirm, gilt der Hauptbildschirm). Vorlage: `bildschirm.of_window`.
     */
    static func ofWindow(_ mons: [Monitor], x: Int, y: Int, width: Int, height: Int) -> Int? {
        containing(mons, x: x, y: y, width: width, height: height) ?? mainIndex(mons)
    }

    /** Nummer des Bildschirms mit diesem Index (Hauptbildschirm: 1). */
    static func number(_ mons: [Monitor], _ index: Int) -> Int { (ordered(mons).firstIndex(of: index) ?? 0) + 1 }

    /** Schlüssel zum Speichern: Auflösung und Lage zum Hauptbildschirm („2560x1440+1920+0“, „1920x1080-1920+0“). */
    static func key(_ m: Monitor, main: Monitor) -> String {
        func signed(_ n: Int) -> String { n < 0 ? "-\(-n)" : "+\(n)" }
        return "\(m.width)x\(m.height)\(signed(m.x - main.x))\(signed(m.y - main.y))"
    }

    /** Lage zum Hauptbildschirm nach dem Versatz der Mitten; bei gleichem Versatz waagrecht. */
    static func side(_ m: Monitor, main: Monitor) -> Side {
        let dx = (m.x * 2 + m.width) - (main.x * 2 + main.width)
        let dy = (m.y * 2 + m.height) - (main.y * 2 + main.height)
        if Swift.abs(dx) >= Swift.abs(dy) { return dx > 0 ? .right : .left }
        return dy > 0 ? .below : .above
    }

    static func sideText(_ side: Side) -> String {
        switch side {
        case .left: return Texte.bildschirmLageLinks
        case .right: return Texte.bildschirmLageRechts
        case .above: return Texte.bildschirmLageOben
        case .below: return Texte.bildschirmLageUnten
        }
    }

    /** „Bildschirm 2 · 2560 × 1440 · rechts vom Hauptbildschirm“. */
    static func describe(_ mons: [Monitor], _ index: Int) -> String {
        guard let main = mainIndex(mons) else { return "" }
        let m = mons[index]
        return Texte.einstBildschirmZeile(number(mons, index), m.width, m.height, sideText(side(m, main: mons[main])))
    }

    /**
     * Der Bildschirm, auf dem angeordnet wird, und ob der gespeicherte gefunden wurde. Leer, nicht (mehr) da oder unbekannt: der
     * Hauptbildschirm (`found` nur dann false, wenn ein Schlüssel gespeichert war und fehlt). Die Einstellung bleibt unberührt:
     * kommt der Bildschirm wieder, gilt er wieder.
     */
    static func choose(_ mons: [Monitor], stored: String) -> (index: Int, found: Bool)? {
        guard let main = mainIndex(mons) else { return nil }
        if stored.isEmpty { return (main, true) }
        for i in mons.indices where i != main && key(mons[i], main: mons[main]) == stored { return (i, true) }
        return (main, false)
    }

    /**
     * Die wählbaren Bildschirme – der Hauptbildschirm, dann jeder weitere –, und ob der gespeicherte nicht angeschlossen ist. Er
     * bleibt dann als Auswahl stehen (es gilt der Hauptbildschirm, bis er wieder da ist); `storedNumber` ist die Nummer, unter der
     * er einmal gespeichert wurde (0 = unbekannt: die nächste freie).
     */
    static func choices(_ mons: [Monitor], stored: String, storedNumber: Int) -> (choices: [ScreenChoice], missing: Bool) {
        var result = [ScreenChoice(key: "", number: 0, text: Texte.einstBildschirmHaupt)]
        if let main = mainIndex(mons) {
            for i in ordered(mons).dropFirst() {
                result.append(ScreenChoice(key: key(mons[i], main: mons[main]), number: number(mons, i), text: describe(mons, i)))
            }
        }
        let missing = !stored.isEmpty && !result.contains { $0.key == stored }
        if missing {
            let n = storedNumber > 0 ? storedNumber : result.count + 1
            result.append(ScreenChoice(key: stored, number: n, text: Texte.einstBildschirmFehlt(n)))
        }
        return (result, missing)
    }
}
