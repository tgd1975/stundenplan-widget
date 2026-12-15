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
    /** Die angeschlossenen Bildschirme (Auswahl im Reiter Anordnung); `reloadScreens` liest sie neu. */
    @Published private(set) var monitors: [Monitor] = []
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
        monitors = Monitors.current()
        if config.accounts.isEmpty, let note = store.setAsideNote { problem = note }   // beschädigte Datei zur Seite gelegt
    }

    /** Bildschirme neu lesen (angesteckt, abgesteckt, andere Aufstellung); die Einstellung bleibt unberührt. */
    func reloadScreens() { monitors = Monitors.current() }

    /** Die Auswahl „Bildschirm“: Hauptbildschirm, die übrigen, und der gespeicherte, wenn er fehlt. */
    var screenChoices: (choices: [ScreenChoice], missing: Bool) {
        Monitors.choices(monitors, stored: config.screen, storedNumber: config.screenNr)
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
                    self.diagnoseNote = Texte.einstDiagnoseGespeichert(url.lastPathComponent, Diagnose.hint)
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

    /** Bildschirm der Anordnung wählen (leer: Hauptbildschirm); gespeichert werden der Schlüssel und die Nummer als Hinweis. */
    func chooseScreen(_ key: String) {
        guard let choice = screenChoices.choices.first(where: { $0.key == key }), key != config.screen else { return }
        update { c in
            c.screen = choice.key
            c.screenNr = choice.number
        }
    }

    func binding<T>(_ path: WritableKeyPath<Config, T>) -> Binding<T> {
        Binding(get: { self.config[keyPath: path] }, set: { value in self.update { $0[keyPath: path] = value } })
    }
}

/** Die Reiter des Einstellungsfensters, in dieser Reihenfolge (auf Linux, Mac und Windows gleich). */
enum SettingsTab: CaseIterable {
    case accounts, widgets, arrangement, appearance, general

    var title: String {
        switch self {
        case .accounts: return Texte.einstReiterZugaenge
        case .widgets: return Texte.einstReiterWidgets
        case .arrangement: return Texte.einstReiterAnordnung
        case .appearance: return Texte.einstReiterDarstellung
        case .general: return Texte.einstReiterAllgemein
        }
    }
}

struct SettingsView: View {
    @ObservedObject var model: SettingsModel
    @State private var tab: SettingsTab

    /** `tab`: der Reiter, mit dem das Fenster aufgeht (für die Bildschirmfotos). */
    init(model: SettingsModel, tab: SettingsTab = .accounts) {
        self.model = model
        _tab = State(initialValue: tab)
    }

    var body: some View {
        TabView(selection: $tab) {
            page {
                accounts
                if !model.kids.isEmpty { kids }
            }
            .tabItem { Text(SettingsTab.accounts.title) }.tag(SettingsTab.accounts)
            page { widgets }
                .tabItem { Text(SettingsTab.widgets.title) }.tag(SettingsTab.widgets)
            page {
                arrangement
                screens
            }
            .tabItem { Text(SettingsTab.arrangement.title) }.tag(SettingsTab.arrangement)
            page { appearance }
                .tabItem { Text(SettingsTab.appearance.title) }.tag(SettingsTab.appearance)
            page {
                general
                info
                troubleshooting
            }
            .tabItem { Text(SettingsTab.general.title) }.tag(SettingsTab.general)
        }
        .padding(.top, 8)
        .sheet(item: $model.accountSheet) { AccountEditor(model: model, form: $0.form) }
        .sheet(item: $model.kidSheet) { KidEditor(model: model, key: $0.key, original: $0.original) }
        .tint(controlAccent)
    }

    /** Ein Reiter: gruppierte Liste, die bei wenig Platz rollt. */
    private func page<Content: View>(@ViewBuilder _ content: () -> Content) -> some View {
        Form { content() }.formStyle(.grouped)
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
                    Button(Texte.einstAendernTooltip) { model.accountSheet = .init(form: AccountForm(acc)) }
                }
            }
            HStack {
                Button(Texte.einstHinzufuegen) { model.addAccount() }
                Spacer()
                Button(Texte.einstJetztAktualisieren) { model.refresh() }.disabled(!model.config.isComplete)
            }
        } header: {
            Text(Texte.einstReiterZugaenge)
        } footer: {
            note(Texte.einstZugaengeBeschreibung)
        }
    }

    private func status(_ acc: Account) -> Text {
        let d = model.data[acc.id] ?? AccountData()
        if !d.error.isEmpty { return Text(Texte.fehlerZeile(d.error)).foregroundColor(errorColor) }
        if d.fetchedAt == 0 { return Text(Texte.zugangKeineDaten).foregroundColor(.secondary) }
        let names = d.children.map { $0.child.name }.joined(separator: ", ")
        let time = Present.status([AccountView(id: acc.id, user: acc.user, data: d)], .now, false)
        return Text(Texte.einstZugangStatus(time, names)).foregroundColor(.secondary)
    }

    private var kids: some View {
        Section {
            ForEach(model.kids, id: \.key) { k in
                HStack {
                    VStack(alignment: .leading, spacing: 2) {
                        Text(k.name)
                        Text([k.data.child.className, model.config.birthdays[k.key].map { Texte.einstKindGeburtstagZeile($0) } ?? ""]
                            .filter { !$0.isEmpty }.joined(separator: " · "))
                            .font(.caption).foregroundStyle(.secondary)
                    }
                    Spacer()
                    Button(Texte.einstAendernTooltip) { model.kidSheet = .init(key: k.key, original: k.data.child.name) }
                }
            }
        } header: {
            Text(Texte.einstReiterKinder)
        } footer: {
            note(Texte.einstKinderBeschreibung)
        }
    }

    /** Reiter Allgemein: Neu laden, Breite neuer Widgets, Kürzel, Lehrkraft, Autostart. */
    private var general: some View {
        Section {
            Stepper(value: model.binding(\.refreshMinutes), in: BasicConfig.minRefresh...BasicConfig.maxRefresh, step: 5) {
                LabeledContent(Texte.einstNeuLadenMinuten, value: "\(model.config.refreshMinutes)")
            }
            Stepper(value: model.binding(\.defaultWidth), in: Config.minWidth...Config.maxWidth, step: 20) {
                LabeledContent(Texte.einstBreiteNeuerWidgets, value: Texte.einstPunkte(model.config.defaultWidth))
            }
            Toggle(Texte.einstKuerzelStattNamen, isOn: model.binding(\.shortNames))
            Toggle(Texte.einstLehrkraftAnzeigen, isOn: model.binding(\.showTeacher))
            Toggle(Texte.einstAutostart, isOn: Binding(get: { model.startsAtLogin }, set: { model.setStartsAtLogin($0) }))
            if !model.problem.isEmpty { Text(model.problem).foregroundStyle(errorColor).font(.caption) }
        } header: {
            Text(Texte.einstReiterAnzeige)
        }
    }

    /** Reiter Darstellung: Grunddesign, Design, Deckkraft, Fest und die Verschiebung des Ramadan. */
    @ViewBuilder private var appearance: some View {
        Section {
            Picker(Texte.einstGrunddesign, selection: model.binding(\.appearance)) {
                Text(Texte.einstGrunddesignSystem).tag("auto")
                Text(Texte.einstGrunddesignDunkel).tag("dark")
                Text(Texte.einstGrunddesignHell).tag("light")
            }
        }
        design
    }

    @ViewBuilder private var design: some View {
        Section {
            Picker(Texte.einstDesign, selection: model.binding(\.theme.theme)) {
                Text(Texte.designStandard).tag("standard")
                Text(Texte.designSaisonal).tag("saisonal")
                ForEach(Feste.colorThemes, id: \.key) { t in
                    Text(t.name).tag(t.key)
                }
            }
            Stepper(value: model.binding(\.opacity), in: 40...100, step: 2) {
                LabeledContent(Texte.einstDeckkraft, value: Texte.einstProzent(model.config.opacity))
            }
        } header: {
            Text(Texte.einstDesign)
        } footer: {
            note(Texte.einstDesignHinweis)
        }
        Section {
            Picker(Texte.einstFest, selection: model.binding(\.theme.festival)) {
                Text(Texte.einstFestKeines).tag("")
                ForEach(Feste.festivals, id: \.self) { f in
                    Text(Feste.festivalNames[f] ?? f).tag(f)
                }
            }
            if model.config.theme.festival == "ramadan" {
                Stepper(value: model.binding(\.theme.islamicOffset), in: -2...2) {
                    let o = model.config.theme.islamicOffset
                    LabeledContent(Texte.einstRamadanVerschieben,
                                   value: o == 0 ? Texte.einstRamadanWieBerechnet : Texte.einstRamadanTage(abs(o), o > 0 ? "+\(o)" : "\(o)"))
                }
            }
        } header: {
            Text(Texte.einstFesteTitel)
        } footer: {
            note(Texte.einstFesteBeschreibung)
        }
    }

    private func title(_ kind: LayoutKind) -> String {
        switch kind {
        case .free: return Texte.anordnungFrei
        case .row: return Texte.anordnungZeile
        case .column: return Texte.anordnungSpalte
        case .block: return Texte.anordnungBlock
        }
    }

    private func title(_ side: LayoutSide) -> String {
        switch side {
        case .right: return Texte.seiteRechts
        case .left: return Texte.seiteLinks
        case .center: return Texte.seiteMitte
        }
    }

    private var arrangement: some View {
        Section {
            Picker(Texte.einstAnordnung, selection: model.binding(\.layout)) {
                ForEach(LayoutKind.allCases, id: \.self) { Text(title($0)).tag($0) }
            }
            if model.config.layout != .free {
                Picker(Texte.einstAusrichtung, selection: model.binding(\.layoutSide)) {
                    ForEach(LayoutSide.allCases, id: \.self) { Text(title($0)).tag($0) }
                }
            }
            if model.config.layout == .block {
                Stepper(value: model.binding(\.layoutColumns), in: Arrangement.columnRange) {
                    LabeledContent(Texte.einstSpalten, value: "\(model.config.layoutColumns)")
                }
            }
        } header: {
            Text(Texte.einstAnordnungTitel)
        } footer: {
            note(Texte.einstAnordnungBeschreibung + " " + Texte.hinweisAnordnungZiehen)
        }
    }

    /** Reiter Anordnung, zweiter Abschnitt: der Bildschirm, auf dem Zeile, Spalte und Block anordnen. */
    private var screens: some View {
        let state = model.screenChoices
        let shown = state.choices.contains { $0.key == model.config.screen } ? model.config.screen : ""
        return Section {
            Picker(Texte.einstBildschirm, selection: Binding(get: { shown }, set: { model.chooseScreen($0) })) {
                ForEach(state.choices, id: \.key) { Text($0.text).tag($0.key) }
            }
            if state.missing { Text(Texte.einstBildschirmFehltHinweis).font(.caption).foregroundStyle(.secondary) }
        } footer: {
            note(Texte.einstBildschirmHinweis)
        }
    }

    private func widgetTitle(_ def: WidgetDef) -> String {
        let kid = def.kidText(kidName: model.kids.first { $0.key == def.kid }?.name)
        return [def.widgetKind.title, kid].filter { !$0.isEmpty }.joined(separator: " – ")
    }

    private func scaleBinding(_ def: WidgetDef) -> Binding<Int> {
        Binding(get: { def.scale }, set: { value in model.update { $0.setScale(def.id, value) } })
    }

    private func heightBinding(_ def: WidgetDef) -> Binding<Int> {
        Binding(get: { def.height }, set: { value in model.update { $0.setHeight(def.id, value) } })
    }

    private var widgets: some View {
        Section {
            if model.config.widgets.isEmpty {
                Text(Texte.einstWidgetKeines + " – " + Texte.einstWidgetKeinesHinweis).foregroundStyle(.secondary)
            }
            ForEach(Array(model.config.widgets.enumerated()), id: \.element.id) { index, def in
                VStack(alignment: .leading, spacing: 6) {
                    HStack {
                        Text(widgetTitle(def))     // die Höhe steht in der Auswahl darunter
                        Spacer()
                        Button { model.update { $0.moveWidget(def.id, by: -1) } } label: { Image(systemName: "arrow.up") }
                            .help(Texte.einstNachVorn).disabled(index == 0)
                        Button { model.update { $0.moveWidget(def.id, by: 1) } } label: { Image(systemName: "arrow.down") }
                            .help(Texte.einstNachHinten).disabled(index == model.config.widgets.count - 1)
                    }
                    HStack {
                        Picker(Texte.einstHoehe, selection: Binding(get: { def.height > 0 }, set: { fixed in
                            heightBinding(def).wrappedValue = fixed ? Config.standardFixedHeight : 0
                        })) {
                            Text(Texte.einstHoeheInhalt).tag(false)
                            Text(Texte.einstHoeheFest).tag(true)
                        }
                        if def.height > 0 {
                            Stepper(value: heightBinding(def), in: Config.minHeight...Config.maxHeight, step: 10) {
                                Text(Texte.einstPunkte(def.height))
                            }
                        }
                    }
                    Stepper(value: scaleBinding(def), in: Groesse.min...Groesse.max, step: Groesse.step) {
                        LabeledContent(Texte.einstGroesse, value: Texte.einstGroesseProzent(def.scale))
                    }
                }
            }
        } header: {
            Text(Texte.einstReiterWidgets)
        } footer: {
            note(Texte.einstWidgetsBeschreibung + " " + Texte.einstHoeheFestHinweis + " " + Texte.einstGroesseHinweis)
        }
    }

    private var info: some View {
        Section {
            HStack(spacing: 12) {
                Image(nsImage: NSApp.applicationIconImage).resizable().frame(width: 48, height: 48)
                VStack(alignment: .leading, spacing: 2) {
                    Text(AppInfo.name).font(.headline)
                    Text(Texte.einstInfoVersion(AppInfo.version)).font(.caption).foregroundStyle(.secondary)
                }
            }
            note(AppInfo.about)
            note(AppInfo.unofficial)
            note(AppInfo.noTracking)
            accentLink(Texte.einstLinkWebsite, AppInfo.website)
            accentLink(Texte.einstLinkAnleitung, AppInfo.guide("mac"))
            accentLink(Texte.einstLinkQuelltext, AppInfo.source)
            accentLink(Texte.einstLinkProblemMelden, AppInfo.issues)
            accentLink(AppInfo.deviceLinkText, AppInfo.deviceLink(system: "macOS"))
            note(AppInfo.licenseLine)
            DisclosureGroup(AppInfo.licenseLink) {
                Text(AppInfo.licenseText).font(.caption).textSelection(.enabled)
                    .fixedSize(horizontal: false, vertical: true)
            }
        } header: {
            Text(Texte.einstInfoTitel)
        }
    }

    private var troubleshooting: some View {
        Section {
            note(AppInfo.debugExplanation)
            Text(AppInfo.debugInfo(system: "macOS")).font(.system(.caption, design: .monospaced)).textSelection(.enabled)
            Button(model.copied ? AppInfo.copied : Texte.einstKopieren) { model.copyDebugInfo() }
            note(AppInfo.diagnoseExplanation)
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
            Text(Texte.einstFehlerbehandlungTitel)
        }
    }

}

/** Rotstift der Gestaltung (`cancel`), passend zum hellen oder dunklen Fenster. */
private let errorColor = Color(nsColor: NSColor(name: nil) { appearance in
    let dark = appearance.bestMatch(from: [.aqua, .darkAqua]) == .darkAqua
    return NSColor(Color(rgb: dark ? Tokens.dark.cancel : Tokens.light.cancel))
})

/** `tinte` (in beiden Designs gleich): Fläche des gefüllten Standardknopfs („Speichern“); weißer Text darauf hat 7,9:1, auf dem hellen `accent` des dunklen Modus nur etwa 2,4:1. */
private let buttonTint = Color(rgb: Tokens.tinte)

/**
 * `accent`, hell (#2B45D4, gleich `tinte`) und dunkel (#8EA0FF): Links und der Tint der Bedienelemente
 * (Schalter, Pfeile, Auswahl); der gefüllte Standardknopf nimmt dagegen `buttonTint`. `tinte` selbst hat als
 * Text oder Zeichen auf dem dunklen Grund nur 2,4:1.
 */
private let controlAccent = Color(nsColor: NSColor(name: nil) { appearance in
    let dark = appearance.bestMatch(from: [.aqua, .darkAqua]) == .darkAqua
    return NSColor(Color(rgb: dark ? Tokens.dark.accent : Tokens.light.accent))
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
                Section(Texte.einstSchuleTitel) {
                    HStack {
                        TextField(Texte.einstSchuleTitel, text: $search, prompt: Text(Texte.einstSchuleSuchePlatzhalter)).labelsHidden()
                            .disableAutocorrection(true).onSubmit(doSearch)
                        Button(Texte.einstSuchen, action: doSearch).disabled(busy || search.trimmed.count < 3)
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
                    TextField(Texte.einstServer, text: $form.server, prompt: Text(Texte.einstServerPlatzhalter))
                        .disableAutocorrection(true).onSubmit { form.parseServerField() }
                    TextField(Texte.einstLoginName, text: $form.school).disableAutocorrection(true)
                    TextField(Texte.einstBenutzername, text: $form.user).disableAutocorrection(true).textContentType(.username)
                    SecureField(Texte.passwort, text: $form.password, prompt: Text(form.id == nil ? "" : Texte.einstPasswortUnveraendert))
                        .textContentType(.password)
                    TextField(Texte.einstKlasse, text: $form.className, prompt: Text(Texte.einstKlassePlatzhalter)).disableAutocorrection(true)
                } footer: {
                    note(Texte.einstAnmeldungBeschreibung + " " + Texte.einstAdresseEinfuegenHinweis + " " + Texte.einstKlasseHinweis + " " + Texte.einstSsoHinweis)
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
                if form.id != nil { Button(Texte.einstZugangEntfernen, role: .destructive) { confirmRemove = true } }
                Spacer()
                if busy { ProgressView().controlSize(.small) }
                Button(Texte.einstVerbindungTesten, action: doTest).disabled(busy)
                Button(Texte.einstAbbrechen, role: .cancel) { dismiss() }.keyboardShortcut(.cancelAction)
                Button(Texte.speichern, action: doSave).keyboardShortcut(.defaultAction).tint(buttonTint).disabled(busy)
            }
            .padding(12)
        }
        .frame(width: 500, height: 600)
        .tint(controlAccent)
        .confirmationDialog(Texte.einstZugangEntfernenFrage(form.user), isPresented: $confirmRemove) {
            Button(Texte.einstEntfernen, role: .destructive, action: doRemove)
        } message: {
            Text(Texte.einstZugangEntfernenDetail)
        }
    }

    private func show(_ text: String, error: Bool) {
        message = text
        failed = error
    }

    /** Netzzugriffe außerhalb des Haupt-Threads; im Demo-Betrieb gar nicht. */
    private func inBackground<T>(_ work: @escaping () throws -> T, _ done: @escaping (Result<T, Error>) -> Void) {
        if model.demo {
            show(Texte.macDemoNichtMoeglich, error: true)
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
        show(Texte.einstSucheLaeuft, error: false)
        inBackground({ try Untis.searchSchools(q) }) { result in
            switch result {
            case .success(let list):
                results = list
                show(list.isEmpty ? Texte.schuleKeineGefunden : Texte.schuleTreffer(list.count) + " – " + Texte.hinweisTrefferWaehlen, error: list.isEmpty)
            case .failure(let e):
                results = []
                show(AccountForm.message(e), error: true)
            }
        }
    }

    private func pick(_ s: SchoolInfo) {
        form.pick(s)
        results = []
        show(Texte.einstSchuleAusgewaehlt(s.displayName) + " " + Texte.hinweisZugangsdatenEintragen, error: false)
    }

    private func doTest() {
        form.parseServerField()
        let input = form
        let store = model.store
        show(Texte.einstVerbinde, error: false)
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
        if model.demo { return show(Texte.macDemoNichtMoeglich, error: true) }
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
                    TextField(Texte.einstAnzeigename, text: $alias, prompt: Text(original))
                    TextField(Texte.einstGeburtstag, text: $birthday, prompt: Text(Texte.einstGeburtstagPlatzhalter))
                    if !valid { Text(Texte.einstGeburtstagUngueltig).foregroundStyle(errorColor).font(.caption) }
                } header: {
                    Text(original)
                } footer: {
                    note(Texte.einstKindHinweis)
                }
            }
            .formStyle(.grouped)
            Divider()
            HStack {
                Spacer()
                Button(Texte.einstAbbrechen, role: .cancel) { dismiss() }.keyboardShortcut(.cancelAction)
                Button(Texte.speichern) {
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
            w.title = Texte.einstFenstertitel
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
    main.addItem(menu(Texte.appNameKurz, [(Texte.menueBeenden, #selector(NSApplication.terminate(_:)), "q")]))
    main.addItem(menu(Texte.menueBearbeiten, [
        (Texte.menueWiderrufen, Selector(("undo:")), "z"),
        (Texte.menueWiederholen, Selector(("redo:")), "Z"),
        (Texte.menueAusschneiden, #selector(NSText.cut(_:)), "x"),
        (Texte.einstKopieren, #selector(NSText.copy(_:)), "c"),
        (Texte.menueEinsetzen, #selector(NSText.paste(_:)), "v"),
        (Texte.menueAllesAuswaehlen, #selector(NSText.selectAll(_:)), "a"),
    ]))
    main.addItem(menu(Texte.menueFenster, [(Texte.menueSchliessen, #selector(NSWindow.performClose(_:)), "w")]))
    NSApp.mainMenu = main
}
#endif
