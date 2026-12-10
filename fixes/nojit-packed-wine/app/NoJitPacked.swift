// Madeira no-JIT mode, app side (fix nojit-packed-wine). GPL-3.0-or-later. Credits: camhawk.
//
// env.MADEIRA_NOJIT_PACKED = 1: Wine starts with NO JIT pool and runs Windows modules from the
// signed copies packed into the app (Madeira.app/nojit, made by tools/pe2dylib.py at build time).
// Default ON only in the no-JIT side build (MADEIRA_NOJIT_PROBE_BUILD); OFF everywhere else, and
// always off when the app has no nojit/manifest.txt. env.MADEIRA_NOJIT_PACKED = 0 turns it off.
import Foundation

enum NoJitPacked {
    static var dir: String { Bundle.main.bundlePath + "/nojit" }

    static var on: Bool {
        MadeiraConfig.flag("MADEIRA_NOJIT_PACKED", fallback: madeira_nojit_probe_build() != 0)
            && FileManager.default.fileExists(atPath: dir + "/manifest.txt")
    }

    /// Tells Wine (ios_nojit_packed.inc) where the copies are, and that there is no pool.
    static func exportEnv() {
        setenv("MADEIRA_NOJIT_PACKED", "1", 1)
        setenv("MADEIRA_NOJIT_DIR", dir, 1)
        for name in ["WINE_IOS_JIT_RX", "WINE_IOS_JIT_RW", "WINE_IOS_JIT_SIZE", "WINE_IOS_JIT_HOLE",
                     "WINE_IOS_JIT_HOLE2", "WINE_IOS_JIT_TAIL_REGION"] {
            unsetenv(name)
        }
    }
}
