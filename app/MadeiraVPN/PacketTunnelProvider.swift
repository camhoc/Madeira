// SPDX-License-Identifier: GPL-3.0-or-later
// Madeira Converter Exception: see LICENSE-EXCEPTION.md
//
// Madeira's own loopback VPN, so JIT no longer needs the LocalDevVPN app
// (docs/JIT.md). It carries only 10.7.0.1 and sends every packet straight back
// into this device with its source and destination swapped:
//
//   client 10.7.0.2:x  -> 10.7.0.1:62078   leaves by this tunnel
//   swapped: 10.7.0.1:x -> 10.7.0.2:62078  comes back in; lockdownd answers
//   reply 10.7.0.2:62078 -> 10.7.0.1:x     leaves by this tunnel again
//   swapped: 10.7.0.1:62078 -> 10.7.0.2:x  comes back in to the client
//
// So this device's lockdownd answers at 10.7.0.1, the address StikDebug and the
// built-in helper use and LoopbackProbe checks. Swapping the two addresses
// changes no checksum: the IPv4 header sum and the TCP/UDP pseudo-header sum
// add both addresses, and addition does not care about their order.

import NetworkExtension

final class PacketTunnelProvider: NEPacketTunnelProvider {
    /// This device's address on the tunnel. LoopbackProbe accepts any 10.7.x.x.
    static let deviceAddress = "10.7.0.2"
    /// Where lockdownd is reached; the only route this tunnel carries.
    static let loopbackAddress = "10.7.0.1"

    override func startTunnel(options: [String: NSObject]?, completionHandler: @escaping (Error?) -> Void) {
        let settings = NEPacketTunnelNetworkSettings(tunnelRemoteAddress: Self.loopbackAddress)
        let ipv4 = NEIPv4Settings(addresses: [Self.deviceAddress], subnetMasks: ["255.255.255.0"])
        ipv4.includedRoutes = [NEIPv4Route(destinationAddress: Self.loopbackAddress, subnetMask: "255.255.255.255")]
        settings.ipv4Settings = ipv4
        settings.mtu = 1500
        setTunnelNetworkSettings(settings) { [weak self] error in
            if let error {
                NSLog("[madeira-vpn] settings failed: %@", error.localizedDescription)
                completionHandler(error)
                return
            }
            NSLog("[madeira-vpn] up: %@ -> %@", Self.deviceAddress, Self.loopbackAddress)
            completionHandler(nil)
            self?.readPackets()
        }
    }

    override func stopTunnel(with reason: NEProviderStopReason, completionHandler: @escaping () -> Void) {
        NSLog("[madeira-vpn] stopped (reason %ld)", reason.rawValue)
        completionHandler()
    }

    private func readPackets() {
        packetFlow.readPackets { [weak self] packets, protocols in
            guard let self else { return }
            self.packetFlow.writePackets(packets.map(Self.reflect), withProtocols: protocols)
            self.readPackets()
        }
    }

    /// An IPv4 packet with its source and destination addresses swapped. Anything
    /// else (too short, not IPv4) is returned as it is.
    static func reflect(_ packet: Data) -> Data {
        guard packet.count >= 20, packet[packet.startIndex] >> 4 == 4 else { return packet }
        var out = packet
        out.withUnsafeMutableBytes { raw in
            let bytes = raw.bindMemory(to: UInt8.self)
            for i in 0..<4 { bytes.swapAt(12 + i, 16 + i) }
        }
        return out
    }
}
