#if canImport(AppKit)
import AppKit
import Network

/** Menüeintrag, der eine Closure ausführt. */
final class ActionItem: NSMenuItem {
    private let run: () -> Void

    init(_ title: String, checked: Bool = false, _ run: @escaping () -> Void) {
        self.run = run
        super.init(title: title, action: #selector(fire), keyEquivalent: "")
        target = self
        state = checked ? .on : .off
    }

    required init(coder: NSCoder) { fatalError("nicht verwendet") }

    @objc private func fire() { run() }
}

private func submenu(_ title: String, _ items: [NSMenuItem]) -> NSMenuItem {
    let item = NSMenuItem(title: title, action: nil, keyEquivalent: "")
    let menu = NSMenu(title: title)
    items.forEach(menu.addItem)
    item.submenu = menu
    return item
}

/**
 * Ein Prozess, ein Symbol in der Menüleiste, ein gemeinsamer Abruf aller Zugänge (außerhalb des
 * Haupt-Threads); danach zeichnen sich alle Widget-Fenster neu.
 */
final class AppController: NSObject, NSApplicationDelegate, NSMenuDelegate, WidgetWindowDelegate {
    static let showNotification = Notification.Name("de.stundenplanwidget.mac.show")

    private let store: Store
    private let board: Board
    private let refresher: Refresher
    private let demo: Bool
    private var windows: [String: WidgetWindow] = [:]
    private var status: NSStatusItem?
    private var timer: Timer?
    private let network = NWPathMonitor()
    private var offline = false
    /** Anordnung, die zuletzt angewendet wurde – beim Wechsel zu „frei“ bleiben die Widgets stehen. */
    private var appliedLayout = LayoutKind.free
    private let autostart = Autostart()
    private lazy var settings: SettingsWindow = {
        let model = SettingsModel(store: store, autostart: autostart, demo: demo)
        model.changed = { [weak self] in self?.redraw(force: true) }
        model.refresh = { [weak self] in self?.refresh(force: true) }
        model.makeDiagnosis = { [refresher] in refresher.diagnose() }
        model.accountSaved = { [weak self] id in
            self?.refresher.reset(id)
            self?.redraw()
            self?.refresh(force: false)
        }
        return SettingsWindow(model: model)
    }()

    init(store: Store, demo: Bool) {
        self.store = store
        self.demo = demo
        board = Board(store: store)
        refresher = Refresher(store: store, patient: true)
        super.init()
        board.isLoading = { [refresher] in refresher.isLoading }
    }

    // ------------------------------------------------------------------ Start

    func applicationDidFinishLaunching(_ notification: Notification) {
        let item = NSStatusBar.system.statusItem(withLength: NSStatusItem.squareLength)
        item.button?.image = NSImage(systemSymbolName: "calendar", accessibilityDescription: Texte.appNameKurz)
        item.button?.toolTip = Texte.appNameKurz
        let menu = NSMenu()
        menu.delegate = self
        item.menu = menu
        status = item
        installMainMenu()
        if !demo {
            do { try autostart.updatePath() } catch { store.errors.log(error) }
        }

        if board.config.widgets.isEmpty { board.add(.timetable) }
        appliedLayout = board.config.layout
        for def in board.config.widgets { open(def) }
        arrangeWindows()

        let t = Timer(timeInterval: 15, repeats: true) { [weak self] _ in self?.tick() }
        RunLoop.main.add(t, forMode: .common)
        timer = t
        observe()
        // erster Start: Einstellungsfenster mit dem ersten Zugang
        if board.config.isComplete { refresh(force: false) }
        else { settings.show(addAccount: board.config.accounts.isEmpty) }
    }

    private func observe() {
        let center = NotificationCenter.default
        center.addObserver(self, selector: #selector(dayChanged), name: .NSCalendarDayChanged, object: nil)
        center.addObserver(self, selector: #selector(screensChanged),
                           name: NSApplication.didChangeScreenParametersNotification, object: nil)
        NSWorkspace.shared.notificationCenter.addObserver(self, selector: #selector(woke),
                                                          name: NSWorkspace.didWakeNotification, object: nil)
        if demo { return }
        DistributedNotificationCenter.default().addObserver(self, selector: #selector(bringToFront),
                                                            name: Self.showNotification, object: nil)
        network.pathUpdateHandler = { [weak self] path in
            DispatchQueue.main.async { self?.network(online: path.status == .satisfied) }
        }
        network.start(queue: DispatchQueue(label: "netz"))
    }

    private func network(online: Bool) {
        if online && offline {
            refresher.wake(onlyFailed: true)
            refresh(force: false)
        }
        offline = !online
    }

    @objc private func dayChanged() { DispatchQueue.main.async { self.tick() } }

    @objc private func woke() {
        refresher.wake()
        tick()
    }

    /**
     * Bildschirme angesteckt, abgesteckt oder anders aufgestellt: Zeile, Spalte und Block ordnen neu an (auf dem gewählten
     * Bildschirm, sonst auf dem Hauptbildschirm – die Einstellung bleibt, wie sie ist); bei „frei“ bleibt jedes Widget, wo es ist,
     * und nur eines, das auf keinem Bildschirm mehr liegt, kommt auf den Hauptbildschirm.
     */
    @objc private func screensChanged() {
        if board.config.layout == .free {
            for def in board.config.widgets { if let w = windows[def.id] { place(w, def) } }
        }
        arrangeWindows()
        settings.model.reloadScreens()
    }

    // ------------------------------------------------------------------ Abruf und Zeichnen

    private func tick() {
        refresh(force: false)
        redraw()
    }

    /** Im Demo-Betrieb nie: kein Netz, kein Schlüsselbund. */
    private func refresh(force: Bool) {
        if demo { return }
        let refresher = self.refresher
        DispatchQueue.global(qos: .utility).async { [weak self] in
            refresher.run(force: force) {
                DispatchQueue.main.async {
                    self?.redraw()
                    self?.settings.model.reload()
                }
            }
        }
    }

    private func redraw(force: Bool = false) {
        var cfg = board.config
        // Von einer Anordnung zu „frei“: die Widgets bleiben, wo sie stehen.
        if cfg.layout == .free && appliedLayout != .free {
            freezePositions()
            cfg = board.config
        }
        appliedLayout = cfg.layout
        let now = DateTime.now
        for def in cfg.widgets {
            guard let w = windows[def.id] else { continue }
            w.apply(def, appearance: cfg.appearance, opacity: cfg.opacity)
            w.show(board.screen(def, now: now), kind: def.widgetKind, width: CGFloat(def.width),
                   height: CGFloat(def.height), scale: def.scale, force: force)
        }
        arrangeWindows()
    }

    /** Die aktuelle Lage aller Fenster als Positionen speichern; die Anordnung steht danach auf „frei“. */
    private func freezePositions() {
        board.freeze(windows.mapValues { CGPoint(x: $0.panel.frame.minX, y: $0.panel.frame.maxY) })
        appliedLayout = .free
    }

    /**
     * Zeile, Spalte oder Block: alle Fenster in der Reihenfolge der Liste setzen. Wird ein Widget höher oder
     * niedriger, rückt der Rest nach. Nicht, solange der Benutzer mit der Maus zieht.
     */
    private func arrangeWindows() {
        let cfg = board.config
        guard cfg.layout != .free, NSEvent.pressedMouseButtons & 1 == 0, let monitor = Monitors.chosen(cfg) else { return }
        let ordered = cfg.widgets.compactMap { windows[$0.id] }
        let origins = Arrangement.windowOrigins(cfg.layout, side: cfg.layoutSide, columns: cfg.layoutColumns,
                                                sizes: ordered.map { $0.panel.frame.size }, area: monitor.workArea,
                                                mainMaxY: Monitors.mainMaxY)
        for (w, origin) in zip(ordered, origins) where w.panel.frame.origin != origin { w.panel.setFrameOrigin(origin) }
    }

    // ------------------------------------------------------------------ Fenster

    private func open(_ def: WidgetDef) {
        let w = WidgetWindow(id: def.id, delegate: self)
        windows[def.id] = w
        let cfg = board.config
        w.apply(def, appearance: cfg.appearance, opacity: cfg.opacity)
        w.show(board.screen(def, now: DateTime.now), kind: def.widgetKind, width: CGFloat(def.width),
               height: CGFloat(def.height), scale: def.scale)
        if cfg.layout == .free { place(w, def) }
        w.panel.orderFrontRegardless()
    }

    private func place(_ w: WidgetWindow, _ def: WidgetDef) {
        // der Bildschirm mit der Menüleiste zuerst
        let screens = NSScreen.screens.map { (frame: $0.frame, visible: $0.visibleFrame) }
        guard let main = Monitors.chosen(board.config)?.appKitWorkArea(mainMaxY: Monitors.mainMaxY) ?? screens.first?.visible else { return }
        let size = w.panel.frame.size
        let topLeft: CGPoint
        if let x = def.x, let y = def.y {
            topLeft = Placement.visible(CGPoint(x: x, y: y), size: size, screens: screens)
        } else {
            let others = windows.values.filter { $0.id != w.id && $0.panel.isVisible }.map { $0.panel.frame }
            topLeft = Placement.freeSpot(size: size, area: main, avoiding: others)
            board.move(w.id, x: Double(topLeft.x), y: Double(topLeft.y))
        }
        w.panel.setFrameOrigin(CGPoint(x: topLeft.x, y: topLeft.y - size.height))
    }

    private func addWidget(_ kind: WidgetKind) {
        open(board.add(kind))
        arrangeWindows()
        settings.model.reload()
    }

    private func removeWidget(_ id: String) {
        board.remove(id)
        windows.removeValue(forKey: id)?.panel.close()
        arrangeWindows()
        settings.model.reload()
    }

    /** Alle Widgets kurz nach vorn holen (zweiter Start). */
    @objc private func bringToFront() {
        for w in windows.values {
            w.panel.level = .floating
            w.panel.orderFrontRegardless()
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + 4) { [weak self] in self?.redraw() }
    }

    private func openWeb(_ account: Account?) {
        if demo { return }
        if let url = board.webUrl(account) { NSWorkspace.shared.open(url) }
    }

    // ------------------------------------------------------------------ Maus

    func widgetClicked(_ id: String, _ target: HitTarget) {
        switch target {
        case .previousKid: board.switchKid(id, -1)
        case .nextKid: board.switchKid(id, 1)
        case .empty:
            if windows[id]?.screen?.action == .refresh { refresh(force: true) }
            else { settings.show(addAccount: board.config.accounts.isEmpty) }
        case .error: settings.show()
        case .header: break
        }
        redraw()
    }

    func widgetDoubleClicked(_ id: String) {
        if let def = board.widget(id) { openWeb(board.currentAccount(def)) }
    }

    func widgetScrolled(_ id: String, _ delta: Int) {
        guard windows[id]?.screen?.canSwitch == true else { return }
        board.switchKid(id, delta)
        redraw()
    }

    func widgetMoved(_ id: String, topLeft: CGPoint) {
        if board.config.layout == .free {
            board.move(id, x: Double(topLeft.x), y: Double(topLeft.y))
        } else {
            // Ziehen in Zeile, Spalte oder Block stellt auf „frei“: das gezogene Widget bleibt, wo es losgelassen
            // wurde (sein Fenster steht schon dort), die anderen bleiben stehen.
            freezePositions()
            settings.model.reload()
        }
    }

    func widgetResized(_ id: String, width: Int) {
        board.resize(id, width: width)
        redraw()
    }

    // ------------------------------------------------------------------ Menüs

    func menuNeedsUpdate(_ menu: NSMenu) {
        menu.removeAllItems()
        globalItems(for: nil).forEach(menu.addItem)
    }

    func widgetMenu(_ id: String) -> NSMenu {
        let menu = NSMenu()
        guard let def = board.widget(id) else { return menu }
        let kids = board.kids()
        if Rules.kidChoiceShown(kids.map { $0.key }) {   // bei genau einem Kind gibt es nichts zu wählen
            let all = (def.widgetKind == .overview || def.widgetKind == .messages) ? Texte.einstKindAlleZusammen : Texte.einstKindAlleKinder
            var children: [NSMenuItem] = [ActionItem(all, checked: def.kid == WidgetSpec.all) { [weak self] in
                self?.choose(id, WidgetSpec.all)
            }, .separator()]
            children += kids.map { kid in
                let name = kid.name + (kid.data.child.className.isEmpty ? "" : " (\(kid.data.child.className))")
                return ActionItem(name, checked: def.kid == kid.key) { [weak self] in self?.choose(id, kid.key) }
            }
            if kids.isEmpty { children.append(NSMenuItem(title: Texte.einstKinderKeine, action: nil, keyEquivalent: "")) }
            menu.addItem(submenu(Texte.einstKind, children))
        }
        if def.widgetKind == .timetable || def.widgetKind == .combined {
            menu.addItem(ActionItem(Texte.einstKompakt, checked: def.compact) { [weak self] in
                self?.board.toggleCompact(id)
                self?.redraw()
            })
        }
        if def.widgetKind == .homework || def.widgetKind == .combined {
            menu.addItem(ActionItem(Texte.einstUeberfaellige, checked: def.overdue) { [weak self] in
                self?.board.toggleOverdue(id)
                self?.redraw()
            })
        }
        if def.widgetKind == .absences || def.widgetKind == .combined {
            menu.addItem(hideMenu(Texte.einstEntschuldigteAusblenden, def.hideExcused) { [weak self] days in
                self?.board.setHideExcused(id, days)
                self?.redraw()
            })
        }
        if def.widgetKind == .messages || def.widgetKind == .combined {
            menu.addItem(hideMenu(Texte.einstGeleseneAusblenden, def.hideRead) { [weak self] days in
                self?.board.setHideRead(id, days)
                self?.redraw()
            })
        }
        if def.widgetKind == .combined {
            // abhakbar: welche Bereiche das Widget zeigt (mindestens einer)
            let shown = WidgetSpec(sections: def.sections).shownSections
            menu.addItem(submenu(Texte.einstBereiche, Rules.sections.map { section in
                ActionItem(Rules.sectionTitles[section] ?? section, checked: shown.contains(section)) { [weak self] in
                    self?.board.toggleSection(id, section)
                    self?.redraw()
                }
            }))
        }
        menu.addItem(ActionItem(Texte.menueImmerImVordergrund, checked: def.topMost) { [weak self] in
            self?.board.toggleTopMost(id)
            self?.redraw()
        })
        menu.addItem(ActionItem(Texte.menueGroesser) { [weak self] in
            self?.board.biggerScale(id)
            self?.redraw()
        })
        menu.addItem(ActionItem(Texte.menueKleiner) { [weak self] in
            self?.board.smallerScale(id)
            self?.redraw()
        })
        menu.addItem(ActionItem(Texte.menueGroesse100, checked: def.scale == Groesse.standard) { [weak self] in
            self?.board.resetScale(id)
            self?.redraw()
        })
        menu.addItem(ActionItem(Texte.einstWidgetEntfernen) { [weak self] in self?.removeWidget(id) })
        menu.addItem(.separator())
        globalItems(for: def).forEach(menu.addItem)
        return menu
    }

    /** Untermenü „… ausblenden“: nach 3, 7 oder 14 Tagen oder nie, die geltende Wahl abgehakt. */
    private func hideMenu(_ title: String, _ current: Int, _ pick: @escaping (Int) -> Void) -> NSMenuItem {
        submenu(title, Rules.hideChoices.map { days in
            ActionItem(days > 0 ? Texte.einstAusblendenNach(days) : Texte.einstAusblendenNie, checked: days == current) { pick(days) }
        })
    }

    private func choose(_ id: String, _ kid: String) {
        board.setKid(id, kid)
        redraw()
    }

    /** Gemeinsame Einträge für das Symbol in der Menüleiste und das Kontextmenü der Widgets. */
    private func globalItems(for widget: WidgetDef?) -> [NSMenuItem] {
        var items: [NSMenuItem] = [
            submenu(Texte.menueWidgetHinzufuegen, WidgetKind.allCases.map { kind in
                ActionItem(kind == .combined ? Texte.widgetSammel : kind.title) { [weak self] in self?.addWidget(kind) }
            }),
            ActionItem(Texte.menueEinstellungen) { [weak self] in self?.settings.show() },
            ActionItem(Texte.einstJetztAktualisieren) { [weak self] in self?.refresh(force: true) },
        ]
        if let def = widget, board.webUrl(board.currentAccount(def)) != nil {
            items.append(ActionItem(Texte.menueWebuntisOeffnen) { [weak self] in
                self?.openWeb(self?.board.currentAccount(def))
            })
        }
        if !demo {
            let on = autostart.isEnabled
            items.append(ActionItem(Texte.einstAutostart, checked: on) { [weak self] in
                self?.settings.model.setStartsAtLogin(!on)
                if let problem = self?.settings.model.problem, !problem.isEmpty { self?.settings.show() }
            })
        }
        items.append(.separator())
        items.append(ActionItem(Texte.menueBeenden) { NSApp.terminate(nil) })
        return items
    }
}
#endif
