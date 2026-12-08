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
            .navigationTitle("Stundenplan")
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
            NavigationLink(value: Route.newAccount) { Label("Zugang hinzufügen", systemImage: "plus.circle") }
            if model.config.isComplete {
                Button {
                    Task { await model.refresh(force: true) }
                } label: {
                    Label(model.refreshing ? "Aktualisiere …" : "Jetzt aktualisieren", systemImage: "arrow.clockwise")
                }
                .disabled(model.refreshing)
            }
        } header: {
            Text("Zugänge")
        } footer: {
            Text("Ein Schülerkonto liefert ein Kind, ein Eltern-Konto alle verknüpften Kinder. Die Zugangsdaten bleiben auf diesem Gerät.")
        }
    }

    private func accountStatus(_ acc: Account) -> Text {
        let d = model.data[acc.id] ?? AccountData()
        if !d.error.isEmpty { return Text("⚠ " + d.error).foregroundColor(Brand.cancel) }
        if d.fetchedAt == 0 { return Text("Noch nicht geladen").foregroundColor(.secondary) }
        let names = d.children.map { $0.child.name }.joined(separator: ", ")
        return Text("\(Present.status([AccountView(id: acc.id, user: acc.user, data: d)], .now, false)) · \(names)").foregroundColor(.secondary)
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
            Text("Kinder")
        } footer: {
            Text("Anzeigename und Geburtstag (für die Ballons).")
        }
    }

    private func binding<T>(_ kp: WritableKeyPath<Config, T>) -> Binding<T> {
        Binding(get: { model.config[keyPath: kp] }, set: { v in model.save { $0[keyPath: kp] = v } })
    }

    private var display: some View {
        Section("Anzeige") {
            Toggle("Kurze Fachnamen (M, D …)", isOn: binding(\.shortNames))
            Toggle("Lehrkraft anzeigen", isOn: binding(\.showTeacher))
            Picker("Aktualisieren", selection: binding(\.refreshMinutes)) {
                ForEach(Config.refreshChoices, id: \.self) { m in
                    Text(m < 60 ? "alle \(m) min" : (m == 60 ? "stündlich" : "alle \(m / 60) h")).tag(m)
                }
            }
        }
    }

    @ViewBuilder private var design: some View {
        Section {
            Picker("Design", selection: binding(\.theme.theme)) {
                Text("Standard").tag("standard")
                Text("Jahreszeiten").tag("saisonal")
                ForEach(Feste.colorThemes, id: \.key) { t in
                    Text(t.name).tag(t.key)
                }
            }
        } header: {
            Text("Design")
        } footer: {
            Text("Farben der Widgets.")
        }
        Section {
            Picker("Fest", selection: binding(\.theme.festival)) {
                Text("keines").tag("")
                ForEach(Feste.festivals, id: \.self) { f in
                    Text(Feste.festivalNames[f] ?? f).tag(f)
                }
            }
            if model.config.theme.festival == "ramadan" {
                Stepper(value: binding(\.theme.islamicOffset), in: -2...2) {
                    let o = model.config.theme.islamicOffset
                    Text("Ramadan und Zuckerfest: " + (o == 0 ? "wie berechnet" : (o > 0 ? "+\(o)" : "\(o)") + (abs(o) == 1 ? " Tag" : " Tage")))
                }
            }
        } header: {
            Text("Feste")
        } footer: {
            Text("Höchstens eines, es gilt zu jedem Design. Geburtstage (Ballons) sowie Silvester und Neujahr (Feuerwerk) erscheinen immer.")
        }
    }

    private var widgets: some View {
        Section {
            NavigationLink(value: Route.preview) { Label("Vorschau der Widgets", systemImage: "rectangle.3.group") }
        } header: {
            Text("Widgets")
        } footer: {
            Text("Hinzufügen: auf dem Home-Bildschirm lange auf eine freie Stelle drücken → „Bearbeiten“ → „Widget hinzufügen“ → „Stundenplan“. Kind (beim Sammelwidget auch Darstellung und Bereiche) wählen: lange auf das Widget drücken → „Widget bearbeiten“.")
        }
    }

    private var info: some View {
        Section {
            HStack(spacing: 14) {
                AppIconView()
                VStack(alignment: .leading, spacing: 2) {
                    Text(AppInfo.name).font(.headline)
                    Text("Version \(AppInfo.version)").font(.subheadline).foregroundStyle(.secondary)
                }
            }
            Text(AppInfo.about(platform: "iphone")).font(.subheadline)
            Text(AppInfo.unofficial).font(.subheadline)
            Text(AppInfo.noTracking).font(.subheadline)
            Link("Website", destination: AppInfo.website)
            Link("Anleitung für iPhone", destination: AppInfo.guide("iphone"))
            Link("Quelltext", destination: AppInfo.source)
            Link("Problem melden", destination: AppInfo.issues)
            Link(AppInfo.deviceLinkText, destination: AppInfo.deviceLink(system: "iOS"))
            Text(AppInfo.licenseLine).font(.subheadline)
            DisclosureGroup(AppInfo.licenseLink) {
                Text(AppInfo.licenseText).font(.caption).textSelection(.enabled)
            }
            LabeledContent("Datenaustausch mit Widgets", value: Store.isShared ? "OK" : "nicht verfügbar")
        } header: {
            Text("Info")
        } footer: {
            if !Store.isShared {
                Text("Die Widgets können die Daten der App nicht lesen (App Group fehlt). Bitte die App mit AltStore installieren – siehe Anleitung.")
            }
        }
    }

    private var troubleshooting: some View {
        Section {
            Text(AppInfo.debugExplanation).font(.footnote).foregroundStyle(.secondary)
            Text(AppInfo.debugInfo(system: "iOS")).font(.system(.footnote, design: .monospaced)).textSelection(.enabled)
            Button(copied ? AppInfo.copied : "Kopieren") { copyDebugInfo() }
            Text(AppInfo.diagnoseExplanation(platform: "iphone")).font(.footnote).foregroundStyle(.secondary)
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
            Text("Fehlerbehandlung")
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
                TextField(kid?.data.child.name ?? "Name", text: $alias)
            } header: {
                Text("Anzeigename")
            } footer: {
                Text("Leer = Name aus WebUntis (\(kid?.data.child.name ?? "")).")
            }
            Section {
                TextField("TT.MM. oder TT.MM.JJJJ", text: $birthday).keyboardType(.numbersAndPunctuation)
                if !birthdayValid { Text("Bitte als TT.MM. oder TT.MM.JJJJ eingeben.").foregroundStyle(Brand.cancel).font(.caption) }
            } header: {
                Text("Geburtstag")
            } footer: {
                Text("Am Geburtstag zeigt das Widget Ballons. Das Jahr ist freiwillig und wird nicht angezeigt.")
            }
            Section {
                Button("Speichern") {
                    model.save { c in
                        if alias.isBlank { c.aliases.removeValue(forKey: key) } else { c.aliases[key] = alias.trimmed }
                        if birthday.isBlank { c.birthdays.removeValue(forKey: key) } else { c.birthdays[key] = birthday.trimmed }
                    }
                    dismiss()
                }
                .disabled(!birthdayValid)
            }
        }
        .navigationTitle(kid?.name ?? "Kind")
        .onAppear {
            alias = model.config.aliases[key] ?? ""
            birthday = model.config.birthdays[key] ?? ""
        }
    }
}
