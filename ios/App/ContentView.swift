import SwiftUI
import WidgetKit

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

    private static let docs = URL(string: "https://tgd1975.github.io/stundenplan-widget/anleitung/iphone/")!

    var body: some View {
        NavigationStack(path: $path) {
            List {
                accounts
                if !model.kids.isEmpty { kids }
                display
                design
                widgets
                info
            }
            .navigationTitle("Stundenplan")
            .refreshable { await model.refresh(force: true) }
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
        if !d.error.isEmpty { return Text("⚠ " + d.error).foregroundColor(.red) }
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
            Text("Anzeigename und Geburtstag (für die Ballons im Design „Jahreszeiten & Feste“).")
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

    private var design: some View {
        Section {
            Picker("Design", selection: binding(\.theme.theme)) {
                Text("Standard").tag("standard")
                Text("Jahreszeiten & Feste").tag("saisonal")
                ForEach(Feste.colorThemes, id: \.key) { t in
                    Text(t.name).tag(t.key)
                }
            }
            if model.config.theme.theme == "saisonal" {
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
            }
        } header: {
            Text("Design")
        } footer: {
            Text("Jahreszeiten färben Hintergrund und Akzent der Widgets. Dazu ist höchstens ein Fest wählbar; an Geburtstagen gibt es Ballons, zu Silvester und Neujahr ein Feuerwerk.")
        }
    }

    private var widgets: some View {
        Section {
            NavigationLink(value: Route.preview) { Label("Vorschau der Widgets", systemImage: "rectangle.3.group") }
        } header: {
            Text("Widgets")
        } footer: {
            Text("Hinzufügen: auf dem Home-Bildschirm lange auf eine freie Stelle drücken → „Bearbeiten“ → „Widget hinzufügen“ → „Stundenplan“. Kind (beim Sammelwidget auch die Reiter) wählen: lange auf das Widget drücken → „Widget bearbeiten“.")
        }
    }

    private var info: some View {
        Section {
            LabeledContent("Datenaustausch mit Widgets", value: Store.isShared ? "OK" : "nicht verfügbar")
            Link("Anleitung und Hilfe", destination: Self.docs)
            LabeledContent("Version", value: Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? "?")
        } header: {
            Text("Info")
        } footer: {
            Text(Store.isShared
                 ? "Inoffizielles Projekt, nicht mit der Untis GmbH verbunden. Keine Werbung, kein Tracking, keine Server außer WebUntis."
                 : "Die Widgets können die Daten der App nicht lesen (App Group fehlt). Bitte die App mit AltStore installieren – siehe Anleitung.")
        }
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
                if !birthdayValid { Text("Bitte als TT.MM. oder TT.MM.JJJJ eingeben.").foregroundStyle(.red).font(.caption) }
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
