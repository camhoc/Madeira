// SPDX-License-Identifier: GPL-3.0-or-later
// Madeira watch companion, iPhone side. Off with env.MADEIRA_WATCH = 0.
// Laptop review (job P): switches read through MadeiraConfig (madeira.cfg first, then the environment), and the
// watch's commands run on the main thread (game / hideOverlay are read and written there).
import Foundation
#if canImport(WatchConnectivity)
import WatchConnectivity

final class WatchBridge: NSObject, WCSessionDelegate {
    static let shared = WatchBridge()
    fileprivate static let enabled = MadeiraConfig.flag("MADEIRA_WATCH")
    private var game = ""
    private var lastStats: CFAbsoluteTime = 0
    /// On-screen overlay hidden: env.MADEIRA_WATCH_HIDE_OVERLAY = 1, or toggled from the watch. Stats keep flowing.
    static var hideOverlay = MadeiraConfig.flag("MADEIRA_WATCH_HIDE_OVERLAY", fallback: false)

    /// Called from the overlay's 250 ms tick; sends at most once a second.
    static func stats(fps: Double, memMB: Int, limitMB: Int, thermal: ProcessInfo.ThermalState) {
        let now = CFAbsoluteTimeGetCurrent()
        guard enabled, now - shared.lastStats >= 1 else { return }
        shared.lastStats = now
        let t = ["Cool", "Warm", "Hot", "Critical"][min(max(thermal.rawValue, 0), 3)]
        shared.push(["fps": Int(fps.rounded()), "mem": memMB, "memLimit": limitMB, "thermal": t, "overlayHidden": hideOverlay])
    }

    private func start() {
        guard Self.enabled, WCSession.isSupported() else { return }
        let s = WCSession.default
        if s.delegate == nil { s.delegate = self; s.activate() }
    }
    private func push(_ extra: [String: Any]) {
        start()
        guard Self.enabled, WCSession.isSupported(), WCSession.default.activationState == .activated,
              WCSession.default.isPaired, WCSession.default.isWatchAppInstalled else { return }
        let build = (Bundle.main.object(forInfoDictionaryKey: "MadeiraBuild") as? String)
            ?? (Bundle.main.object(forInfoDictionaryKey: "CFBundleVersion") as? String) ?? ""
        var m: [String: Any] = ["game": game, "build": build]
        extra.forEach { m[$0.key] = $0.value }
        try? WCSession.default.updateApplicationContext(m)
        if WCSession.default.isReachable { WCSession.default.sendMessage(m, replyHandler: nil, errorHandler: nil) }
    }

    static func gameStarted(name: String) { shared.game = name; shared.push([:]) }
    static func gameEnded(crashed: Bool) {
        let n = shared.game; shared.game = ""
        shared.push(crashed ? ["event": "\(n) crashed"] : [:])
    }
    static func downloadFinished(name: String) { shared.push(["event": "\(name) download finished"]) }

    func session(_ s: WCSession, activationDidCompleteWith st: WCSessionActivationState, error: Error?) {}
    func sessionDidBecomeInactive(_ s: WCSession) {}
    func sessionDidDeactivate(_ s: WCSession) { s.activate() }
    func session(_ s: WCSession, didReceiveMessage m: [String: Any]) {
        guard Self.enabled else { return }
        let cmd = m["cmd"] as? String
        DispatchQueue.main.async {
            if cmd == "overlay" { Self.hideOverlay.toggle(); self.push([:]); return }
            guard cmd == "quit", !self.game.isEmpty else { return }
            exit(0)   // same exit the app already uses for Quit (ContentView Close Madeira)
        }
    }
}
#else
enum WatchBridge {
    static var hideOverlay: Bool { false }
    static func stats(fps: Double, memMB: Int, limitMB: Int, thermal: ProcessInfo.ThermalState) {}
    static func gameStarted(name: String) {}
    static func gameEnded(crashed: Bool) {}
    static func downloadFinished(name: String) {}
}
#endif
