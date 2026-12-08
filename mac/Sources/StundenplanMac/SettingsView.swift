#if canImport(AppKit)
import AppKit
import SwiftUI
import UniformTypeIdentifiers

/*
 * Zugänge, Kinder, Anzeige, Design – Vorlage: die Ansichten in ios/App, Inhalt wie windows/src/SettingsForm.cs.
 * Anzeige und Design wirken sofort; ein Zugang und ein Kind werden im Blatt mit „Speichern“ übernommen.
 */

final class SettingsModel: ObservableObject {
    struct AccountSheet: Identifiable {
        let id = UUID()
        let form: AccountForm
    }

    struct KidSheet: Identifiable {
        let key: String
        let original: String
        var id: String { key }
    }

    let store: Store
    let autostart: Autostart
    let demo: Bool
    var changed: () -> Void = {}
    var accountSaved: (String) -> Void = { _ in }
    var refresh: () -> Void = {}

    @Published private(set) var config: Config
    @Published private(set) var data: [String: AccountData] = [:]
    @Published private(set) var startsAtLogin = false
    @Published var accountSheet: AccountSheet?
    @Published var kidSheet: KidSheet?
    @Published var problem = ""
    @Published private(set) var diagnosing = false
    @Published private(set) var diagnoseNote = ""
    @Published private(set) var diagnoseFailed = false
    @Published private(set) var copied = false
    /** Erzeugt den Diagnose-Bericht (blockierend, außerhalb des Haupt-Threads aufgerufen). */
    var makeDiagnosis: () -> String = { "" }

    init(store: Store, autostart: Autostart = Autostart(), demo: Bool = false) {
        self.store = store
        self.autostart = autostart
        self.demo = demo
        config = store.loadConfig()
        reload()
    }

    func reload() {
        config = store.loadConfig()
        data = Dictionary(uniqueKeysWithValues: config.accounts.map { ($0.id, store.loadData($0)) })
        startsAtLogin = autostart.isEnabled
        if config.accounts.isEmpty, let note = store.setAsideNote { problem = note }   // beschädigte Datei zur Seite gelegt
    }

    var kids: [Kid] { Present.allKids(store.views(config), config.aliases) }

    func update(_ f: (inout Config) -> Void) {
        do { try store.updateConfig(f) } catch { report(error) }
        reload()
        changed()
    }

    func setStartsAtLogin(_ on: Bool) {
        if demo { return }
        do {
            try autostart.set(on)
            problem = ""
        } catch {
            report(error)
        }
        reload()
    }

    func addAccount() { accountSheet = AccountSheet(form: AccountForm()) }

    /**
     * Erst der Speichern-Dialog (Vorgabe stundenplan-diagnose.json), dann der Abruf im Hintergrund, dann
     * wird die Datei geschrieben – wie unter Windows: Abbrechen im Dialog ruft nichts ab.
     */
    func createDiagnosis() {
        if diagnosing || demo { return }
        diagnoseFailed = false
        if !config.isComplete {
            diagnoseNote = AppInfo.noAccountForDiagnosis
            diagnoseFailed = true
            return
        }
        diagnoseNote = ""
        let panel = NSSavePanel()
        panel.nameFieldStringValue = AppInfo.diagnoseFile
        panel.allowedContentTypes = [.json]
        panel.canCreateDirectories = true
        NSApp.activate(ignoringOtherApps: true)
        panel.begin { [weak self] response in
            guard let self, response == .OK, let url = panel.url else { return }
            self.runDiagnosis(saveTo: url)
        }
    }

    private func runDiagnosis(saveTo url: URL) {
        diagnosing = true
        let make = makeDiagnosis
        DispatchQueue.global(qos: .userInitiated).async { [weak self] in
            let text = make()
            DispatchQueue.main.async {
                guard let self else { return }
                self.diagnosing = false
                do {
                    try Data(text.utf8).write(to: url, options: .atomic)
                    self.diagnoseNote = "Gespeichert: \(url.lastPathComponent). \(Diagnose.hint)"
                } catch {
                    self.store.errors.log(error)
                    self.diagnoseNote = AppInfo.diagnoseFailed   // fest: nie Text der Ausnahme (SI-7)
                    self.diagnoseFailed = true
                }
            }
        }
    }

    func copyDebugInfo() {
        NSPasteboard.general.clearContents()
        NSPasteboard.general.setString(AppInfo.debugInfo(system: "macOS"), forType: .string)
        copied = true
        DispatchQueue.main.asyncAfter(deadline: .now() + 2) { [weak self] in self?.copied = false }
    }

    private func report(_ error: Error) {
        store.errors.log(error)
        problem = AccountForm.message(error)
    }

    func binding<T>(_ path: WritableKeyPath<Config, T>) -> Binding<T> {
        Binding(get: { self.config[keyPath: path] }, set: { value in self.update { $0[keyPath: path] = value } })
    }
}

struct SettingsView: View {
    @ObservedObject var model: SettingsModel

    var body: some View {
        Form {
            accounts
            if !model.kids.isEmpty { kids }
            display
            design
            widgets
            arrangement
            info
            troubleshooting
        }
        .formStyle(.grouped)
        .sheet(item: $model.accountSheet) { AccountEditor(model: model, form: $0.form) }
        .sheet(item: $model.kidSheet) { KidEditor(model: model, key: $0.key, original: $0.original) }
        .tint(controlAccent)
    }

    private var accounts: some View {
        Section {
            ForEach(model.config.accounts) { acc in
                HStack {
                    VStack(alignment: .leading, spacing: 2) {
                        Text(acc.label)
                        status(acc).font(.caption)
                    }
                    Spacer()
                    Button("Ändern …") { model.accountSheet = .init(form: AccountForm(acc)) }
                }
            }
            HStack {
                Button("Zugang hinzufügen …") { model.addAccount() }
                Spacer()
                Button("Jetzt aktualisieren") { model.refresh() }.disabled(!model.config.isComplete)
            }
        } header: {
            Text("Zugänge")
        } footer: {
            note("Schülerkonto (ein Kind) oder Eltern-Konto (alle verknüpften Kinder). Das Passwort liegt nur im Schlüsselbund dieses Macs.")
        }
    }

    private func status(_ acc: Account) -> Text {
        let d = model.data[acc.id] ?? AccountData()
        if !d.error.isEmpty { return Text("⚠ " + d.error).foregroundColor(errorColor) }
        if d.fetchedAt == 0 { return Text("Noch nicht geladen").foregroundColor(.secondary) }
        let names = d.children.map { $0.child.name }.joined(separator: ", ")
        let time = Present.status([AccountView(id: acc.id, user: acc.user, data: d)], .now, false)
        return Text("\(time) · \(names)").foregroundColor(.secondary)
    }

    private var kids: some View {
        Section {
            ForEach(model.kids, id: \.key) { k in
                HStack {
                    VStack(alignment: .leading, spacing: 2) {
                        Text(k.name)
                        Text([k.data.child.className, model.config.birthdays[k.key].map { "Geburtstag \($0)" } ?? ""]
                            .filter { !$0.isEmpty }.joined(separator: " · "))
                            .font(.caption).foregroundStyle(.secondary)
                    }
                    Spacer()
                    Button("Ändern …") { model.kidSheet = .init(key: k.key, original: k.data.child.name) }
                }
            }
        } header: {
            Text("Kinder")
        } footer: {
            note("Anzeigename und Geburtstag (für die Ballons).")
        }
    }

    private var display: some View {
        Section {
            Picker("Aktualisieren", selection: model.binding(\.refreshMinutes)) {
                ForEach(Config.refreshChoices, id: \.self) { m in
                    Text(m < 60 ? "alle \(m) Minuten" : (m == 60 ? "stündlich" : "alle \(m / 60) Stunden")).tag(m)
                }
            }
            Picker("Grunddesign", selection: model.binding(\.appearance)) {
                Text("Wie macOS").tag("auto")
                Text("Dunkel").tag("dark")
                Text("Hell").tag("light")
            }
            Stepper(value: model.binding(\.defaultWidth), in: Config.minWidth...Config.maxWidth, step: 20) {
                LabeledContent("Breite neuer Widgets", value: "\(model.config.defaultWidth) Punkte")
            }
            Stepper(value: model.binding(\.opacity), in: 40...100, step: 2) {
                LabeledContent("Deckkraft", value: "\(model.config.opacity) %")
            }
            Toggle("Kürzel statt Namen (Fach, Lehrkraft)", isOn: model.binding(\.shortNames))
            Toggle("Lehrkraft anzeigen", isOn: model.binding(\.showTeacher))
            Toggle("Beim Anmelden starten", isOn: Binding(get: { model.startsAtLogin }, set: { model.setStartsAtLogin($0) }))
            if !model.problem.isEmpty { Text(model.problem).foregroundStyle(errorColor).font(.caption) }
        } header: {
            Text("Anzeige")
        }
    }

    @ViewBuilder private var design: some View {
        Section {
            Picker("Design", selection: model.binding(\.theme.theme)) {
                Text("Standard").tag("standard")
                Text("Jahreszeiten").tag("saisonal")
                ForEach(Feste.colorThemes, id: \.key) { t in
                    Text(t.name).tag(t.key)
                }
            }
        } header: {
            Text("Design")
        } footer: {
            note("Farben der Widgets.")
        }
        Section {
            Picker("Fest", selection: model.binding(\.theme.festival)) {
                Text("keines").tag("")
                ForEach(Feste.festivals, id: \.self) { f in
                    Text(Feste.festivalNames[f] ?? f).tag(f)
                }
            }
            if model.config.theme.festival == "ramadan" {
                Stepper(value: model.binding(\.theme.islamicOffset), in: -2...2) {
                    let o = model.config.theme.islamicOffset
                    LabeledContent("Ramadan und Zuckerfest verschieben",
                                   value: o == 0 ? "wie berechnet" : (o > 0 ? "+\(o)" : "\(o)") + (abs(o) == 1 ? " Tag" : " Tage"))
                }
            }
        } header: {
            Text("Feste")
        } footer: {
            note("Höchstens eines, es gilt zu jedem Design. Geburtstage (Ballons) sowie Silvester und Neujahr (Feuerwerk) erscheinen immer.")
        }
    }

    private func title(_ kind: LayoutKind) -> String {
        switch kind {
        case .free: return "Frei (jedes Widget, wo du es hinziehst)"
        case .row: return "Zeile (nebeneinander)"
        case .column: return "Spalte (untereinander)"
        case .block: return "Block (Raster)"
        }
    }

    private func title(_ side: LayoutSide) -> String {
        switch side {
        case .right: return "rechts"
        case .left: return "links"
        case .center: return "mittig"
        }
    }

    private var arrangement: some View {
        Section {
            Picker("Anordnung", selection: model.binding(\.layout)) {
                ForEach(LayoutKind.allCases, id: \.self) { Text(title($0)).tag($0) }
            }
            if model.config.layout != .free {
                Picker("Ausrichtung", selection: model.binding(\.layoutSide)) {
                    ForEach(LayoutSide.allCases, id: \.self) { Text(title($0)).tag($0) }
                }
            }
            if model.config.layout == .block {
                Stepper(value: model.binding(\.layoutColumns), in: Arrangement.columnRange) {
                    LabeledContent("Spalten", value: "\(model.config.layoutColumns)")
                }
            }
        } header: {
            Text("Anordnung der Widgets")
        } footer: {
            note("Gilt für alle Widgets; Zeile, Spalte und Block ordnen in der Reihenfolge unter „Widgets“ an. Zieht man ein Widget mit der Maus, steht die Anordnung danach auf „frei“.")
        }
    }

    private func widgetTitle(_ def: WidgetDef) -> String {
        let kid = def.kidText(kidName: model.kids.first { $0.key == def.kid }?.name)
        return [def.widgetKind.title, kid].filter { !$0.isEmpty }.joined(separator: " – ")
    }

    private func heightBinding(_ def: WidgetDef) -> Binding<Int> {
        Binding(get: { def.height }, set: { value in model.update { $0.setHeight(def.id, value) } })
    }

    private var widgets: some View {
        Section {
            if model.config.widgets.isEmpty {
                Text("Noch kein Widget – in der Menüleiste unter „Widget hinzufügen“ eines anlegen.").foregroundStyle(.secondary)
            }
            ForEach(Array(model.config.widgets.enumerated()), id: \.element.id) { index, def in
                VStack(alignment: .leading, spacing: 6) {
                    HStack {
                        Text(widgetTitle(def))     // die Höhe steht in der Auswahl darunter
                        Spacer()
                        Button { model.update { $0.moveWidget(def.id, by: -1) } } label: { Image(systemName: "arrow.up") }
                            .help("Weiter nach vorn").disabled(index == 0)
                        Button { model.update { $0.moveWidget(def.id, by: 1) } } label: { Image(systemName: "arrow.down") }
                            .help("Weiter nach hinten").disabled(index == model.config.widgets.count - 1)
                    }
                    HStack {
                        Picker("Höhe", selection: Binding(get: { def.height > 0 }, set: { fixed in
                            heightBinding(def).wrappedValue = fixed ? Config.standardFixedHeight : 0
                        })) {
                            Text("so hoch wie der Inhalt").tag(false)
                            Text("fest").tag(true)
                        }
                        if def.height > 0 {
                            Stepper(value: heightBinding(def), in: Config.minHeight...Config.maxHeight, step: 10) {
                                Text("\(def.height) Punkte")
                            }
                        }
                    }
                }
            }
        } header: {
            Text("Widgets")
        } footer: {
            note("Reihenfolge mit den Pfeilen ändern. Was nicht hineinpasst, wird gekürzt („+ 3 weitere“).")
        }
    }

    private var info: some View {
        Section {
            HStack(spacing: 12) {
                Image(nsImage: NSApp.applicationIconImage).resizable().frame(width: 48, height: 48)
                VStack(alignment: .leading, spacing: 2) {
                    Text(AppInfo.name).font(.headline)
                    Text("Version \(AppInfo.version)").font(.caption).foregroundStyle(.secondary)
                }
            }
            note(AppInfo.about(platform: "mac"))
            note(AppInfo.unofficial)
            note(AppInfo.noTracking)
            accentLink("Website", AppInfo.website)
            accentLink("Anleitung für Mac", AppInfo.guide("mac"))
            accentLink("Quelltext", AppInfo.source)
            accentLink("Problem melden", AppInfo.issues)
            accentLink(AppInfo.deviceLinkText, AppInfo.deviceLink(system: "macOS"))
            note(AppInfo.licenseLine)
            DisclosureGroup(AppInfo.licenseLink) {
                Text(AppInfo.licenseText).font(.caption).textSelection(.enabled)
                    .fixedSize(horizontal: false, vertical: true)
            }
        } header: {
            Text("Info")
        }
    }

    private var troubleshooting: some View {
        Section {
            note(AppInfo.debugExplanation)
            Text(AppInfo.debugInfo(system: "macOS")).font(.system(.caption, design: .monospaced)).textSelection(.enabled)
            Button(model.copied ? AppInfo.copied : "Kopieren") { model.copyDebugInfo() }
            note(AppInfo.diagnoseExplanation(platform: "mac"))
            // Reihenfolge wie unter Linux: Versionen, Kopieren, Erklärung, Status, Knopf
            if model.diagnosing {
                HStack {
                    ProgressView().controlSize(.small)
                    Text(AppInfo.diagnosing).font(.caption).foregroundStyle(.secondary)
                }
            }
            if !model.diagnoseNote.isEmpty {
                Text(model.diagnoseNote).font(.caption).foregroundStyle(model.diagnoseFailed ? errorColor : Color.primary)
                    .fixedSize(horizontal: false, vertical: true).frame(maxWidth: .infinity, alignment: .leading)
            }
            HStack {
                Spacer()
                Button(AppInfo.diagnoseButton) { model.createDiagnosis() }.disabled(model.diagnosing)
            }
        } header: {
            Text("Fehlerbehandlung")
        }
    }

}

/** Rotstift der Gestaltung (`cancel`), passend zum hellen oder dunklen Fenster. */
private let errorColor = Color(nsColor: NSColor(name: nil) { appearance in
    let dark = appearance.bestMatch(from: [.aqua, .darkAqua]) == .darkAqua
    return NSColor(Color(rgb: dark ? 0xFF7B72 : 0xC42A22))
})

/** `tinte` (in beiden Designs gleich): Fläche des gefüllten Standardknopfs („Speichern“); weißer Text darauf hat 7,9:1, auf dem hellen `accent` des dunklen Modus nur etwa 2,4:1. */
private let buttonTint = Color(rgb: 0x2B45D4)

/**
 * `accent`, hell (#2B45D4, gleich `tinte`) und dunkel (#8EA0FF): Links und der Tint der Bedienelemente
 * (Schalter, Pfeile, Auswahl); der gefüllte Standardknopf nimmt dagegen `buttonTint`. `tinte` selbst hat als
 * Text oder Zeichen auf dem dunklen Grund nur 2,4:1.
 */
private let controlAccent = Color(nsColor: NSColor(name: nil) { appearance in
    let dark = appearance.bestMatch(from: [.aqua, .darkAqua]) == .darkAqua
    return NSColor(Color(rgb: dark ? 0x8EA0FF : 0x2B45D4))
})

/** Link in der Akzentfarbe (der Tint der Schalter wäre im dunklen Fenster zu dunkel für Text). */
private func accentLink(_ title: String, _ url: URL) -> some View {
    Link(destination: url) { Text(title).foregroundStyle(controlAccent) }
}

/** Erklärtext unter einem Abschnitt. Die gruppierte Form richtet ihn sonst rechtsbündig aus. */
private func note(_ text: String) -> some View {
    Text(text).font(.caption).foregroundStyle(.secondary).fixedSize(horizontal: false, vertical: true)
        .multilineTextAlignment(.leading).frame(maxWidth: .infinity, alignment: .leading)
}

/** Einen Zugang anlegen, ändern, testen oder entfernen. */
struct AccountEditor: View {
    @ObservedObject var model: SettingsModel
    @State var form: AccountForm

    @Environment(\.dismiss) private var dismiss
    @State private var search = ""
    @State private var results: [SchoolInfo] = []
    @State var message = ""
    @State var failed = false
    @State private var busy = false
    @State private var confirmRemove = false
    @State private var tested: AccountForm.Tested?

    var body: some View {
        VStack(spacing: 0) {
            Form {
                Section("Schule suchen") {
                    HStack {
                        TextField("Schule suchen", text: $search, prompt: Text("Name oder Ort der Schule")).labelsHidden()
                            .disableAutocorrection(true).onSubmit(doSearch)
                        Button("Suchen", action: doSearch).disabled(busy || search.trimmed.count < 3)
                    }
                    ForEach(results.prefix(8)) { s in
                        Button { pick(s) } label: {
                            VStack(alignment: .leading, spacing: 1) {
                                Text(s.displayName)
                                if !s.address.isEmpty { Text(s.address).font(.caption).foregroundStyle(.secondary) }
                            }
                            .frame(maxWidth: .infinity, alignment: .leading).contentShape(Rectangle())
                        }
                        .buttonStyle(.plain)
                    }
                }
                Section {
                    TextField("Server", text: $form.server, prompt: Text("nessa.webuntis.com"))
                        .disableAutocorrection(true).onSubmit { form.parseServerField() }
                    TextField("Schulname", text: $form.school).disableAutocorrection(true)
                    TextField("Benutzername", text: $form.user).disableAutocorrection(true).textContentType(.username)
                    SecureField("Passwort", text: $form.password, prompt: Text(form.id == nil ? "" : "unverändert"))
                        .textContentType(.password)
                    TextField("Klasse (optional)", text: $form.className, prompt: Text("z. B. 5a")).disableAutocorrection(true)
                } footer: {
                    note("Die Adresse aus dem Browser (…/WebUntis/?school=…) kann komplett unter „Server“ eingefügt werden. Klasse nur eintragen, wenn der Stundenplan des Kindes gesperrt ist. Reine SSO-Anmeldung (Microsoft, Google, IServ) wird nicht unterstützt.")
                }
                if !message.isEmpty {
                    Section {
                        Text(message).foregroundStyle(failed ? errorColor : Color.primary).textSelection(.enabled)
                            .fixedSize(horizontal: false, vertical: true)
                    }
                }
            }
            .formStyle(.grouped)
            Divider()
            HStack {
                if form.id != nil { Button("Zugang entfernen …", role: .destructive) { confirmRemove = true } }
                Spacer()
                if busy { ProgressView().controlSize(.small) }
                Button("Verbindung testen", action: doTest).disabled(busy)
                Button("Abbrechen", role: .cancel) { dismiss() }.keyboardShortcut(.cancelAction)
                Button("Speichern", action: doSave).keyboardShortcut(.defaultAction).tint(buttonTint).disabled(busy)
            }
            .padding(12)
        }
        .frame(width: 500, height: 600)
        .tint(controlAccent)
        .confirmationDialog("Zugang entfernen?", isPresented: $confirmRemove) {
            Button("Entfernen", role: .destructive, action: doRemove)
        } message: {
            Text("Zugang, Passwort und gespeicherte Daten werden von diesem Mac gelöscht.")
        }
    }

    private func show(_ text: String, error: Bool) {
        message = text
        failed = error
    }

    /** Netzzugriffe außerhalb des Haupt-Threads; im Demo-Betrieb gar nicht. */
    private func inBackground<T>(_ work: @escaping () throws -> T, _ done: @escaping (Result<T, Error>) -> Void) {
        if model.demo {
            show("Im Demo-Betrieb nicht möglich.", error: true)
            return
        }
        busy = true
        DispatchQueue.global(qos: .userInitiated).async {
            let result = Result { try work() }
            DispatchQueue.main.async {
                busy = false
                done(result)
            }
        }
    }

    private func doSearch() {
        let q = search
        if q.trimmed.count < 3 { return }
        show("Suche …", error: false)
        inBackground({ try Untis.searchSchools(q) }) { result in
            switch result {
            case .success(let list):
                results = list
                show(list.isEmpty ? "Keine Schule gefunden." : "\(list.count) Treffer – bitte anklicken.", error: list.isEmpty)
            case .failure(let e):
                results = []
                show(AccountForm.message(e), error: true)
            }
        }
    }

    private func pick(_ s: SchoolInfo) {
        form.pick(s)
        results = []
        show("Ausgewählt: \(s.displayName). Jetzt Benutzername und Passwort eintragen.", error: false)
    }

    private func doTest() {
        form.parseServerField()
        let input = form
        let store = model.store
        show("Verbinde …", error: false)
        inBackground({ try input.test(store) }) { result in
            switch result {
            case .success(let t):
                tested = t
                show(AccountForm.summary(t.data), error: !t.data.error.isEmpty)
            case .failure(let e):
                tested = nil
                show(AccountForm.message(e), error: true)
            }
        }
    }

    private func doSave() {
        if model.demo { return show("Im Demo-Betrieb nicht möglich.", error: true) }
        do {
            let acc = try form.save(model.store, tested: tested)
            model.reload()
            model.accountSaved(acc.id)
            dismiss()
        } catch {
            show(AccountForm.message(error), error: true)
        }
    }

    private func doRemove() {
        guard let id = form.id else { return }
        do {
            try model.store.removeAccount(id)
            model.reload()
            model.changed()
            dismiss()
        } catch {
            show(AccountForm.message(error), error: true)
        }
    }
}

/** Anzeigename und Geburtstag eines Kindes. */
struct KidEditor: View {
    @ObservedObject var model: SettingsModel
    let key: String
    let original: String

    @Environment(\.dismiss) private var dismiss
    @State private var alias = ""
    @State private var birthday = ""

    private var valid: Bool { birthday.isBlank || Feste.parseBirthday(birthday) != nil }

    var body: some View {
        VStack(spacing: 0) {
            Form {
                Section {
                    TextField("Anzeigename", text: $alias, prompt: Text(original))
                    TextField("Geburtstag", text: $birthday, prompt: Text("TT.MM. oder TT.MM.JJJJ"))
                    if !valid { Text("Bitte als TT.MM. oder TT.MM.JJJJ eingeben.").foregroundStyle(errorColor).font(.caption) }
                } header: {
                    Text(original)
                } footer: {
                    note("Anzeigename leer = Name aus WebUntis. Am Geburtstag zeigt das Widget Ballons. Das Jahr ist freiwillig und wird nicht angezeigt.")
                }
            }
            .formStyle(.grouped)
            Divider()
            HStack {
                Spacer()
                Button("Abbrechen", role: .cancel) { dismiss() }.keyboardShortcut(.cancelAction)
                Button("Speichern") {
                    model.update { c in
                        c.aliases[key] = alias.isBlank ? nil : alias.trimmed
                        c.birthdays[key] = birthday.isBlank ? nil : birthday.trimmed
                    }
                    dismiss()
                }
                .keyboardShortcut(.defaultAction).tint(buttonTint).disabled(!valid)
            }
            .padding(12)
        }
        .frame(width: 420, height: 260)
        .tint(controlAccent)
        .onAppear {
            alias = model.config.aliases[key] ?? ""
            birthday = model.config.birthdays[key] ?? ""
        }
    }
}

/** Das Einstellungsfenster. Die App hat kein Dock-Symbol und muss sich dafür selbst nach vorn holen. */
final class SettingsWindow {
    let model: SettingsModel
    private var window: NSWindow?

    init(model: SettingsModel) {
        self.model = model
    }

    func show(addAccount: Bool = false) {
        if window == nil {
            let w = NSWindow(contentRect: CGRect(x: 0, y: 0, width: 540, height: 680),
                             styleMask: [.titled, .closable, .miniaturizable, .resizable], backing: .buffered, defer: false)
            w.title = "Stundenplan – Zugänge & Einstellungen"
            w.isReleasedWhenClosed = false
            w.contentView = NSHostingView(rootView: SettingsView(model: model))
            w.center()
            window = w
        }
        model.reload()
        NSApp.activate(ignoringOtherApps: true)
        window?.makeKeyAndOrderFront(nil)
        if addAccount { model.addAccount() }
    }
}

/**
 * Unsichtbares Hauptmenü: Ohne es gäbe es in den Eingabefeldern weder Einfügen (Cmd+V, wichtig für
 * Passwort-Manager) noch Kopieren oder Fenster-Schließen.
 */
func installMainMenu() {
    func menu(_ title: String, _ items: [(String, Selector, String)]) -> NSMenuItem {
        let holder = NSMenuItem()
        let m = NSMenu(title: title)
        for (name, action, key) in items { m.addItem(withTitle: name, action: action, keyEquivalent: key) }
        holder.submenu = m
        return holder
    }
    let main = NSMenu()
    main.addItem(menu("Stundenplan", [("Beenden", #selector(NSApplication.terminate(_:)), "q")]))
    main.addItem(menu("Bearbeiten", [
        ("Widerrufen", Selector(("undo:")), "z"),
        ("Wiederholen", Selector(("redo:")), "Z"),
        ("Ausschneiden", #selector(NSText.cut(_:)), "x"),
        ("Kopieren", #selector(NSText.copy(_:)), "c"),
        ("Einsetzen", #selector(NSText.paste(_:)), "v"),
        ("Alles auswählen", #selector(NSText.selectAll(_:)), "a"),
    ]))
    main.addItem(menu("Fenster", [("Schließen", #selector(NSWindow.performClose(_:)), "w")]))
    NSApp.mainMenu = main
}
#endif
