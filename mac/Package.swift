// swift-tools-version:5.9
//
// Mac-Fassung (konzepte/erledigt/mac.md). Baut ohne Xcode-Projekt, nur mit den Command Line Tools.
//
// Der Datenkern steckt als Verweis (Sources/StundenplanMac/Core → ../ios/Core/Sources/StundenplanCore)
// in der Bibliothek: Er hat keine öffentliche Schnittstelle, auch die iPhone-App übersetzt seine
// Quelltexte direkt mit. Alles ohne AppKit/SwiftUI/Security baut und testet auch unter Linux.
import PackageDescription

let package = Package(
    name: "StundenplanWidget",
    platforms: [.macOS(.v13)],
    targets: [
        .executableTarget(name: "StundenplanWidget", dependencies: ["StundenplanMac"]),
        .target(name: "StundenplanMac"),
        .testTarget(name: "StundenplanMacTests", dependencies: ["StundenplanMac"]),
    ],
    swiftLanguageVersions: [.v5]
)
