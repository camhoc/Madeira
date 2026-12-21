#!/usr/bin/env python3
"""The WireGuard loopback check (app/Madeira/JITNetwork.swift) and the responder it
reaches (build/rppairing-ios/src/wireguard.rs); no device runs.

1. Swift: compiles the production LoopbackProbe on the host, pointed at local test
   listeners, and checks the route step (it names the interface traffic leaves by,
   and a listener reached other than through the loopback's VPN does not count and
   is never connected to, which is how a network that accepts any connection is
   ruled out) and the connection step (a listening port connects in milliseconds,
   a closed port fails at once).
2. Source checks: Enable JIT starts the responder and checks the loopback before any
   JIT method; the WireGuard setup hands the profile to the share sheet and asks iOS
   about wireguard://; the app starts the responder at launch; the responder answers
   at 127.0.0.1:51820 for the device's own address; nothing references LocalDevVPN
   or the old JIT shortcut.
"""
from pathlib import Path
import json, os, shutil, socket, subprocess, sys, tempfile, threading

root = Path(__file__).resolve().parents[2]
app = root / 'app/Madeira'
SWIFTC = os.environ.get('SWIFTC') or shutil.which('swiftc') or str(Path.home() / '.local/share/swiftly/bin/swiftc')
failures = 0


def require(condition, label):
    global failures
    print(('PASS: ' if condition else 'FAIL: ') + label)
    if not condition:
        failures += 1


net = (app / 'JITNetwork.swift').read_text()
setup = (app / 'JITSetup.swift').read_text()
main_app = (app / 'MadeiraApp.swift').read_text()
plist = (app / 'Info.plist').read_text()
project = (root / 'app/Madeira.xcodeproj/project.pbxproj').read_text()
header = (app / 'MadeiraRPPairing.h').read_text()
responder = (root / 'build/rppairing-ios/src/wireguard.rs').read_text()

# ------------------------------------------------------------------ static
require('/* JITNetwork.swift in Sources */,' in project, 'JITNetwork.swift is built by the Xcode project')
require('static let address = "10.7.0.1"' in net and 'static let port: UInt16 = 62078' in net,
        "the check targets lockdownd through the WireGuard loopback (10.7.0.1:62078, StikDebug's address)")
require('var isLoopbackVPN: Bool { isVPN && address.hasPrefix("10.7.") }' in net,
        'the loopback VPN is told from another one by its 10.7.* tunnel address (the profile gives 10.7.0.10/24)')
enable = setup[setup.index('    func enable(completion:'):setup.index('    private func enableResolved(')]
require('ensureLoopback' in enable and enable.index('ensureLoopback') < enable.index('self?.enableResolved'),
        'Enable JIT checks the loopback before any JIT method')
ensure = enable[enable.index('private func ensureLoopback('):]
require('WireGuardLoopback.startResponder()' in ensure and 'LoopbackProbe.check' in ensure,
        'ensureLoopback starts the responder, then checks the loopback (JIT still runs when nothing answers)')
require("LogStore.shared.log(String(format: \"[jit-loopback]" in ensure,
        'the loopback outcome lands in the log')
wg = setup[setup.index('enum WireGuardLoopback {'):]
require('https://apps.apple.com/us/app/wireguard/id1441195209' in wg,
        'the setup points at the WireGuard app on the App Store')
require('UIApplication.shared.canOpenURL(URL(string: "wireguard://")!)' in wg,
        'installation is asked of iOS through wireguard:// (nothing opens)')
require('static var actionTitle: String { L("Set up WireGuard") }' in wg
        and 'Button(WireGuardLoopback.actionTitle) { dismiss(); WireGuardLoopback.presentConfig() }' in setup,
        'the connection-problem fix is the WireGuard setup')
require('madeira_loopback_config()' in wg and 'MadeiraLoopback.conf' in wg
        and 'UIActivityViewController(activityItems: [url]' in wg,
        'presentConfig writes the responder profile and hands it to the share sheet, so WireGuard can import it')
require('WireGuardLoopback.startResponder()' in main_app,
        'the app starts the responder at launch, so the tunnel has something to answer')
require('WireGuardLoopback' not in setup or 'JITNetworkShortcut' not in setup,
        'no shortcut code remains in JITSetup.swift')
require('<string>wireguard</string>' in plist and 'localdevvpn' not in plist.lower(),
        'Info.plist queries wireguard:// and no longer localdevvpn://')
for name in ('madeira_loopback_start', 'madeira_loopback_stop', 'madeira_loopback_status', 'madeira_loopback_config'):
    require('void %s(void);' % name in header or 'int32_t %s(' % name in header or 'char *%s(void);' % name in header,
            'MadeiraRPPairing.h declares %s' % name)
    require('fn %s(' % name in responder,
            'wireguard.rs exports %s' % name)
require('SocketAddrV4::new(Ipv4Addr::LOCALHOST, 51820)' in responder,
        'the responder answers at 127.0.0.1:51820, a plain UDP socket on the loopback (no entitlement)')
require('Address = 10.7.0.10/24' in responder and 'AllowedIPs = 10.7.0.1/32' in responder
        and 'Endpoint = 127.0.0.1:51820' in responder,
        'the imported profile gives the tunnel 10.7.0.10/24 and routes only the device address through it')
swift_sources = [p for p in app.rglob('*.swift')]
stale = [p.name for p in swift_sources
         if 'LocalDevVPN' in p.read_text() or 'localdevvpn' in p.read_text()
         or 'JITNetworkShortcut' in p.read_text() or 'JITShortcutFile' in p.read_text()]
require(not stale, 'no Swift source mentions LocalDevVPN or the removed JIT shortcut (%s)' % ', '.join(stale))
require('Madeira JIT.shortcut' not in project, 'the Xcode project no longer bundles the JIT shortcut')

# ------------------------------------------------------------------ Swift
def swift_probe_checks(compiler):
    probe = net[net.index('enum LoopbackProbe {'):]
    probe = probe.replace('static let address = "10.7.0.1"', 'static var address = "10.7.0.1"') \
                 .replace('static let port: UInt16 = 62078', 'static var port: UInt16 = 62078')
    main = r'''
let args = CommandLine.arguments
LoopbackProbe.address = args[1]
LoopbackProbe.port = UInt16(args[2])!
let r = LoopbackProbe.check(timeout: 0.4, requireVPN: args[3] == "1")
let route = LoopbackProbe.route()
print("{\"reachable\": \(r.reachable), \"ms\": \(r.milliseconds), \"detail\": \"\(r.detail)\", \"interface\": \"\(route?.interface ?? "-")\", \"vpn\": \(route?.isVPN ?? false), \"lbp\": [\(LoopbackProbe.Route(interface: "utun5", address: "10.7.1.1").isLoopbackVPN), \(LoopbackProbe.Route(interface: "utun5", address: "172.19.0.1").isLoopbackVPN), \(LoopbackProbe.Route(interface: "en0", address: "10.7.1.1").isLoopbackVPN)]}")
'''

    def free_port():
        s = socket.socket()
        s.bind(('127.0.0.1', 0))
        port = s.getsockname()[1]
        s.close()
        return port

    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / 'main.swift'
        src.write_text('import Darwin\nimport Foundation\n' + probe + '\n' + main)
        exe = Path(tmp) / 'probe'
        build = subprocess.run([compiler, '-O', str(src), '-o', str(exe)], capture_output=True, text=True)
        if build.returncode != 0:
            print(build.stderr[-3000:])
            require(False, 'the production LoopbackProbe compiles on the host')
            return
        def run(addr, port, require_vpn):
            out = subprocess.run([str(exe), addr, str(port), '1' if require_vpn else '0'],
                                 capture_output=True, text=True, timeout=10).stdout
            return json.loads(out)

        srv = socket.socket()
        srv.bind(('127.0.0.1', 0))
        srv.listen(8)
        threading.Thread(target=lambda: [srv.accept()[0].close() for _ in range(8)], daemon=True).start()
        port = srv.getsockname()[1]
        up = run('127.0.0.1', port, False)
        require(up['reachable'] and up['ms'] < 100, 'a listening port connects in %.1f ms (%s)' % (up['ms'], up['detail']))
        require(up['interface'].startswith('lo') and up['vpn'] is False,
                'the route check names the interface traffic leaves by (%s), and lo0 is not a VPN' % up['interface'])
        held = run('127.0.0.1', port, True)
        require(not held['reachable'] and held['ms'] < 50 and 'not a VPN' in held['detail'],
                'a listener that accepts, reached other than through a VPN, does not count, and is never connected to (%.1f ms, %s)'
                % (held['ms'], held['detail']))
        refused = run('127.0.0.1', free_port(), False)
        require(not refused['reachable'] and refused['ms'] < 100,
                'a closed port fails at once (%.1f ms, %s)' % (refused['ms'], refused['detail']))
        require(up['lbp'] == [True, False, False],
                "the loopback VPN is told from another VPN by its tunnel address: utun5 10.7.1.1 is the loopback's; "
                "utun5 172.19.0.1 (a VPN carrying all traffic) and en0 are not")
        srv.close()


swiftc = SWIFTC if Path(SWIFTC).exists() else shutil.which('swiftc')
if swiftc:
    swift_probe_checks(swiftc)
else:
    print('note: swiftc unavailable; the LoopbackProbe compile-and-run check will run in macOS CI')

print('\n%s' % ('ALL PASS' if failures == 0 else '%d FAILURE(S)' % failures))
sys.exit(0 if failures == 0 else 1)