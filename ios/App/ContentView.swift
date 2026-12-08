import SwiftUI
import WidgetKit
import UIKit

enum Route: Hashable {
    case account(String)
    case newAccount
    case kid(String)
    case preview
}

/** Startseite = Einstellungen: Zugänge, Kinder, Anzeige, Design, Widgets. */
struct ContentView: View {
    @EnvironmentObject private var model: AppModel
    @State private var path: [Route] = ProcessInfo.processInfo.arguments.contains("-preview") ? [.preview] : []

    @State private var diagnosing = false
    @State private var diagnoseNote = ""
    @State private var diagnoseFailed = false
    @State private var copied = false
    @State private var sharedFile: SharedFile?

    var body: some View {
        NavigationStack(path: $path) {
            List {
                if let problem = model.problem {
                    Section { Text(problem).foregroundStyle(Brand.cancel) }
                }
                accounts
                if !model.kids.isEmpty { kids }
                display
                design
                widgets
                info
                troubleshooting
            }
            .navigationTitle(Texte.appNameKurz)
            .refreshable { await model.refresh(force: true) }
            .sheet(item: $sharedFile, onDismiss: removeDiagnosisFile) { file in
                ShareSheet(url: file.url)
            }
            .navigationDestination(for: Route.self) { route in
                switch route {
                case .account(let id): AccountEditView(accountId: id)
                case .newAccount: AccountEditView(accountId: nil)
                case .kid(let key): KidEditView(key: key)
                case .preview: PreviewView()
                }
            }
        }
    }

    // ------------------------------------------------------------------ Abschnitte

    private var accounts: some View {
        Section {
            ForEach(model.config.accounts) { acc in
                NavigationLink(value: Route.account(acc.id)) {
                    VStack(alignment: .leading, spacing: 2) {
                        Text(acc.label)
                        accountStatus(acc).font(.caption)
                    }
                }
            }
            NavigationLink(value: Route.newAccount) { Label(Texte.einstZugangHinzufuegenTitel, systemImage: "plus.circle") }
            if model.config.isComplete {
                Button {
                    Task { await model.refresh(force: true) }
                } label: {
                    Label(model.refreshing ? Texte.statusAktualisiere : Texte.einstJetztAktualisieren, systemImage: "arrow.clockwise")
                }
                .disabled(model.refreshing)
            }
        } header: {
            Text(Texte.einstReiterZugaenge)
        } footer: {
            Text(Texte.einstZugaengeBeschreibung + " " + Texte.einstZugangsdatenLokal)
        }
    }

    private func accountStatus(_ acc: Account) -> Text {
        let d = model.data[acc.id] ?? AccountData()
        if !d.error.isEmpty { return Text(Texte.fehlerZeile(d.error)).foregroundColor(Brand.cancel) }
        if d.fetchedAt == 0 { return Text(Texte.zugangKeineDaten).foregroundColor(.secondary) }
        let names = d.children.map { $0.child.name }.joined(separator: ", ")
        return Text(Texte.einstZugangStatus(Present.status([AccountView(id: acc.id, user: acc.user, data: d)], .now, false), names)).foregroundColor(.secondary)
    }

    private var kids: some View {
        Section {
            ForEach(model.kids, id: \.key) { k in
                NavigationLink(value: Route.kid(k.key)) {
                    LabeledContent(k.name) {
                        Text([k.data.child.className, model.config.birthdays[k.key].map { "🎂 \($0)" } ?? ""]
                            .filter { !$0.isEmpty }.joined(separator: " · "))
                    }
                }
            }
        } header: {
            Text(Texte.einstReiterKinder)
        } footer: {
            Text(Texte.einstKinderBeschreibung)
        }
    }

    private func binding<T>(_ kp: WritableKeyPath<Config, T>) -> Binding<T> {
        Binding(get: { model.config[keyPath: kp] }, set: { v in model.save { $0[keyPath: kp] = v } })
    }

    /** Auswahl für das Abrufintervall; ein anderer gespeicherter Wert (frei von 5 bis 240 Minuten) bleibt angezeigt. */
    private var refreshChoices: [Int] {
        Array(Set([15, 30, 60, 120, 240] + [model.config.refreshMinutes])).sorted()
    }

    private var display: some View {
        Section(Texte.einstReiterAnzeige) {
            Toggle(Texte.einstKuerzelStattNamen, isOn: binding(\.shortNames))
            Toggle(Texte.einstLehrkraftAnzeigen, isOn: binding(\.showTeacher))
            Picker(Texte.einstNeuLadenMinuten, selection: binding(\.refreshMinutes)) {
                ForEach(refreshChoices, id: \.self) { m in
                    Text(m < 60 ? Texte.intervallMinuten(m) : (m == 60 ? Texte.intervallStuendlich : Texte.intervallStunden(m / 60))).tag(m)
                }
            }
        }
    }

    @ViewBuilder private var design: some View {
        Section {
            Picker(Texte.einstDesign, selection: binding(\.theme.theme)) {
                Text(Texte.designStandard).tag("standard")
                Text(Texte.designSaisonal).tag("saisonal")
                ForEach(Feste.colorThemes, id: \.key) { t in
                    Text(t.name).tag(t.key)
                }
            }
        } header: {
            Text(Texte.einstDesign)
        } footer: {
            Text(Texte.einstDesignHinweis)
        }
        Section {
            Picker(Texte.einstFest, selection: binding(\.theme.festival)) {
                Text(Texte.einstFestKeines).tag("")
                ForEach(Feste.festivals, id: \.self) { f in
                    Text(Feste.festivalNames[f] ?? f).tag(f)
                }
            }
            if model.config.theme.festival == "ramadan" {
                Stepper(value: binding(\.theme.islamicOffset), in: -2...2) {
                    let o = model.config.theme.islamicOffset
                    Text(Texte.einstRamadanStepper(o == 0 ? Texte.einstRamadanWieBerechnet : Texte.einstRamadanTage(abs(o), o > 0 ? "+\(o)" : "\(o)")))
                }
            }
        } header: {
            Text(Texte.einstFesteTitel)
        } footer: {
            Text(Texte.einstFesteBeschreibung)
        }
    }

    private var widgets: some View {
        Section {
            NavigationLink(value: Route.preview) { Label(Texte.iosVorschauWidgets, systemImage: "rectangle.3.group") }
        } header: {
            Text(Texte.einstReiterWidgets)
        } footer: {
            Text(Texte.hinweisWidgetHinzufuegen)
        }
    }

    private var info: some View {
        Section {
            HStack(spacing: 14) {
                AppIconView()
                VStack(alignment: .leading, spacing: 2) {
                    Text(AppInfo.name).font(.headline)
                    Text(Texte.einstInfoVersion(AppInfo.version)).font(.subheadline).foregroundStyle(.secondary)
                }
            }
            Text(AppInfo.about).font(.subheadline)
            Text(AppInfo.unofficial).font(.subheadline)
            Text(AppInfo.noTracking).font(.subheadline)
            Link(Texte.einstLinkWebsite, destination: AppInfo.website)
            Link(Texte.einstLinkAnleitung, destination: AppInfo.guide("iphone"))
            Link(Texte.einstLinkQuelltext, destination: AppInfo.source)
            Link(Texte.einstLinkProblemMelden, destination: AppInfo.issues)
            Link(AppInfo.deviceLinkText, destination: AppInfo.deviceLink(system: "iOS"))
            Text(AppInfo.licenseLine).font(.subheadline)
            DisclosureGroup(AppInfo.licenseLink) {
                Text(AppInfo.licenseText).font(.caption).textSelection(.enabled)
            }
            LabeledContent(Texte.iosDatenaustauschWidgets, value: Phone.isShared ? "OK" : Texte.iosDatenaustauschNichtVerfuegbar)
        } header: {
            Text(Texte.einstInfo)
        } footer: {
            if !Phone.isShared {
                Text(Texte.iosAppGroupFehlt)
            }
        }
    }

    private var troubleshooting: some View {
        Section {
            Text(AppInfo.debugExplanation).font(.footnote).foregroundStyle(.secondary)
            Text(AppInfo.debugInfo(system: "iOS")).font(.system(.footnote, design: .monospaced)).textSelection(.enabled)
            Button(copied ? AppInfo.copied : Texte.einstKopieren) { copyDebugInfo() }
            Text(AppInfo.diagnoseExplanation).font(.footnote).foregroundStyle(.secondary)
            // Reihenfolge wie unter Linux: Versionen, Kopieren, Erklärung, Status, Knopf
            if diagnosing { Text(AppInfo.diagnosing).font(.footnote).foregroundStyle(.secondary) }
            if !diagnoseNote.isEmpty {
                Text(diagnoseNote).font(.footnote).foregroundStyle(diagnoseFailed ? Brand.cancel : Color.primary)
            }
            Button(action: createDiagnosis) {
                HStack {
                    Text(AppInfo.diagnoseButton)
                    if diagnosing {
                        Spacer()
                        ProgressView()
                    }
                }
            }
            .disabled(diagnosing)
        } header: {
            Text(Texte.einstFehlerbehandlungTitel)
        }
    }

    private func copyDebugInfo() {
        UIPasteboard.general.string = AppInfo.debugInfo(system: "iOS")
        copied = true
        Task { @MainActor in
            try? await Task.sleep(nanoseconds: 2_000_000_000)
            copied = false
        }
    }

    /** Diagnose im Hintergrund erstellen und über den Teilen-Dialog anbieten. */
    private func createDiagnosis() {
        diagnoseFailed = false
        if !model.config.isComplete {
            diagnoseNote = AppInfo.noAccountForDiagnosis
            diagnoseFailed = true
            return
        }
        diagnosing = true
        diagnoseNote = ""
        Task { @MainActor in
            let text = await model.diagnose()
            do {
                let url = FileManager.default.temporaryDirectory.appendingPathComponent(AppInfo.diagnoseFile)
                try Data(text.utf8).write(to: url, options: [.atomic, .completeFileProtectionUntilFirstUserAuthentication])
                diagnoseNote = Diagnose.hint
                sharedFile = SharedFile(url: url)
            } catch {
                diagnoseNote = AppInfo.diagnoseFailed   // fest: nie Text der Ausnahme (SI-7)
                diagnoseFailed = true
            }
            diagnosing = false
        }
    }

    private func removeDiagnosisFile() {
        try? FileManager.default.removeItem(at: FileManager.default.temporaryDirectory.appendingPathComponent(AppInfo.diagnoseFile))
    }
}

/** Anzeigename und Geburtstag eines Kindes. */
struct KidEditView: View {
    @EnvironmentObject private var model: AppModel
    @Environment(\.dismiss) private var dismiss
    let key: String

    @State private var alias = ""
    @State private var birthday = ""

    private var kid: Kid? { model.kids.first { $0.key == key } }
    private var birthdayValid: Bool { birthday.isBlank || Feste.parseBirthday(birthday) != nil }

    var body: some View {
        Form {
            Section {
                TextField(kid?.data.child.name ?? Texte.einstAnzeigenamePlatzhalter, text: $alias)
            } header: {
                Text(Texte.einstAnzeigename)
            } footer: {
                Text(Texte.einstAnzeigenameHinweis(kid?.data.child.name ?? ""))
            }
            Section {
                TextField(Texte.einstGeburtstagPlatzhalter, text: $birthday).keyboardType(.numbersAndPunctuation)
                if !birthdayValid { Text(Texte.einstGeburtstagUngueltig).foregroundStyle(Brand.cancel).font(.caption) }
            } header: {
                Text(Texte.einstGeburtstag)
            } footer: {
                Text(Texte.einstGeburtstagBeschreibung)
            }
            Section {
                Button(Texte.speichern) {
                    model.save { c in
                        if alias.isBlank { c.aliases.removeValue(forKey: key) } else { c.aliases[key] = alias.trimmed }
                        if birthday.isBlank { c.birthdays.removeValue(forKey: key) } else { c.birthdays[key] = birthday.trimmed }
                    }
                    dismiss()
                }
                .disabled(!birthdayValid)
            }
        }
        .navigationTitle(kid?.name ?? Texte.einstKind)
        .onAppear {
            alias = model.config.aliases[key] ?? ""
            birthday = model.config.birthdays[key] ?? ""
        }
    }
}
