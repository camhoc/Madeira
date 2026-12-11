// Madeira no-JIT mode, app side (fix nojit-packed-wine). GPL-3.0-or-later. Credits: camhawk.
//
// env.MADEIRA_NOJIT_PACKED = 1: Wine starts with NO JIT pool and runs Windows modules from the
// signed copies packed into the app (Madeira.app/nojit, made by tools/pe2dylib.py at build time).
// Default ON only in the no-JIT side build (MADEIRA_NOJIT_PROBE_BUILD); OFF everywhere else, and
// always off when the app has no nojit/manifest.txt. env.MADEIRA_NOJIT_PACKED = 0 turns it off.
// rev 2: env.MADEIRA_NOJIT_AUTOSTART = 1 starts the Minesweeper test 5 s after the app opens (once per app start).
import Foundation
import Combine

enum NoJitPacked {
    static var dir: String { Bundle.main.bundlePath + "/nojit" }

    static var on: Bool {
        MadeiraConfig.flag("MADEIRA_NOJIT_PACKED", fallback: madeira_nojit_probe_build() != 0)
            && FileManager.default.fileExists(atPath: dir + "/manifest.txt")
    }

    /// NoJIT 9 (rev 3 app): the test session is not a library game, so the library stayed on screen over
    /// the Wine desktop and took every touch ("[tap] ... on the library"). shown = true puts ContentView's
    /// full-screen session view up for it, as a library game does.
    final class Session: ObservableObject { @Published var shown = false }
    static let session = Session()

    /// Asks ContentView to start the Minesweeper test; the value says who asked (for the log).
    static let testRequests = PassthroughSubject<String, Never>()
    private static var autostartDone = false

    static func scheduleAutostart() {
        guard !autostartDone else { return }
        autostartDone = true
        guard on, MadeiraConfig.flag("MADEIRA_NOJIT_AUTOSTART", fallback: false) else { return }
        LogStore.shared.log("[nojit-packed] env.MADEIRA_NOJIT_AUTOSTART = 1: Minesweeper test starts in 5 s")
        DispatchQueue.main.asyncAfter(deadline: .now() + 5) { testRequests.send("autostart") }
    }

    /// Tells Wine (ios_nojit_packed.inc) where the copies are, and that there is no pool.
    static func exportEnv() {
        setenv("MADEIRA_NOJIT_PACKED", "1", 1)
        setenv("MADEIRA_NOJIT_DIR", dir, 1)
        // NoJIT 8: the arm64_ Common-Controls 6.0 entry points at the ARM64EC comctl32_v6, which a native
        // ARM64 process can't load (winemine: "Loading library comctl32.dll ... failed (error c000007b)").
        // The no-JIT side build runs only native ARM64 programs, so it leaves that entry out (the seed
        // removes the old one first) and comctl32 v5 from aarch64-windows is used.
        setenv("MADEIRA_WINSXS_COMCTL_NATIVE", "0", 1)
        for name in ["WINE_IOS_JIT_RX", "WINE_IOS_JIT_RW", "WINE_IOS_JIT_SIZE", "WINE_IOS_JIT_HOLE",
                     "WINE_IOS_JIT_HOLE2", "WINE_IOS_JIT_TAIL_REGION"] {
            unsetenv(name)
        }
    }
}
