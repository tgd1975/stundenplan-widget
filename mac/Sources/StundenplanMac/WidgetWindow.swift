#if canImport(AppKit)
import AppKit
import SwiftUI

/** Was ein Widget-Fenster von der App braucht. */
protocol WidgetWindowDelegate: AnyObject {
    func widgetClicked(_ id: String, _ target: HitTarget)
    func widgetDoubleClicked(_ id: String)
    func widgetScrolled(_ id: String, _ delta: Int)
    func widgetMoved(_ id: String, topLeft: CGPoint)
    func widgetResized(_ id: String, width: Int)
    func widgetMenu(_ id: String) -> NSMenu
}

/** Randloses Fenster je Widget: hinter allen Fenstern über den Schreibtisch-Symbolen oder ganz vorn. */
final class WidgetPanel: NSPanel {
    static let desktopLevel = NSWindow.Level(rawValue: Int(CGWindowLevelForKey(.desktopIconWindow)) + 1)

    init() {
        super.init(contentRect: CGRect(x: 0, y: 0, width: 300, height: 120),
                   styleMask: [.borderless, .nonactivatingPanel], backing: .buffered, defer: false)
        isOpaque = false
        backgroundColor = .clear
        hasShadow = true
        hidesOnDeactivate = false
        isReleasedWhenClosed = false
        collectionBehavior = [.canJoinAllSpaces, .stationary, .ignoresCycle]
        level = WidgetPanel.desktopLevel
    }

    override var canBecomeKey: Bool { false }
    override var canBecomeMain: Bool { false }

    /** Die Lage bestimmt allein Placement – AppKit soll nicht unter die Menüleiste zurechtrücken. */
    override func constrainFrameRect(_ frameRect: NSRect, to screen: NSScreen?) -> NSRect { frameRect }
}

/** Inhalt eines Widget-Fensters: SwiftUI zeichnet, die Maus wird hier ausgewertet. */
final class WidgetContentView: NSView {
    private static let edge: CGFloat = 8

    let id: String
    weak var delegate: WidgetWindowDelegate?
    var hosting: NSHostingView<ScaledWidget>?
    /** Die Stellen zum Anklicken in Standardmaßen, wie SwiftUI sie meldet; `hitFactor` bringt sie auf die Punkte des Fensters. */
    var rawHitAreas: [HitArea] = []
    var hitFactor = (x: CGFloat(1), y: CGFloat(1))
    var hitAreas: [HitArea] {
        rawHitAreas.map { HitArea(target: $0.target, frame: $0.frame.applying(CGAffineTransform(scaleX: hitFactor.x, y: hitFactor.y))) }
    }
    /** Größe des Widgets in Prozent: Das Fenster ist so viel größer als die Breite, die der Rand zieht. */
    var scale = Groesse.standard

    private var pressed: HitArea?
    private var dragStart = CGPoint.zero
    private var frameStart = CGRect.zero
    private var dragging = false, resizing = false, moved = false
    private var scrolled: CGFloat = 0

    init(id: String) {
        self.id = id
        super.init(frame: .zero)
    }

    required init?(coder: NSCoder) { fatalError("nicht verwendet") }

    override func hitTest(_ point: NSPoint) -> NSView? { frame.contains(point) ? self : nil }
    override func acceptsFirstMouse(for event: NSEvent?) -> Bool { true }

    /** Mausposition mit Ursprung oben links, wie die Rechtecke aus SwiftUI. */
    private func location(_ event: NSEvent) -> CGPoint {
        CGPoint(x: event.locationInWindow.x, y: bounds.height - event.locationInWindow.y)
    }

    private func area(at p: CGPoint) -> HitArea? { hitAreas.last { $0.target != .header && $0.frame.contains(p) } }
    private func atRightEdge(_ p: CGPoint) -> Bool { p.x >= bounds.width - Self.edge }

    override func mouseDown(with event: NSEvent) {
        let p = location(event)
        pressed = area(at: p)
        dragging = false
        resizing = false
        moved = false
        if pressed != nil { return }
        if event.clickCount == 2 && !atRightEdge(p) {
            delegate?.widgetDoubleClicked(id)
            return
        }
        guard let window else { return }
        dragStart = NSEvent.mouseLocation
        frameStart = window.frame
        resizing = atRightEdge(p)
        dragging = !resizing
    }

    override func mouseDragged(with event: NSEvent) {
        guard let window, dragging || resizing else { return }
        let now = NSEvent.mouseLocation
        let dx = now.x - dragStart.x, dy = now.y - dragStart.y
        if !moved && abs(dx) + abs(dy) < 3 { return }
        moved = true
        if resizing {
            // gespeichert wird die Breite in Standardmaßen, das Fenster ist um die Größe breiter
            delegate?.widgetResized(id, width: Config.clampWidth(Int(((frameStart.width + dx) * 100 / CGFloat(scale)).rounded())))
        } else {
            window.setFrameOrigin(CGPoint(x: frameStart.minX + dx, y: frameStart.minY + dy))
        }
    }

    override func mouseUp(with event: NSEvent) {
        if let a = pressed {
            if a.frame.contains(location(event)) { delegate?.widgetClicked(id, a.target) }
        } else if dragging, moved, let window {
            delegate?.widgetMoved(id, topLeft: CGPoint(x: window.frame.minX, y: window.frame.maxY))
        }
        pressed = nil
        dragging = false
        resizing = false
    }

    override func scrollWheel(with event: NSEvent) {
        let p = location(event)
        guard hitAreas.contains(where: { $0.target == .header && $0.frame.contains(p) }), event.momentumPhase.isEmpty else { return }
        // Mausrad: ein Raster = ein Kind; Trackpad: je 30 Punkte
        scrolled += event.hasPreciseScrollingDeltas ? event.scrollingDeltaY / 30 : event.scrollingDeltaY.signum()
        if abs(scrolled) >= 1 {
            delegate?.widgetScrolled(id, scrolled > 0 ? -1 : 1)
            scrolled = 0
        }
    }

    /** Rechtsklick und Ctrl-Klick. */
    override func menu(for event: NSEvent) -> NSMenu? { delegate?.widgetMenu(id) }

    override func updateTrackingAreas() {
        super.updateTrackingAreas()
        trackingAreas.forEach(removeTrackingArea)
        addTrackingArea(NSTrackingArea(rect: .zero, options: [.mouseMoved, .mouseEnteredAndExited, .activeAlways, .inVisibleRect],
                                       owner: self))
    }

    override func mouseMoved(with event: NSEvent) {
        let p = location(event)
        if area(at: p) != nil { NSCursor.pointingHand.set() }
        else if atRightEdge(p) { NSCursor.resizeLeftRight.set() }
        else { NSCursor.arrow.set() }
    }

    override func mouseExited(with event: NSEvent) { NSCursor.arrow.set() }
}

private extension CGFloat {
    func signum() -> CGFloat { self > 0 ? 1 : self < 0 ? -1 : 0 }
}

/** Ein Widget-Fenster samt Inhalt. */
final class WidgetWindow {
    let panel = WidgetPanel()
    let content: WidgetContentView
    private(set) var screen: Screen?
    private var width: CGFloat = 0
    private var height: CGFloat = 0
    private var scale = Groesse.standard

    init(id: String, delegate: WidgetWindowDelegate) {
        content = WidgetContentView(id: id)
        content.delegate = delegate
        panel.contentView = content
    }

    var id: String { content.id }

    /**
     * Neu zeichnen, wenn sich Inhalt, Breite, Höhe oder Größe geändert haben; die linke obere Ecke bleibt.
     * `width` und `height` sind Standardmaße, das Fenster ist um `scale` Prozent größer.
     * `height` > 0: das Fenster ist genau so hoch, was nicht hineinpasst, wird als ganze Einträge gekürzt.
     */
    func show(_ screen: Screen, kind: WidgetKind, width: CGFloat, height fixed: CGFloat = 0, scale: Int = Groesse.standard,
              force: Bool = false) {
        if !force && screen == self.screen && width == self.width && fixed == self.height && scale == self.scale { return }
        self.screen = screen
        self.width = width
        self.height = fixed
        self.scale = scale
        content.scale = scale
        let shown = fixed > 0 ? WidgetFit.rowsThatFit(screen, kind: kind, width: width, limit: fixed) : nil
        // erst messen, wie hoch der Inhalt in Standardmaßen ist, dann die Fenstergröße rechnen
        let measured = WidgetView(screen: screen, kind: kind, width: width, height: fixed > 0 ? fixed : nil, shownRows: shown)
        let base = fixed > 0 ? fixed : WidgetFit.height(of: measured)
        let window = Groesse.windowSize(width: Int(width.rounded()), baseHeight: base, fixedHeight: fixed > 0, scale: scale)
        let view = WidgetView(screen: screen, kind: kind, width: width, height: fixed > 0 ? fixed : nil,
                              shownRows: shown) { [weak content] areas in
            content?.rawHitAreas = areas   // in Standardmaßen; der Faktor wird beim Treffen angewendet (er ändert sich mit der Größe allein)
        }
        content.hitFactor = (window.x, window.y)
        let root = ScaledWidget(content: view, scale: scale, baseHeight: base, fixedHeight: fixed > 0)
        let hosting: NSHostingView<ScaledWidget>
        if let existing = content.hosting {
            existing.rootView = root
            hosting = existing
        } else {
            hosting = NSHostingView(rootView: root)
            content.hosting = hosting
            content.addSubview(hosting)
        }
        let topLeft = CGPoint(x: panel.frame.minX, y: panel.frame.maxY)
        panel.setFrame(CGRect(x: topLeft.x, y: topLeft.y - window.size.height, width: window.size.width, height: window.size.height),
                       display: true)
        hosting.frame = CGRect(x: 0, y: 0, width: window.size.width, height: window.size.height)
        panel.invalidateShadow()
    }

    func apply(_ def: WidgetDef, appearance: String, opacity: Int) {
        panel.level = def.topMost ? .floating : WidgetPanel.desktopLevel
        panel.appearance = WidgetWindow.appearance(appearance)    // nil = wie macOS, folgt sofort
        panel.alphaValue = CGFloat(opacity) / 100
    }

    static func appearance(_ name: String) -> NSAppearance? {
        switch name {
        case "dark": return NSAppearance(named: .darkAqua)
        case "light": return NSAppearance(named: .aqua)
        default: return nil
        }
    }
}
#endif
