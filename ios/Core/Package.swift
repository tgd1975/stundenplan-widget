// swift-tools-version:5.9
//
// Datenkern der iPhone-App (Port von linux/untis.py bzw. android/…/core). Ohne UIKit/SwiftUI,
// damit er auch unter Linux baut und testet:  cd ios/Core && swift test
// App und Widgets (ios/project.yml) kompilieren dieselben Quelltexte direkt mit.
import PackageDescription

let package = Package(
    name: "StundenplanCore",
    platforms: [.iOS(.v17), .macOS(.v13)],
    products: [.library(name: "StundenplanCore", targets: ["StundenplanCore"])],
    targets: [
        .target(name: "StundenplanCore"),
        .testTarget(name: "StundenplanCoreTests", dependencies: ["StundenplanCore"]),
    ],
    swiftLanguageVersions: [.v5]
)
