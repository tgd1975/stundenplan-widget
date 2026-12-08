import SwiftUI
import WidgetKit

/** Einen Zugang anlegen, ändern, testen oder entfernen (wie AccountActivity auf Android). */
struct AccountEditView: View {
    @EnvironmentObject private var model: AppModel
    @Environment(\.dismiss) private var dismiss

    let accountId: String?

    @State private var search = ""
    @State private var results: [SchoolInfo] = []
    @State private var server = ""
    @State private var school = ""
    @State private var user = ""
    @State private var password = ""
    @State private var klasse = ""
    @State private var status = ""
    @State private var statusError = false
    @State private var busy = false
    @State private var confirmRemove = false
    @State private var loaded = false
    /** Ergebnis von „Verbindung testen“ – wird beim Speichern übernommen, wenn die Eingaben gleich sind. */
    @State private var tested: (key: String, password: String, data: AccountData)?

    var body: some View {
        Form {
            Section {
                HStack {
                    TextField("Name oder Ort der Schule", text: $search)
                        .autocorrectionDisabled()
                        .submitLabel(.search)
                        .onSubmit(doSearch)
                    Button("Suchen", action: doSearch).disabled(busy || search.trimmed.count < 3)
                }
                ForEach(results) { s in
                    Button { pick(s) } label: {
                        VStack(alignment: .leading, spacing: 2) {
                            Text(s.displayName).foregroundStyle(.primary)
                            if !s.address.isEmpty { Text(s.address).font(.caption).foregroundStyle(.secondary) }
                        }
                    }
                }
            } header: {
                Text("Schule suchen")
            }

            Section {
                TextField("Server, z. B. nessa.webuntis.com", text: $server)
                    .textInputAutocapitalization(.never).autocorrectionDisabled().keyboardType(.URL)
                    .onSubmit(parseServerField)
                TextField("Schulname (Login-Name)", text: $school)
                    .textInputAutocapitalization(.never).autocorrectionDisabled()
            } header: {
                Text("Server und Schule")
            } footer: {
                Text("Wird bei der Suche ausgefüllt. Die Adresse aus dem Browser (…/WebUntis/?school=…) kann auch komplett unter „Server“ eingefügt werden.")
            }

            Section {
                TextField("Benutzername", text: $user)
                    .textInputAutocapitalization(.never).autocorrectionDisabled().textContentType(.username)
                SecureField("Passwort", text: $password).textContentType(.password)
                TextField("Klasse (optional, z. B. 5a)", text: $klasse)
                    .textInputAutocapitalization(.never).autocorrectionDisabled()
            } header: {
                Text("Anmeldung")
            } footer: {
                Text("Klasse nur eintragen, wenn die Schule den persönlichen Stundenplan sperrt – dann wird der Klassenplan gezeigt. Schulen mit reiner SSO-Anmeldung (Microsoft, Google, IServ) werden nicht unterstützt.")
            }

            if !status.isEmpty || busy {
                Section {
                    HStack(alignment: .top) {
                        if busy { ProgressView().padding(.trailing, 4) }
                        Text(status).font(.callout).foregroundStyle(statusError ? Brand.cancel : Color.primary)
                    }
                }
            }

            Section {
                Button("Verbindung testen", action: doTest).disabled(busy)
                Button("Speichern", action: doSave).fontWeight(.semibold).disabled(busy)
            }

            if accountId != nil {
                Section {
                    Button("Zugang entfernen", role: .destructive) { confirmRemove = true }
                }
            }
        }
        .navigationTitle(accountId == nil ? "Zugang hinzufügen" : "Zugang ändern")
        .navigationBarTitleDisplayMode(.inline)
        .onAppear(perform: load)
        .confirmationDialog("Zugang entfernen?", isPresented: $confirmRemove, titleVisibility: .visible) {
            Button("Entfernen", role: .destructive, action: doRemove)
        } message: {
            Text("Der Zugang wird von diesem Gerät entfernt. Widgets mit einem Kind dieses Zugangs zeigen danach einen Hinweis.")
        }
    }

    // ------------------------------------------------------------------ Aktionen

    private func load() {
        guard !loaded else { return }
        loaded = true
        guard let acc = model.config.account(accountId) else { return }
        server = acc.server
        school = acc.school
        user = acc.user
        klasse = acc.className
        password = Store.password(acc.id)
    }

    private func setStatus(_ text: String, error: Bool) {
        status = text
        statusError = error
    }

    private func parseServerField() {
        let raw = server.trimmed
        if raw.isEmpty { return }
        let s = Untis.schoolFromUrl(raw)
        if !s.isEmpty { school = s }
        let norm = Untis.normalizeServer(raw)
        if !norm.isEmpty { server = norm.hasPrefix("https://") ? String(norm.dropFirst(8)) : norm }
    }

    private func collect() -> Account {
        parseServerField()
        return Account(id: accountId ?? "", server: server.trimmed, school: school.trimmed, user: user.trimmed, className: klasse.trimmed)
    }

    private func doSearch() {
        let q = search
        if q.trimmed.count < 3 { return }
        busy = true
        setStatus("Suche …", error: false)
        Task {
            let res = await Task.detached { Result { try Untis.searchSchools(q) } }.value
            busy = false
            switch res {
            case .success(let list):
                results = list
                setStatus(list.isEmpty ? "Keine Schule gefunden." : "\(list.count) Treffer – bitte antippen.", error: list.isEmpty)
            case .failure(let e):
                results = []
                setStatus(e.localizedDescription, error: true)
            }
        }
    }

    private func pick(_ s: SchoolInfo) {
        let srv = s.serverUrl.isEmpty ? s.server : Untis.normalizeServer(s.serverUrl)
        server = srv.hasPrefix("https://") ? String(srv.dropFirst(8)) : srv
        school = s.loginName
        results = []
        setStatus("Ausgewählt: \(s.displayName). Jetzt Benutzername und Passwort eintragen.", error: false)
    }

    private func doTest() {
        let acc = collect()
        let pw = password
        if !acc.isComplete {
            setStatus("Bitte Server, Schulname und Benutzername ausfüllen.", error: true)
            return
        }
        busy = true
        setStatus("Verbinde …", error: false)
        Task {
            let res = await Task.detached {
                Result { try Untis.fetchAccount(acc.server, acc.school, acc.user, pw, className: acc.className) }
            }.value
            busy = false
            switch res {
            case .success(let data):
                tested = (acc.cacheKey, pw, data)
                setStatus(summary(data), error: !data.error.isEmpty)
            case .failure(let e):
                tested = nil
                setStatus(e.localizedDescription, error: true)
            }
        }
    }

    /** Gefundene Kinder und welche Bereiche verfügbar sind. */
    private func summary(_ data: AccountData) -> String {
        var s = "Verbindung OK."
        for cd in data.children {
            let entries = cd.classreg.filter { $0.kind == "entry" }.count
            let absences = cd.classreg.count - entries
            s += "\n\n✓ \(cd.child.name) (\(cd.child.className.ifEmpty("Klasse ?"))): \(cd.lessons.count) Stunden, " +
                "\(cd.homework.count) Hausübungen, \(cd.exams.count) Tests, \(entries) Klassenbucheinträge, \(absences) Abwesenheiten"
            if !cd.errors.isEmpty {
                s += "\n   nicht verfügbar – " + cd.errors.sorted { $0.key < $1.key }
                    .map { "\(Rules.sectionTitles[$0.key] ?? $0.key): \($0.value)" }.joined(separator: "; ")
            }
        }
        s += "\n\n" + (data.messagesError.isEmpty ? "✓ \(data.messages.count) Mitteilungen/Nachrichten"
                                                 : "Mitteilungen nicht verfügbar – \(data.messagesError)")
        if !data.error.isEmpty { s += "\n\n⚠ " + data.error }
        return s
    }

    private func doSave() {
        let input = collect()
        let pw = password
        if !input.isComplete {
            setStatus("Bitte Server, Schulname und Benutzername ausfüllen.", error: true)
            return
        }
        let address = Untis.normalizeServer(input.server)
        if !address.isEmpty && !Untis.urlAllowed(address) {
            setStatus(Untis.httpsOnly, error: true)
            return
        }
        let cfg = Store.loadConfig()
        let old = cfg.account(accountId)
        var acc = input
        acc.id = old?.id ?? Store.newAccountId(cfg)
        let oldPassword = old.map { Store.password($0.id) }
        Store.saveAccount(acc, password: pw)
        var needsFetch = false
        if old == nil || old!.cacheKey != acc.cacheKey || oldPassword != pw {
            // neue Zugangsdaten: alten Stand (und ggf. „Passwort falsch“) verwerfen
            Store.deleteData(acc.id)
            if let t = tested, t.key == acc.cacheKey, t.password == pw, !t.data.children.isEmpty {
                Store.saveData(acc, t.data)
            } else {
                needsFetch = true
            }
        }
        model.reload()
        WidgetCenter.shared.reloadAllTimelines()
        if needsFetch {
            let a = acc
            Task {
                _ = await Task.detached { Store.exclusive { Refresher.fetch(a) } }.value
                model.reload()
                WidgetCenter.shared.reloadAllTimelines()
            }
        }
        dismiss()
    }

    private func doRemove() {
        guard let id = accountId else { return }
        Store.removeAccount(id)
        model.reload()
        WidgetCenter.shared.reloadAllTimelines()
        dismiss()
    }
}
