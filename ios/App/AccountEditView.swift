import SwiftUI
import WidgetKit

/** Einen Zugang anlegen, ändern, testen oder entfernen (wie AccountActivity auf Android). */
struct AccountEditView: View {
    @EnvironmentObject private var model: AppModel
    @Environment(\.dismiss) private var dismiss

    let accountId: String?

    @State private var search = ""
    @State private var results: [SchoolInfo] = []
    @State private var form = AccountForm()
    @State private var status = ""
    @State private var statusError = false
    @State private var busy = false
    @State private var confirmRemove = false
    @State private var loaded = false
    /** Ergebnis von „Verbindung testen“ – wird beim Speichern übernommen, wenn die Eingaben gleich sind. */
    @State private var tested: AccountForm.Tested?

    var body: some View {
        Form {
            Section {
                HStack {
                    TextField(Texte.einstSchuleSuchePlatzhalter, text: $search)
                        .autocorrectionDisabled()
                        .submitLabel(.search)
                        .onSubmit(doSearch)
                    Button(Texte.einstSuchen, action: doSearch).disabled(busy || search.trimmed.count < 3)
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
                Text(Texte.einstSchuleTitel)
            }

            Section {
                TextField(Texte.einstServerPlatzhalter, text: $form.server)
                    .textInputAutocapitalization(.never).autocorrectionDisabled().keyboardType(.URL)
                    .onSubmit { form.parseServerField() }
                TextField(Texte.einstLoginName, text: $form.school)
                    .textInputAutocapitalization(.never).autocorrectionDisabled()
            } header: {
                Text(Texte.einstServerSchuleTitel)
            } footer: {
                Text(Texte.einstServerSchuleHinweis)
            }

            Section {
                TextField(Texte.einstBenutzername, text: $form.user)
                    .textInputAutocapitalization(.never).autocorrectionDisabled().textContentType(.username)
                SecureField(Texte.passwort, text: $form.password, prompt: Text(form.id == nil ? "" : Texte.einstPasswortUnveraendert)).textContentType(.password)
                TextField(Texte.einstKlassePlatzhalter, text: $form.className)
                    .textInputAutocapitalization(.never).autocorrectionDisabled()
            } header: {
                Text(Texte.einstAnmeldungTitel)
            } footer: {
                Text(Texte.einstKlasseHinweis + " " + Texte.einstSsoHinweis)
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
                Button(Texte.einstVerbindungTesten, action: doTest).disabled(busy)
                Button(Texte.speichern, action: doSave).fontWeight(.semibold).disabled(busy)
            }

            if accountId != nil {
                Section {
                    Button(Texte.einstZugangEntfernen, role: .destructive) { confirmRemove = true }
                }
            }
        }
        .navigationTitle(accountId == nil ? Texte.einstZugangHinzufuegenTitel : Texte.einstZugangAendernTitel)
        .navigationBarTitleDisplayMode(.inline)
        .onAppear(perform: load)
        .confirmationDialog(Texte.einstZugangEntfernenTitel, isPresented: $confirmRemove, titleVisibility: .visible) {
            Button(Texte.einstEntfernen, role: .destructive, action: doRemove)
        } message: {
            Text(Texte.einstZugangEntfernenHinweis)
        }
    }

    // ------------------------------------------------------------------ Aktionen

    private func load() {
        guard !loaded else { return }
        loaded = true
        // Das Passwort wird nicht angezeigt und dafür auch nicht gelesen; leer = unverändert (wie am Mac).
        if let acc = model.config.account(accountId) { form = AccountForm(acc) }
    }

    private func setStatus(_ text: String, error: Bool) {
        status = text
        statusError = error
    }

    private func doSearch() {
        let q = search
        if q.trimmed.count < 3 { return }
        busy = true
        setStatus(Texte.einstSucheLaeuft, error: false)
        Task {
            let res = await Task.detached { Result { try Untis.searchSchools(q) } }.value
            busy = false
            switch res {
            case .success(let list):
                results = list
                setStatus(list.isEmpty ? Texte.schuleKeineGefunden : Texte.schuleTreffer(list.count) + " – " + Texte.hinweisTrefferWaehlen, error: list.isEmpty)
            case .failure(let e):
                results = []
                setStatus(e.localizedDescription, error: true)
            }
        }
    }

    private func pick(_ s: SchoolInfo) {
        form.pick(s)
        results = []
        setStatus(Texte.einstSchuleAusgewaehlt(s.displayName) + " " + Texte.hinweisZugangsdatenEintragen, error: false)
    }

    private func doTest() {
        form.parseServerField()
        let input = form
        busy = true
        setStatus(Texte.einstVerbinde, error: false)
        Task {
            // wartet auf einen laufenden Abruf (App oder Widget): nur eine Sitzung je Konto (RFB-7)
            let res = await Task.detached { Result { try input.test(Phone.store) } }.value
            busy = false
            switch res {
            case .success(let t):
                tested = t
                setStatus(AccountForm.summary(t.data), error: !t.data.error.isEmpty)
            case .failure(let e):
                tested = nil
                setStatus(AccountForm.message(e), error: true)
            }
        }
    }

    private func doSave() {
        let hadAccount = form.id.flatMap { model.config.account($0) }
        do {
            let acc = try form.save(Phone.store, tested: tested)
            // neue Zugangsdaten ohne gültiges Testergebnis: gleich laden
            let needsFetch = Phone.store.loadData(acc).children.isEmpty && (hadAccount?.cacheKey != acc.cacheKey || !form.password.isEmpty || hadAccount == nil)
            model.reload()
            WidgetCenter.shared.reloadAllTimelines()
            if needsFetch {
                Task {
                    _ = await Task.detached { Phone.refresher.fetchNow(acc) }.value
                    model.reload()
                    WidgetCenter.shared.reloadAllTimelines()
                }
            }
            dismiss()
        } catch {
            setStatus(AccountForm.message(error), error: true)
        }
    }

    private func doRemove() {
        guard let id = form.id else { return }
        do { try Phone.store.removeAccount(id) } catch { setStatus(AccountForm.message(error), error: true); return }
        model.reload()
        WidgetCenter.shared.reloadAllTimelines()
        dismiss()
    }
}
