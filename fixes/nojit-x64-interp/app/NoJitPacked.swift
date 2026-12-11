// Madeira no-JIT mode, app side (fix nojit-packed-wine). GPL-3.0-or-later. Credits: camhawk.
//
// env.MADEIRA_NOJIT_PACKED = 1: Wine starts with NO JIT pool and runs Windows modules from the
// signed copies packed into the app (Madeira.app/nojit, made by tools/pe2dylib.py at build time).
// Default ON only in the no-JIT side build (MADEIRA_NOJIT_PROBE_BUILD); OFF everywhere else, and
// always off when the app has no nojit/manifest.txt. env.MADEIRA_NOJIT_PACKED = 0 turns it off.
// rev 2: env.MADEIRA_NOJIT_AUTOSTART = 1 starts the Minesweeper test 5 s after the app opens (once per app start).
// rev 4 (nojit-x64-interp, step B2): the side build also runs ARM64EC sessions, with FEX as an interpreter
// (MADEIRA_NOJIT = 1, exported with the rest). Tests: "a64" Minesweeper ARM64 (as before), "ec" Minesweeper in an
// ARM64EC session (FEX loads, little x64 code), "x64" nojit-hello-x64.exe (a small x64 GUI program, all x64 code
// through the interpreter). env.MADEIRA_NOJIT_AUTOSTART = 1 | ec | x64 picks the autostart test.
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

    /// rev 4: which test. a64 = ARM64 Minesweeper, ec = Minesweeper in an ARM64EC session, x64 = nojit-hello-x64.exe.
    enum TestKind: String { case a64, ec, x64 }
    /// rev 4: asks ContentView to start the ARM64EC or x64 test; (who asked, which test).
    static let kindRequests = PassthroughSubject<(String, TestKind), Never>()

    /// rev 4: the program and session for each test.
    static func testProgram(_ kind: TestKind) -> (exe: String, ec: Bool) {
        switch kind {
        case .a64: return ("winemine.exe", false)
        case .ec: return ("winemine.exe", true)
        case .x64: return ("nojit-hello-x64.exe", true)
        }
    }
    private static var autostartDone = false

    static func scheduleAutostart() {
        guard !autostartDone else { return }
        autostartDone = true
        guard on, MadeiraConfig.flag("MADEIRA_NOJIT_AUTOSTART", fallback: false) else { return }
        let value = (MadeiraConfig.get("env.MADEIRA_NOJIT_AUTOSTART") ?? getenv("MADEIRA_NOJIT_AUTOSTART").map { String(cString: $0) } ?? "1")
            .trimmingCharacters(in: .whitespaces).lowercased()
        if let kind = TestKind(rawValue: value), kind != .a64 {   // rev 4: ec / x64
            LogStore.shared.log("[nojit-x64] env.MADEIRA_NOJIT_AUTOSTART = \(value): \(testProgram(kind).exe) test starts in 5 s")
            DispatchQueue.main.asyncAfter(deadline: .now() + 5) { kindRequests.send(("autostart", kind)) }
            return
        }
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
        // rev 4 (nojit-x64-interp): FEX (xtajit64, ARM64EC sessions only) runs as an IR interpreter: no JIT
        // dispatcher, no generated code. env.MADEIRA_NOJIT = 0 in madeira.cfg keeps the JIT (it then dies at
        // its first code buffer, so that is only for comparing logs).
        if MadeiraConfig.flag("MADEIRA_NOJIT", fallback: true) { setenv("MADEIRA_NOJIT", "1", 1) } else { unsetenv("MADEIRA_NOJIT") }
        for name in ["WINE_IOS_JIT_RX", "WINE_IOS_JIT_RW", "WINE_IOS_JIT_SIZE", "WINE_IOS_JIT_HOLE",
                     "WINE_IOS_JIT_HOLE2", "WINE_IOS_JIT_TAIL_REGION"] {
            unsetenv(name)
        }
    }
}
