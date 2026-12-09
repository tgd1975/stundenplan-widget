import Foundation

/**
 * Die Widget-Fenster ohne Oberfläche: was ein Widget zeigt und was Klicks und Menüs ändern.
 * Vorlage für das Verhalten: windows/src/App.cs und WidgetForm.cs.
 */
final class Board {
    let store: Store
    var isLoading: () -> Bool = { false }
    /** Beim Wechseln gewähltes Kind je Widget – wie unter Windows nur bis zum Beenden. */
    private var kidIndex: [String: Int] = [:]

    init(store: Store) {
        self.store = store
    }

    var config: Config { store.loadConfig() }

    func widget(_ id: String) -> WidgetDef? { config.widgets.first { $0.id == id } }

    func kids() -> [Kid] {
        let cfg = config
        return Present.allKids(store.views(cfg), cfg.aliases)
    }

    private func spec(_ def: WidgetDef) -> WidgetSpec {
        WidgetSpec(kid: def.kid, index: kidIndex[def.id] ?? 0, section: def.section, tabs: def.tabs, layout: def.layout,
                   compact: def.compact, overdue: def.overdue)
    }

    func screen(_ def: WidgetDef, now: DateTime) -> Screen {
        let cfg = config
        return Present.screen(def.widgetKind, store.views(cfg), cfg.aliases, cfg.display, spec(def), now,
                              loading: isLoading(), look: cfg.look)
    }

    private func update(_ id: String, _ f: (inout WidgetDef) -> Void) {
        do {
            try store.updateConfig { c in
                if let i = c.widgets.firstIndex(where: { $0.id == id }) { f(&c.widgets[i]) }
            }
        } catch {
            store.errors.log(error)
        }
    }

    // ------------------------------------------------------------------ Aktionen

    func switchKid(_ id: String, _ delta: Int) { kidIndex[id, default: 0] += delta }

    func setKid(_ id: String, _ key: String) {
        kidIndex[id] = 0
        update(id) { $0.kid = key; $0.kidPending = false }   // vom Nutzer gewählt: die Regel des ersten Starts gilt nicht mehr
    }

    /** Aktiven Reiter wählen – nur einen der gezeigten. */
    func setSection(_ id: String, _ section: String) {
        update(id) { def in
            if WidgetSpec(section: def.section, tabs: def.tabs).shownTabs.contains(section) { def.section = section }
        }
    }

    /** Darstellung des Sammel-Widgets: "list" oder "tabs". */
    func setLayout(_ id: String, _ layout: String) {
        update(id) { $0.layout = layout == WidgetSpec.tabsLayout ? layout : WidgetSpec.list }
    }

    /** Bereiche des Sammel-Widgets ein- oder ausblenden; mindestens einer bleibt. Alle gewählt → leer (= alle). */
    func toggleTab(_ id: String, _ section: String) {
        guard Rules.sections.contains(section) else { return }
        update(id) { def in
            var shown = WidgetSpec(tabs: def.tabs).shownTabs
            if shown.contains(section) {
                if shown.count == 1 { return }
                shown.removeAll { $0 == section }
            } else {
                shown.append(section)
            }
            let tabs = Rules.sections.filter { shown.contains($0) }
            def.tabs = tabs == Rules.sections ? [] : tabs
        }
    }

    func toggleCompact(_ id: String) { update(id) { $0.compact.toggle() } }

    func toggleOverdue(_ id: String) { update(id) { $0.overdue.toggle() } }

    func toggleTopMost(_ id: String) { update(id) { $0.topMost.toggle() } }

    /** x/y: linke obere Ecke. */
    func move(_ id: String, x: Double, y: Double) {
        update(id) {
            $0.x = x
            $0.y = y
        }
    }

    /**
     * Alle Widgets bleiben, wo sie stehen, und die Anordnung steht auf „frei“ – nach dem Ziehen eines Widgets in
     * Zeile, Spalte oder Block und beim Wechsel zu „frei“. `corners`: linke obere Ecke je Widget.
     */
    func freeze(_ corners: [String: CGPoint]) {
        do {
            try store.updateConfig { c in
                for i in c.widgets.indices {
                    if let p = corners[c.widgets[i].id] {
                        c.widgets[i].x = Double(p.x)
                        c.widgets[i].y = Double(p.y)
                    }
                }
                c.layout = .free
            }
        } catch {
            store.errors.log(error)
        }
    }

    func resize(_ id: String, width: Int) { update(id) { $0.width = Config.clampWidth(width) } }

    @discardableResult
    func add(_ kind: WidgetKind) -> WidgetDef {
        let cfg = config
        var def = WidgetDef(id: store.newId(cfg.widgets.map { $0.id }), kind: kind, width: cfg.defaultWidth)
        let keys = kids().map { $0.key }
        def.kid = Rules.kidForWidget(keys)   // genau ein Kind: das Widget bekommt es fest
        def.kidPending = keys.isEmpty        // noch keine bekannt: beim ersten Abruf (resolvePendingKids)
        do { try store.updateConfig { $0.widgets.append(def) } } catch { store.errors.log(error) }
        return def
    }

    /**
     * Widgets, die der erste Start angelegt hat, bevor Kinder bekannt waren (`kidPending`): beim ersten Abruf mit genau
     * einem Kind dieses fest (`Rules.kidAfterFirstFetch`). `true`, wenn sich etwas geändert hat.
     */
    @discardableResult
    func resolvePendingKids() -> Bool {
        guard config.widgets.contains(where: { $0.kidPending }) else { return false }
        let keys = kids().map { $0.key }
        guard !keys.isEmpty else { return false }
        do {
            try store.updateConfig { c in
                for i in c.widgets.indices where c.widgets[i].kidPending {
                    c.widgets[i].kid = Rules.kidAfterFirstFetch(keys, current: c.widgets[i].kid).kid
                    c.widgets[i].kidPending = false
                }
            }
        } catch {
            store.errors.log(error)
            return false
        }
        return true
    }

    func remove(_ id: String) {
        kidIndex[id] = nil
        do { try store.updateConfig { c in c.widgets.removeAll { $0.id == id } } } catch { store.errors.log(error) }
    }

    /** Zugang des gerade gezeigten Kindes (für „WebUntis im Browser öffnen“). */
    func currentAccount(_ def: WidgetDef) -> Account? {
        let cfg = config
        let kids = Present.selectKids(self.kids(), def.kid)
        if let first = Present.displayedKids(def.widgetKind, kids, spec(def)).first { return cfg.account(first.accountId) }
        if let own = cfg.account(String(def.kid.prefix(while: { $0 != ":" }))) { return own }
        return cfg.complete.first
    }

    /** nil, wenn es nichts zu öffnen gibt oder die Adresse nicht https ist (SI-5). */
    func webUrl(_ account: Account?) -> URL? {
        guard let a = account, a.isComplete else { return nil }
        let url = Untis.webUrl(a.server, a.school)
        return url.isEmpty ? nil : URL(string: url)
    }
}
