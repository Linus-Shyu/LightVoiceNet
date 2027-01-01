// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "LightVoice",
    platforms: [
        .macOS(.v13)
    ],
    products: [
        .executable(name: "LightVoice", targets: ["LightVoice"])
    ],
    targets: [
        .executableTarget(name: "LightVoice")
    ]
)
