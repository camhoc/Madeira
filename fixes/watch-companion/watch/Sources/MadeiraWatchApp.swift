// SPDX-License-Identifier: GPL-3.0-or-later
import SwiftUI
import WatchConnectivity
import UserNotifications

@main
struct MadeiraWatchApp: App {
    @StateObject private var link = WatchLink.shared
    var body: some Scene {
        WindowGroup { ContentView().environmentObject(link) }
    }
}

struct ContentView: View {
    @EnvironmentObject var link: WatchLink
    @State private var confirmQuit = false
    var body: some View {
        ScrollView {
            VStack(spacing: 8) {
                Text("Madeira").font(.headline)
                Text(link.game.isEmpty ? "No game running" : link.game)
                    .font(.title3).multilineTextAlignment(.center)
                if !link.build.isEmpty { Text("Build \(link.build)").font(.caption).foregroundStyle(.secondary) }
                if !link.game.isEmpty {
                    Text("\(link.fps) FPS").font(.title2).monospacedDigit()
                    Text("\(link.mem) / \(link.memLimit) MB").font(.caption).foregroundStyle(link.memLimit - link.mem < 384 ? .red : .green)
                    if !link.thermal.isEmpty { Text(link.thermal).font(.caption2).foregroundStyle(link.thermal == "Cool" ? Color.secondary : Color.orange) }
                    Toggle("Hide on-screen overlay", isOn: Binding(get: { link.overlayHidden }, set: { _ in link.toggleOverlay() })).font(.caption2)
                }
                if !link.event.isEmpty { Text(link.event).font(.footnote).foregroundStyle(.orange) }
                if !link.reachable { Text("iPhone not reachable").font(.caption2).foregroundStyle(.red) }
                Button("Quit game", role: .destructive) { confirmQuit = true }
                    .disabled(link.game.isEmpty || !link.reachable)
            }
        }
        .confirmationDialog("Quit the running game?", isPresented: $confirmQuit) {
            Button("Quit", role: .destructive) { link.sendQuit() }
        }
    }
}

final class WatchLink: NSObject, ObservableObject, WCSessionDelegate {
    static let shared = WatchLink()
    @Published var game = ""
    @Published var build = ""
    @Published var event = ""
    @Published var reachable = false
    @Published var fps = 0
    @Published var mem = 0
    @Published var memLimit = 4096
    @Published var thermal = ""
    @Published var overlayHidden = false
    func toggleOverlay() { WCSession.default.sendMessage(["cmd": "overlay"], replyHandler: nil, errorHandler: nil) }

    override init() {
        super.init()
        guard WCSession.isSupported() else { return }
        WCSession.default.delegate = self
        WCSession.default.activate()
        UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound]) { _, _ in }
    }

    func sendQuit() { WCSession.default.sendMessage(["cmd": "quit"], replyHandler: nil, errorHandler: nil) }

    private func apply(_ m: [String: Any]) {
        DispatchQueue.main.async {
            if let g = m["game"] as? String { self.game = g }
            if let b = m["build"] as? String { self.build = b }
            if let v = m["fps"] as? Int { self.fps = v }
            if let v = m["mem"] as? Int { self.mem = v }
            if let v = m["memLimit"] as? Int { self.memLimit = v }
            if let v = m["thermal"] as? String { self.thermal = v }
            if let v = m["overlayHidden"] as? Bool { self.overlayHidden = v }
            if let e = m["event"] as? String {
                self.event = e
                let c = UNMutableNotificationContent(); c.title = "Madeira"; c.body = e; c.sound = .default
                UNUserNotificationCenter.current().add(UNNotificationRequest(identifier: UUID().uuidString, content: c, trigger: nil))
            }
        }
    }
    func session(_ s: WCSession, activationDidCompleteWith st: WCSessionActivationState, error: Error?) {
        DispatchQueue.main.async { self.reachable = s.isReachable }
        apply(s.receivedApplicationContext)
    }
    func sessionReachabilityDidChange(_ s: WCSession) { DispatchQueue.main.async { self.reachable = s.isReachable } }
    func session(_ s: WCSession, didReceiveApplicationContext c: [String: Any]) { apply(c) }
    func session(_ s: WCSession, didReceiveMessage m: [String: Any]) { apply(m) }
}
