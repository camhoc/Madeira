// SPDX-License-Identifier: GPL-3.0-or-later
// Madeira Converter Exception: see LICENSE-EXCEPTION.md
//
// Madeira VPN: the loopback tunnel in MadeiraVPN.appex (app/MadeiraVPN), which
// makes this device's lockdownd answer at 10.7.0.1 the way LocalDevVPN does, so
// JIT needs no second app. It works only when Madeira is signed with the Network
// Extensions entitlement (packet-tunnel-provider) on both the app and the
// extension. Free Apple IDs never have it, and SideStore removes it. Without it,
// Madeira falls back to LocalDevVPN as before. Log tag: [jit-vpn].

import Foundation
import NetworkExtension

enum BuiltInVPN {
    static let entitlement = "com.apple.developer.networking.networkextension"
    static let name = "Madeira VPN"

    /// The extension's bundle identifier as installed. A signer that renames
    /// Madeira renames its extensions too, so it is read, never assumed.
    static var extensionBundleID: String? {
        guard let url = Bundle.main.builtInPlugInsURL?.appendingPathComponent("MadeiraVPN.appex") else { return nil }
        return Bundle(url: url)?.bundleIdentifier
    }

    /// This install's signature lets Madeira run its own packet tunnel.
    static var entitled: Bool { appEntitlementStrings(entitlement).contains("packet-tunnel-provider") }

    /// The extension's executable, inside PlugIns/MadeiraVPN.appex.
    static var extensionExecutable: URL? {
        guard let url = Bundle.main.builtInPlugInsURL?.appendingPathComponent("MadeiraVPN.appex") else { return nil }
        return Bundle(url: url)?.executableURL
    }

    /// The entitlements the signer gave the extension, read from its code signature;
    /// nil when they could not be read (unsigned, or a layout this reader does not know).
    static var extensionEntitlements: [String: Any]? {
        extensionExecutable.flatMap(SignedEntitlements.read)
    }

    /// What the signer did to Madeira and its VPN extension, for JIT setup and the log:
    /// bundle ids and signed application-identifiers of both, and whether the extension
    /// has packet-tunnel-provider. A profile with one explicit App ID signs both bundles
    /// with the same application-identifier; this shows whether that happened.
    static var signingSummary: [(String, String)] {
        let ext = extensionEntitlements
        let extTunnel = (ext?[entitlement] as? [String])?.contains("packet-tunnel-provider")
        return [
            ("App bundle ID", Bundle.main.bundleIdentifier ?? "none"),
            ("App ID (app)", appEntitlementString("application-identifier") ?? "none"),
            ("App packet tunnel", entitled ? "Yes" : "No"),
            ("VPN bundle ID", extensionBundleID ?? "not in this build"),
            ("App ID (VPN)", ext.map { ($0["application-identifier"] as? String) ?? "none" } ?? "unreadable"),
            ("VPN packet tunnel", extTunnel.map { $0 ? "Yes" : "No" } ?? "unreadable"),
        ]
    }

    static var isAvailable: Bool { unavailableReason == nil }

    /// Why Madeira VPN cannot run in this install; nil when it can.
    static var unavailableReason: String? {
        if extensionBundleID == nil { return "This build of Madeira has no VPN extension." }
        if !entitled {
            return "Madeira's signature has no Network Extensions (packet tunnel) entitlement. Sign it with a profile that includes it, or use LocalDevVPN."
        }
        if let ext = extensionEntitlements,
           !((ext[entitlement] as? [String])?.contains("packet-tunnel-provider") ?? false) {
            return "Madeira has the packet tunnel entitlement but its VPN extension was signed without it. Re-sign so extensions get the profile's entitlements, or use LocalDevVPN."
        }
        return nil
    }

    /// Adds Madeira VPN to Settings › VPN (iOS asks once to allow it) and connects
    /// it. `completion` runs on the main thread with nil once the tunnel is
    /// starting; LoopbackProbe.waitUntilReachable then tells when it routes.
    static func connect(completion: @escaping @MainActor (Error?) -> Void) {
        Task { @MainActor in
            do {
                try await start()
                completion(nil)
            } catch {
                LogStore.shared.log("[jit-vpn] connect failed: \(error.localizedDescription)", level: .error)
                completion(error)
            }
        }
    }

    @MainActor private static func start() async throws {
        guard let id = extensionBundleID else {
            throw NSError(domain: "MadeiraVPN", code: 1,
                          userInfo: [NSLocalizedDescriptionKey: unavailableReason ?? "Madeira VPN is unavailable."])
        }
        LogStore.shared.log("[jit-vpn] signing: " + signingSummary.map { "\($0.0)=\($0.1)" }.joined(separator: ", "))
        let managers = try await NETunnelProviderManager.loadAllFromPreferences()
        let manager = managers.first {
            ($0.protocolConfiguration as? NETunnelProviderProtocol)?.providerBundleIdentifier == id
        } ?? NETunnelProviderManager()
        let isNew = manager.protocolConfiguration == nil
        if isNew || !manager.isEnabled {
            let proto = NETunnelProviderProtocol()
            proto.providerBundleIdentifier = id
            proto.serverAddress = "10.7.0.1"
            manager.protocolConfiguration = proto
            manager.localizedDescription = name
            manager.isEnabled = true
            LogStore.shared.log("[jit-vpn] saving the VPN configuration (new=\(isNew ? 1 : 0))")
            try await manager.saveToPreferences()
            // A configuration just saved must be loaded again before it can start.
            try await manager.loadFromPreferences()
        }
        switch manager.connection.status {
        case .connected, .connecting, .reasserting:
            LogStore.shared.log("[jit-vpn] already connected")
        default:
            try manager.connection.startVPNTunnel()
            LogStore.shared.log("[jit-vpn] starting")
        }
    }

    /// Disconnects Madeira VPN if it is connected. Nothing else is changed.
    static func disconnect() {
        Task { @MainActor in
            guard let id = extensionBundleID,
                  let managers = try? await NETunnelProviderManager.loadAllFromPreferences() else { return }
            for manager in managers
            where (manager.protocolConfiguration as? NETunnelProviderProtocol)?.providerBundleIdentifier == id {
                manager.connection.stopVPNTunnel()
                LogStore.shared.log("[jit-vpn] disconnected")
            }
        }
    }
}

/// Reads the entitlements embedded in a Mach-O's code signature (the 0xfade7171 blob
/// of its LC_CODE_SIGNATURE superblob). Thin arm64 or the arm64 slice of a fat file.
enum SignedEntitlements {
    static func read(_ url: URL) -> [String: Any]? {
        guard let data = try? Data(contentsOf: url, options: .alwaysMapped) else { return nil }
        func u32(_ offset: Int, bigEndian: Bool) -> UInt32? {
            guard offset >= 0, offset + 4 <= data.count else { return nil }
            let raw = data.withUnsafeBytes { $0.loadUnaligned(fromByteOffset: offset, as: UInt32.self) }
            return bigEndian ? UInt32(bigEndian: raw) : UInt32(littleEndian: raw)
        }
        var base = 0
        if u32(0, bigEndian: true) == 0xCAFEBABE {
            guard let count = u32(4, bigEndian: true) else { return nil }
            var slice: Int?
            for i in 0..<Int(min(count, 16)) where u32(8 + i * 20, bigEndian: true) == 0x0100_000C {
                slice = u32(8 + i * 20 + 8, bigEndian: true).map(Int.init)
                break
            }
            guard let slice else { return nil }
            base = slice
        }
        guard u32(base, bigEndian: false) == 0xFEED_FACF,
              let commands = u32(base + 16, bigEndian: false) else { return nil }
        var command = base + 32
        for _ in 0..<Int(min(commands, 512)) {
            guard let type = u32(command, bigEndian: false),
                  let size = u32(command + 4, bigEndian: false), size >= 8 else { return nil }
            if type == 0x1D {  // LC_CODE_SIGNATURE
                guard let offset = u32(command + 8, bigEndian: false) else { return nil }
                let superBlob = base + Int(offset)
                guard u32(superBlob, bigEndian: true) == 0xFADE_0CC0,
                      let blobs = u32(superBlob + 8, bigEndian: true) else { return nil }
                for i in 0..<Int(min(blobs, 64)) {
                    guard let blobOffset = u32(superBlob + 12 + i * 8 + 4, bigEndian: true) else { return nil }
                    let blob = superBlob + Int(blobOffset)
                    guard u32(blob, bigEndian: true) == 0xFADE_7171,
                          let length = u32(blob + 4, bigEndian: true), length > 8,
                          blob + Int(length) <= data.count else { continue }
                    let xml = data.subdata(in: (blob + 8)..<(blob + Int(length)))
                    return (try? PropertyListSerialization.propertyList(from: xml, format: nil)) as? [String: Any]
                }
                return nil
            }
            command += Int(size)
        }
        return nil
    }
}
