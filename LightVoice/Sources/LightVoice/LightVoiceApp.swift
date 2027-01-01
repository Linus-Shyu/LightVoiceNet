import SwiftUI

@main struct LightVoiceApp: App {
    @StateObject private var state = AppState()
    var body: some Scene {
        WindowGroup {
            ContentView().environmentObject(state)
                .frame(minWidth: 940,minHeight: 650)
                .onAppear { state.startBackend() }
                .onDisappear { state.shutdown() }
        }
        .windowStyle(.hiddenTitleBar)
        .commands {
            CommandGroup(replacing:.newItem) {}
            CommandMenu("Voice") {
                Button("Start listening") { state.startListening() }.keyboardShortcut("l",modifiers:[.command,.shift])
                Button("Stop") { state.stopListening() }.keyboardShortcut("k",modifiers:[.command,.shift])
            }
        }
    }
}
