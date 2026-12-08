import SwiftUI
import WidgetKit

@main
struct StundenplanApp: App {
    @StateObject private var model = AppModel()
    @Environment(\.scenePhase) private var phase
    @Environment(\.openURL) private var openURL

    var body: some Scene {
        WindowGroup {
            ContentView()
                .environmentObject(model)
                .tint(Brand.accent)
                .onOpenURL(perform: handle)
        }
        .onChange(of: phase) { _, p in
            guard p == .active else { return }
            model.reload()
            Task { await model.refresh(force: false) }
        }
    }

    /** stundenplan://open?account=<id> (Eintrag im Widget) → WebUntis dieses Zugangs; die Untis-App übernimmt den Link, falls sie ihn kennt. */
    private func handle(_ url: URL) {
        guard url.scheme == "stundenplan", url.host == "open" else { return }
        let id = URLComponents(url: url, resolvingAgainstBaseURL: false)?.queryItems?.first { $0.name == "account" }?.value
        guard let acc = model.config.account(id), acc.isComplete, let web = URL(string: Untis.webUrl(acc.server, acc.school)) else { return }
        openURL(web)
    }
}

/** Zustand der App: Einstellungen und zuletzt geladene Daten aus dem gemeinsamen Speicher. */
@MainActor
final class AppModel: ObservableObject {
    @Published private(set) var config = Phone.store.loadConfig()
    @Published private(set) var data: [String: AccountData] = [:]
    @Published var refreshing = false
    /** Meldung zu Einstellungen, die sich nicht lesen oder speichern ließen (RFB-11). */
    @Published var problem: String?

    init() { reload() }

    func reload() {
        config = Phone.store.loadConfig()
        if !Phone.store.isAvailable { problem = Texte.einstSpeicherNichtVerfuegbar }
        else if config.accounts.isEmpty, let note = Phone.store.setAsideNote { problem = note }   // beschädigte Datei zur Seite gelegt
        data = Dictionary(uniqueKeysWithValues: config.accounts.map { ($0.id, Phone.store.loadData($0)) })
    }

    func save(_ f: (inout Config) -> Void) {
        do { try Phone.store.updateConfig(f); problem = nil } catch { problem = error.localizedDescription }
        reload()
        WidgetCenter.shared.reloadAllTimelines()
    }

    func refresh(force: Bool) async {
        if !config.isComplete || refreshing { return }
        refreshing = true
        await Phone.refresh(force: force)
        refreshing = false
        reload()
    }

    /**
     * Diagnose aller Zugänge als Text im gemeinsamen Format (SI-7: nur anonymisierte Antworten, nie Passwort,
     * Token oder Sitzungsschlüssel). Außerhalb des Haupt-Threads und nie gleichzeitig mit einem Abruf.
     */
    func diagnose() async -> String {
        return await Task.detached(priority: .userInitiated) { Phone.refresher.diagnose() }.value
    }

    var views: [AccountView] { config.complete.map { AccountView(id: $0.id, user: $0.user, data: data[$0.id] ?? AccountData()) } }

    var kids: [Kid] { Present.allKids(views, config.aliases) }
}
