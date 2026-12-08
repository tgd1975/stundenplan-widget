import SwiftUI
import UIKit

/** Eine Datei, die der Teilen-Dialog anbietet (Diagnose). */
struct SharedFile: Identifiable {
    let url: URL
    var id: URL { url }
}

/** Teilen-Dialog des Systems (Sichern, AirDrop, Mail, …). */
struct ShareSheet: UIViewControllerRepresentable {
    let url: URL

    func makeUIViewController(context: Context) -> UIActivityViewController {
        let controller = UIActivityViewController(activityItems: [url], applicationActivities: nil)
        // Die Diagnose-Datei verschwindet, sobald der Dialog fertig ist (auch bei „Abbrechen“), nicht erst beim Schließen des Blatts.
        controller.completionWithItemsHandler = { _, _, _, _ in try? FileManager.default.removeItem(at: url) }
        return controller
    }

    func updateUIViewController(_ controller: UIActivityViewController, context: Context) {}
}

/** Das Symbol der App aus dem Bundle; ohne Treffer ein Kalender-Symbol. */
struct AppIconView: View {
    private static var image: UIImage? {
        if let icons = Bundle.main.object(forInfoDictionaryKey: "CFBundleIcons") as? [String: Any],
           let primary = icons["CFBundlePrimaryIcon"] as? [String: Any],
           let files = primary["CFBundleIconFiles"] as? [String],
           let name = files.last, let image = UIImage(named: name) {
            return image
        }
        return UIImage(named: "AppIcon")
    }

    var body: some View {
        Group {
            if let image = Self.image {
                Image(uiImage: image).resizable()
            } else {
                Image(systemName: "calendar").resizable().scaledToFit().padding(10)
            }
        }
        .frame(width: 56, height: 56)
        .clipShape(RoundedRectangle(cornerRadius: 13, style: .continuous))
        .accessibilityHidden(true)
    }
}
