#!/usr/bin/env python3
"""Madeira VPN (app/MadeiraVPN): the packet-tunnel extension that replaces LocalDevVPN.

Checks that the extension is built and embedded, that the app and the extension both
ask for the packet-tunnel entitlement, and that swapping an IPv4 packet's addresses
(what PacketTunnelProvider.reflect does) leaves every checksum valid.
"""
import plistlib
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "app"
failed = False


def check(ok, what):
    global failed
    print(("ok   " if ok else "FAIL ") + what)
    failed |= not ok


pbx = (APP / "Madeira.xcodeproj/project.pbxproj").read_text()
check('productReference = C2000004 /* MadeiraVPN.appex */' in pbx, "MadeiraVPN target builds MadeiraVPN.appex")
check('C1000002 /* MadeiraVPN.appex in Embed Foundation Extensions */,' in pbx, "MadeiraVPN.appex is embedded in PlugIns")
check('C3000002 /* PBXTargetDependency */,' in pbx, "Madeira depends on MadeiraVPN")
check('PRODUCT_BUNDLE_IDENTIFIER = "$(MADEIRA_BUNDLE_IDENTIFIER).VPN";' in pbx, "extension id is a child of the app's")
check('C1000003 /* BuiltInVPN.swift in Sources */,' in pbx, "BuiltInVPN.swift is in the app target")

for path in ("Madeira/Madeira.entitlements", "MadeiraVPN/MadeiraVPN.entitlements"):
    ents = plistlib.loads((APP / path).read_bytes())
    check("packet-tunnel-provider" in ents.get("com.apple.developer.networking.networkextension", []),
          f"{path} has packet-tunnel-provider")

info = plistlib.loads((APP / "MadeiraVPN/Info.plist").read_bytes())["NSExtension"]
check(info.get("NSExtensionPointIdentifier") == "com.apple.networkextension.packet-tunnel", "extension point is packet-tunnel")
check(info.get("NSExtensionPrincipalClass") == "$(PRODUCT_MODULE_NAME).PacketTunnelProvider", "principal class")

swift = (APP / "MadeiraVPN/PacketTunnelProvider.swift").read_text()
check('"10.7.0.1"' in swift, "tunnel routes 10.7.0.1 (LoopbackProbe.address)")
addr = re.search(r'deviceAddress = "([\d.]+)"', swift)
check(bool(addr) and addr.group(1).startswith("10.7."), "device address is in 10.7.0.0/16 (LoopbackProbe.isLocalDevVPN)")
check("swapAt(12 + i, 16 + i)" in swift, "reflect swaps bytes 12-15 with 16-19")
check("10.7." in (APP / "Madeira/JITNetwork.swift").read_text(), "LoopbackProbe still accepts 10.7.x.x")
check("MadeiraVPN.appex" in (ROOT / "tools/build/package-ipa.sh").read_text(), "package-ipa signs the extension")


def csum(data):
    if len(data) % 2:
        data += b"\0"
    s = sum(struct.unpack("!%dH" % (len(data) // 2), data))
    while s >> 16:
        s = (s & 0xFFFF) + (s >> 16)
    return (~s) & 0xFFFF


def ip(a):
    return bytes(int(x) for x in a.split("."))


def tcp_packet(src, dst, sport, dport):
    tcp = bytearray(struct.pack("!HHIIBBHHH", sport, dport, 1, 0, 5 << 4, 0x02, 65535, 0, 0))
    pseudo = ip(src) + ip(dst) + struct.pack("!BBH", 0, 6, len(tcp))
    tcp[16:18] = struct.pack("!H", csum(pseudo + bytes(tcp)))
    hdr = bytearray(struct.pack("!BBHHHBBH4s4s", 0x45, 0, 20 + len(tcp), 1, 0, 64, 6, 0, ip(src), ip(dst)))
    hdr[10:12] = struct.pack("!H", csum(bytes(hdr)))
    return bytes(hdr + tcp)


def reflect(p):
    if len(p) < 20 or p[0] >> 4 != 4:
        return p
    b = bytearray(p)
    for i in range(4):
        b[12 + i], b[16 + i] = b[16 + i], b[12 + i]
    return bytes(b)


def valid(p):
    tcp = p[20:]
    pseudo = p[12:16] + p[16:20] + struct.pack("!BBH", 0, 6, len(tcp))
    return csum(p[:20]) == 0 and csum(pseudo + tcp) == 0


out = tcp_packet("10.7.0.2", "10.7.0.1", 50123, 62078)
back = reflect(out)
check(valid(out) and valid(back), "checksums stay valid after the swap")
check(back[12:16] == ip("10.7.0.1") and back[16:20] == ip("10.7.0.2"), "reflected packet comes from 10.7.0.1 to the device")
check(reflect(b"\x60" + bytes(39)) == b"\x60" + bytes(39), "IPv6 is left alone")

print("FAILED" if failed else "PASSED")
sys.exit(1 if failed else 0)
