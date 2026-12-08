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
    @Published private(set) var config = Store.loadConfig()
    @Published private(set) var data: [String: AccountData] = [:]
    @Published var refreshing = false

    init() { reload() }

    func reload() {
        config = Store.loadConfig()
        data = Dictionary(uniqueKeysWithValues: config.accounts.map { ($0.id, Store.loadData($0)) })
    }

    func save(_ f: (inout Config) -> Void) {
        Store.updateConfig(f)
        reload()
        WidgetCenter.shared.reloadAllTimelines()
    }

    func refresh(force: Bool) async {
        if !config.isComplete || refreshing { return }
        refreshing = true
        await Refresher.refresh(force: force)
        refreshing = false
        reload()
    }

    /**
     * Diagnose aller Zugänge als Text im gemeinsamen Format (SI-7: nur anonymisierte Antworten, nie Passwort,
     * Token oder Sitzungsschlüssel). Außerhalb des Haupt-Threads und nie gleichzeitig mit einem Abruf.
     */
    func diagnose() async -> String {
        let accounts = config.complete
        return await Task.detached(priority: .userInitiated) {
            Store.exclusive { () -> String in
                let ids = IdTable()   // Ersatznummern der Kennungen für den ganzen Bericht (SI-7)
                let entries = accounts.enumerated().map { i, acc -> DiagnoseAccount in
                    Diagnose.run(index: i + 1, server: acc.server, school: acc.school, user: acc.user,
                                 password: Store.password(acc.id), className: acc.className, ids: ids)
                }
                return Diagnose.report(accounts: entries)
            }
        }.value
    }

    var views: [AccountView] { config.complete.map { AccountView(id: $0.id, user: $0.user, data: data[$0.id] ?? AccountData()) } }

    var kids: [Kid] { Present.allKids(views, config.aliases) }
}
