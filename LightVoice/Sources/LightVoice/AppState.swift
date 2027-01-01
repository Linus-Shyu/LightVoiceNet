import Foundation
import SwiftUI

struct Microphone: Identifiable, Hashable {
    let id: Int
    let name: String
    let isDefault: Bool
}
struct Activity: Identifiable {
    let id = UUID()
    let time: Date
    let title: String
    let detail: String
    let symbol: String
    let tint: Color
}

@MainActor final class AppState: ObservableObject {
    @Published var ready = false
    @Published var listening = false
    @Published var control = false
    @Published var devices: [Microphone] = []
    @Published var selectedDevice: Int = -1
    @Published var level: Double = 0
    @Published var result = "Waiting"
    @Published var score: Double = 0
    @Published var probabilities: [Double] = [0,0,0]
    @Published var lampState = "unknown"
    @Published var lampMessage = "Not checked"
    @Published var errorMessage: String?
    @Published var events: [Activity] = []
    private var process: Process?
    private var input: Pipe?
    private var output: Pipe?
    private var buffer = Data()
    private let root = Bundle.main.bundleURL.deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent()

    func startBackend() {
        guard process == nil else { return }
        let python = root.appendingPathComponent(".venv/bin/python")
        let script = root.appendingPathComponent("src/native_backend.py")
        guard FileManager.default.isExecutableFile(atPath: python.path), FileManager.default.fileExists(atPath: script.path) else {
            errorMessage = "LightVoiceNet project or Python environment not found."; return
        }
        let task = Process(); let stdin = Pipe(); let stdout = Pipe(); let stderr = Pipe()
        task.executableURL = python; task.arguments = ["-u", script.path]
        task.currentDirectoryURL = root; task.standardInput = stdin; task.standardOutput = stdout; task.standardError = stderr
        stdout.fileHandleForReading.readabilityHandler = { [weak self] handle in
            let data = handle.availableData
            guard !data.isEmpty else { return }
            DispatchQueue.main.async { self?.receive(data) }
        }
        stderr.fileHandleForReading.readabilityHandler = { handle in _ = handle.availableData }
        task.terminationHandler = { [weak self] _ in
            DispatchQueue.main.async { self?.ready = false; self?.listening = false; self?.errorMessage = "Local service stopped." }
        }
        do { try task.run(); process=task; input=stdin; output=stdout }
        catch { errorMessage = "Could not start local service: \(error.localizedDescription)" }
    }
    func send(_ object: [String: Any]) {
        guard let data = try? JSONSerialization.data(withJSONObject: object), let input else { return }
        input.fileHandleForWriting.write(data + Data([10]))
    }
    func startListening() {
        var command: [String: Any] = ["action":"start"]
        if selectedDevice >= 0 { command["device"] = selectedDevice }
        send(command)
    }
    func stopListening() { send(["action":"stop"]) }
    func setControl(_ enabled: Bool) { send(["action":"control", "enabled":enabled]); control=enabled }
    func lamp(_ command: String) { send(["action":"lamp", "command":command]); lampMessage="Connecting to light" }
    func refreshDevices() { send(["action":"devices"]) }
    func shutdown() {
        send(["action":"quit"]); output?.fileHandleForReading.readabilityHandler=nil
        process?.terminate();process=nil;input=nil;output=nil;ready=false;listening=false
    }
    private func receive(_ data: Data) {
        buffer.append(data)
        while let index=buffer.firstIndex(of: 10) {
            let line=Data(buffer[..<index]);buffer.removeSubrange(...index)
            guard let event=(try? JSONSerialization.jsonObject(with:line)) as? [String:Any], let type=event["type"] as? String else {continue}
            switch type {
            case "ready", "devices":
                let incoming=(event["devices"] as? [[String:Any]] ?? []).compactMap { d -> Microphone? in
                    guard let id=d["id"] as? Int, let name=d["name"] as? String else{return nil}
                    return Microphone(id:id,name:name,isDefault:d["default"] as? Bool ?? false)
                }
                devices=incoming
                let saved = UserDefaults.standard.string(forKey: "preferredInput")
                let preferred = incoming.first { $0.name == saved }
                let deity = incoming.first { $0.name.localizedCaseInsensitiveContains("Deity") }
                let headset = incoming.first { $0.name.contains("G430") }
                let fallback = incoming.first { $0.isDefault } ?? incoming.first
                selectedDevice = (preferred ?? deity ?? headset ?? fallback)?.id ?? -1
                if let input = incoming.first(where: { $0.id == selectedDevice }) {
                    add("Input selected", input.name, "mic.fill", .cyan)
                }
                if type == "ready" {ready=true; add("Local model ready","Audio stays on this Mac","checkmark.circle.fill",.green)}
            case "listening":
                listening=event["active"] as? Bool ?? false
                if !listening {level=0}
            case "level": level=event["value"] as? Double ?? 0
            case "prediction":
                let label=event["label"] as? String ?? "UNKNOWN"
                result=label; score=event["score"] as? Double ?? 0
                probabilities=event["probabilities"] as? [Double] ?? [0,0,0]
                add(label == "UNKNOWN" ? "Unrecognized command" : (label == "ON" ? "Turn-on command" : "Turn-off command"),"Model score \(Int(score*100))%",label == "UNKNOWN" ? "waveform" : "waveform.badge.mic",label == "UNKNOWN" ? .orange : .cyan)
            case "control": control=event["enabled"] as? Bool ?? false
            case "lamp":
                let state=event["state"] as? String ?? "unknown"
                if state != "pending" {lampState=state}
                lampMessage=event["message"] as? String ?? "Unknown"
                if state != "pending" {add("Light"+(state == "on" ? "On" : state == "off" ? "Off" : "Unconfirmed"),lampMessage,state == "unknown" ? "exclamationmark.triangle.fill" : "lightbulb.fill",state == "unknown" ? .orange : .yellow)}
            case "warning", "error": errorMessage=event["message"] as? String ?? "An error occurred"
            default: break
            }
        }
    }
    private func add(_ title:String,_ detail:String,_ symbol:String,_ tint:Color) {
        events.insert(Activity(time:Date(),title:title,detail:detail,symbol:symbol,tint:tint),at:0)
        if events.count > 20 {events.removeLast()}
    }
}
