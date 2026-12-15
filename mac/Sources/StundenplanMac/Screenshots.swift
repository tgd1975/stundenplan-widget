#if canImport(AppKit)
import AppKit
import SwiftUI

/**
 * --bildschirmfotos <ordner>: alle neun Arten (auch „Nächste Stunde“ zu mehreren Tageszeiten), Sammel als Liste (kompakt), „Jahreszeiten & Feste“ und die Zustände ohne Daten
 * hell und dunkel in PNG-Dateien zeichnen: die Widgets ohne Fenster, die Einstellungen aus einem echten Fenster auf dem Bildschirm
 * (nur dort zeichnet sich die Reiterleiste im dunklen Aussehen richtig, siehe `windowPng`).
 */
enum Screenshots {
    /** Fester Zeitpunkt (Montagvormittag), damit die Bilder vergleichbar bleiben. */
    static let now = DateTime(2026, 12, 7, 9, 50)

    static func write(to dir: URL) throws {
        try FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        let accounts = Demo.accounts(now)
        let seasonal = Look(theme: ThemeSettings(theme: "saisonal", festival: "weihnachten"),
                            birthdays: ["demo:1235": "7.12.2015"])
        for (look, appearance) in [("light", NSAppearance.Name.aqua), ("dark", NSAppearance.Name.darkAqua)] {
            func shot(_ name: String, _ kind: WidgetKind, _ views: [AccountView], index: Int = 0,
                      sections: [String] = [], theme: Look = Look(),
                      compact: Bool = false, overdue: Bool = false, at time: DateTime? = nil,
                      width: Int = Config.standardWidth) throws {
                let screen = Present.screen(kind, views, [:], Display(),
                                            WidgetSpec(index: index, sections: sections,
                                                       compact: compact, overdue: overdue), time ?? now,
                                            look: theme)
                try png(WidgetView(screen: screen, kind: kind, width: CGFloat(width)), appearance,
                        dir.appendingPathComponent("\(name)-\(look).png"))
            }
            for (i, kind) in WidgetKind.allCases.enumerated() {
                try shot("\(i + 1)-\(kind.key)", kind, accounts)
            }
            // Nächste Stunde über den Tag: in einer Stunde (mit Raumwechsel), vor der Schule, nach Schluss, am Wochenende, mit Fest
            try shot("9-naechste-stunde-jetzt", .next, accounts, at: DateTime(2026, 12, 7, 10, 40))
            try shot("9-naechste-stunde-vor-der-schule", .next, accounts, at: DateTime(2026, 12, 7, 6, 30))
            try shot("9-naechste-stunde-schluss", .next, accounts, at: DateTime(2026, 12, 7, 16, 0))
            try shot("9-naechste-stunde-wochenende", .next, accounts, at: DateTime(2026, 12, 12, 10, 0))
            try shot("9-naechste-stunde-feste", .next, accounts, theme: seasonal)
            try shot("9-sammel-liste", .combined, accounts, sections: ["timetable", "homework", "exams"], compact: true)
            try shot("9-stundenplan-kompakt", .timetable, accounts, compact: true)
            try shot("9-hausuebungen-ueberfaellig", .homework, accounts, overdue: true)
            try shot("10-feste-stundenplan", .timetable, accounts, theme: Look(theme: seasonal.theme))
            try shot("11-feste-geburtstag", .combined, accounts, index: 1, sections: ["exams"], theme: seasonal)
            // Der längste Titel neben Datum und Schmuckbild, auch im schmalsten Widget: Das Datum bleibt ganz
            for w in [Config.standardWidth, Config.minWidth] {
                try shot("10-feste-klassenbuch-\(w)", .classreg, accounts, theme: Look(theme: seasonal.theme), width: w)
            }
            for t in Feste.colorThemes {
                try shot("11-vorlage-\(t.key)", .timetable, accounts, theme: Look(theme: ThemeSettings(theme: t.key)))
            }
            try shot("12-ohne-zugang", .timetable, [])
            var broken = accounts[0].data
            broken.error = Texte.fehlerKeineVerbindungOhneGrund("demo.invalid")
            try shot("13-fehler", .homework, [AccountView(id: "demo", user: "eltern", data: broken)])
            // Größe: derselbe Stundenplan bei 80, 100 und 130 % (Fenstergröße einmal gerundet, Inhalt als Ganzes skaliert)
            for percent in [80, 100, 130] {
                let screen = Present.screen(.timetable, accounts, [:], Display(), WidgetSpec(), now, look: Look())
                let view = WidgetView(screen: screen, kind: .timetable, width: CGFloat(Config.standardWidth))
                try png(ScaledWidget(content: view, scale: percent), appearance,
                        dir.appendingPathComponent("17-groesse-\(percent)-\(look).png"))
            }
            try settings(dir, look, appearance)
        }
    }

    /** Einstellungsfenster, neuer Zugang und Kind – mit eigenem Ordner und ohne Autostart-Eintrag. */
    private static func settings(_ dir: URL, _ look: String, _ appearance: NSAppearance.Name) throws {
        let store = try DemoMode.store(now)
        defer { try? FileManager.default.removeItem(at: store.dir) }
        try store.updateConfig { c in
            c.theme = ThemeSettings(theme: "saisonal", festival: "ramadan")
            c.birthdays = ["demo:1235": "7.12.2015"]
        }
        let model = SettingsModel(store: store, autostart: Autostart(directory: store.dir), demo: true)
        let background = Color(nsColor: .windowBackgroundColor)
        // jeder Reiter, so breit wie das Fenster; die Höhe so, dass der Reiter ganz zu sehen ist (das Fenster rollt)
        let heights: [(SettingsTab, String, CGFloat)] = [(.accounts, "zugaenge", 400), (.widgets, "widgets", 900),
                                                         (.arrangement, "anordnung", 320), (.appearance, "darstellung", 620),
                                                         (.general, "allgemein", 1100)]
        for (tab, name, height) in heights {
            try windowPng(SettingsView(model: model, tab: tab).frame(width: 540, height: height).background(background), appearance,
                          dir.appendingPathComponent("14-einstellungen-\(name)-\(look).png"))
        }
        var form = AccountForm()
        form.server = Texte.einstServerPlatzhalter
        form.school = "gym-musterstadt"
        form.user = "eltern"
        try png(AccountEditor(model: model, form: form, message: AccountForm.summary(Demo.accounts(now)[0].data))
            .frame(width: 500, height: 600).background(background), appearance,
                dir.appendingPathComponent("15-zugang-\(look).png"))
        try png(KidEditor(model: model, key: "demo:1235", original: "Mia Muster").background(background), appearance,
                dir.appendingPathComponent("16-kind-\(look).png"))
    }

    /** Ein Fenster ohne Rahmen, das aktiv werden darf (ein rahmenloses NSWindow darf es sonst nicht). */
    private final class CaptureWindow: NSWindow {
        override var canBecomeKey: Bool { true }
        override var canBecomeMain: Bool { true }
    }

    /**
     * NSHostingView → PNG aus einem echten Fenster auf dem Bildschirm, aufgenommen mit `screencapture -l` (nur das Fenster, so groß
     * wie sein Inhalt, auch höher als der Bildschirm), also so, wie die App es zeichnet. `cacheDisplay` kann das nicht: Die Reiterleiste
     * (NSTabView, am Mac mit Segmenten) setzt sich im dunklen Aussehen aus Schichten mit Mischmodus zusammen, die `cacheDisplay` nicht
     * mitrechnet; die Leiste kam weiß und ohne Beschriftung heraus (TD-109). Die Auflösung ist die des Bildschirms (auf dem Runner
     * einfach, auf einem Mac mit Retina-Bildschirm doppelt).
     */
    static func windowPng<V: View>(_ view: V, _ appearance: NSAppearance.Name, _ url: URL) throws {
        let hosting = NSHostingView(rootView: view)
        let window = CaptureWindow(contentRect: CGRect(x: 0, y: 0, width: 100, height: 100), styleMask: [.borderless],
                                   backing: .buffered, defer: false)
        window.isReleasedWhenClosed = false
        let target = NSAppearance(named: appearance)!
        let previous = NSApplication.shared.appearance
        NSApplication.shared.appearance = target     // Fenster und Anwendung im selben Aussehen, wie es das System setzt
        defer { NSApplication.shared.appearance = previous }
        window.appearance = target
        window.isOpaque = true
        window.backgroundColor = .windowBackgroundColor
        window.contentView = hosting
        window.setContentSize(hosting.fittingSize)
        window.setFrameOrigin(NSPoint(x: 0, y: 0))
        NSApp.activate(ignoringOtherApps: true)
        window.makeKeyAndOrderFront(nil)
        hosting.layoutSubtreeIfNeeded()
        RunLoop.current.run(until: Date().addingTimeInterval(1.5))
        defer { window.close() }
        try? FileManager.default.removeItem(at: url)
        let capture = Process()
        capture.executableURL = URL(fileURLWithPath: "/usr/sbin/screencapture")
        capture.arguments = ["-x", "-o", "-l", String(window.windowNumber), url.path]
        try capture.run()
        capture.waitUntilExit()
        guard capture.terminationStatus == 0,
              let size = try? url.resourceValues(forKeys: [.fileSizeKey]).fileSize, size > 0
        else { throw CocoaError(.fileWriteUnknown) }
    }

    /** NSHostingView → Bitmap, doppelte Auflösung, ohne Fenster auf dem Bildschirm. */
    static func png<V: View>(_ view: V, _ appearance: NSAppearance.Name, _ url: URL) throws {
        let hosting = NSHostingView(rootView: view)
        let window = NSWindow(contentRect: CGRect(x: 0, y: 0, width: 100, height: 100), styleMask: [.borderless],
                              backing: .buffered, defer: false)
        window.isReleasedWhenClosed = false
        window.appearance = NSAppearance(named: appearance)
        window.isOpaque = false
        window.backgroundColor = .clear
        window.contentView = hosting
        let size = hosting.fittingSize
        window.setContentSize(size)
        hosting.layoutSubtreeIfNeeded()
        RunLoop.current.run(until: Date().addingTimeInterval(0.2))
        guard let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: Int(size.width) * 2, pixelsHigh: Int(size.height) * 2,
                                         bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
                                         colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)
        else { throw CocoaError(.fileWriteUnknown) }
        rep.size = size
        // die Steuerelemente zeichnen sich sonst im Aussehen der App statt im Aussehen des Fensters
        let target = NSAppearance(named: appearance)!
        let previous = NSApplication.shared.appearance
        NSApplication.shared.appearance = target
        hosting.appearance = target
        target.performAsCurrentDrawingAppearance {
            hosting.cacheDisplay(in: hosting.bounds, to: rep)
        }
        NSApplication.shared.appearance = previous
        guard let data = rep.representation(using: .png, properties: [:]) else { throw CocoaError(.fileWriteUnknown) }
        try data.write(to: url)
        window.close()
    }
}
#endif
