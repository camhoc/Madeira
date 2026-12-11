#!/usr/bin/env python3
# nojit-packed-wine app hooks for ContentView.swift (rev 2 = NoJIT 4b: autostart line + test-hooks command).
# usage: edit_cv.py <path>/ContentView.swift   (anchor-based; stops and names the anchor if one moved)
import sys
f = sys.argv[1]; s = open(f).read()
P = []
P.append(("""        guard jit_check_debugged() else {
            logStore.log("JIT not enabled. Press 'Enable JIT' first.", level: .error)
            unsetenv("MADEIRA_BEPINEX_DIRS")""",
"""        guard jit_check_debugged() || NoJitPacked.on else {   // nojit-packed-wine: the no-JIT side build starts with JIT off
            logStore.log("JIT not enabled. Press 'Enable JIT' first.", level: .error)
            unsetenv("MADEIRA_BEPINEX_DIRS")"""))
P.append(("""            let pool = StikJITHelper.allocatePool(poolSize: poolSizeMB * 1024 * 1024)""",
"""            // nojit-packed-wine: no pool request at all (it is a BRK only a debugger answers)
            let pool = NoJitPacked.on ? nil : StikJITHelper.allocatePool(poolSize: poolSizeMB * 1024 * 1024)"""))
P.append(("""            } else {
                // ml596: ABORT. "Continuing without it" produced ml595""",
"""            } else if NoJitPacked.on {
                // nojit-packed-wine: Windows modules run from the signed copies in the app
                NoJitPacked.exportEnv()
                logStore.log("[nojit-packed] no JIT pool: Wine starts with the signed copies in \\(NoJitPacked.dir) "
                             + "(env.MADEIRA_NOJIT_PACKED = 0 turns it off)", level: .success)
            } else {
                // ml596: ABORT. "Continuing without it" produced ml595"""))
P.append(("""            // Step 6: Detach debugger — main thread should have zero accumulated hang time
            logStore.log("Detaching debugger...")
            StikJITHelper.detachDebugger()
""",
"""            // Step 6: Detach debugger — main thread should have zero accumulated hang time
            if !NoJitPacked.on {   // nojit-packed-wine: no debugger was ever attached
                logStore.log("Detaching debugger...")
                StikJITHelper.detachDebugger()
            }
"""))
P.append(("""        if StikJITHelper.ready { return true }
        if inLibrary, let launch {""",
"""        if StikJITHelper.ready || NoJitPacked.on { return true }   // nojit-packed-wine
        if inLibrary, let launch {"""))
anchor = """                    winios_display_mode_changed(Int32(deskW), Int32(deskH))
                    runWineFullSequence()
                }
                .buttonStyle(.borderedProminent)
                .tint(.mint)
"""
P.append((anchor, anchor + """
                // nojit-packed-wine: NoJIT test button (dev screen, portrait); see startNoJitTest
                if NoJitPacked.on {
                    Button("No-JIT test: Minesweeper") { startNoJitTest(from: "button") }
                        .buttonStyle(.borderedProminent)
                        .tint(.orange)
                }
"""))
P.append(("""            .onReceive(ShortcutRouter.shared.$pendingSteam) { v in   // (ipad-test-hooks)""",
"""            // nojit-packed-wine (NoJIT 4b): the Minesweeper test without the portrait-only button:
            // env.MADEIRA_NOJIT_AUTOSTART = 1 (once per app start) or "nojit-test" in test-hooks/command.txt.
            .onReceive(NoJitPacked.testRequests) { why in startNoJitTest(from: why) }
            .onAppear { NoJitPacked.scheduleAutostart() }
            .onReceive(ShortcutRouter.shared.$pendingSteam) { v in   // (ipad-test-hooks)"""))
P.append(("""    private func configuredDesktopSize(default def: (Int, Int)) -> (Int, Int) {""",
"""    /// nojit-packed-wine: NoJIT test. Minesweeper (ARM64 Windows build) on a Wine desktop, every
    /// module from the signed copies in the app, JIT off. From the dev-screen button, the
    /// env.MADEIRA_NOJIT_AUTOSTART line, or the test-hooks "nojit-test" command.
    private func startNoJitTest(from why: String) {
        guard NoJitPacked.on else {
            logStore.log("[nojit-packed] test (\\(why)) ignored: no-JIT mode is off in this build", level: .error); return
        }
        guard wine_process_is_running() == 0, library.current == nil else {
            logStore.log("[nojit-packed] test (\\(why)) ignored: Wine is already running", level: .error); return
        }
        let (deskW, deskH) = configuredDesktopSize(default: ResolutionChoices.defaultSize())
        setenv("MADEIRA_EXE", "explorer.exe", 1)
        setenv("MADEIRA_ARGS", "/desktop=shell,\\(deskW)x\\(deskH) winemine.exe", 1)
        setenv("MADEIRA_DESKTOP", "1", 1)
        setenv("MADEIRA_SCREEN_W", String(deskW), 1)
        setenv("MADEIRA_SCREEN_H", String(deskH), 1)
        winios_display_mode_changed(Int32(deskW), Int32(deskH))
        logStore.log("[nojit-packed] NoJIT test (\\(why)): explorer /desktop + winemine.exe with JIT off", level: .success)
        runWineFullSequence()
    }

    private func configuredDesktopSize(default def: (Int, Int)) -> (Int, Int) {"""))
# rev 3 (NoJIT 10): the test session gets the full-screen session view, like a library game.
P.append(("""    @ObservedObject private var library = LibraryModel.shared
    /// ADR-0036: a Wine Linux game's surface, presented over the library.""",
"""    @ObservedObject private var library = LibraryModel.shared
    @ObservedObject private var noJitSession = NoJitPacked.session   // nojit-packed-wine: test session view
    /// ADR-0036: a Wine Linux game's surface, presented over the library."""))
P.append(("""        ContentNavigation(stack: !(library.enabled && library.current == nil)) {
            Group {
                if library.enabled && library.current != nil {""",
"""        ContentNavigation(stack: !(library.enabled && library.current == nil && !noJitSession.shown)) {
            Group {
                if library.enabled && (library.current != nil || noJitSession.shown) {   // nojit-packed-wine"""))
P.append(("""                library.refreshFlag()
                if library.enabled && library.current == nil { MetalHostView.shared.isHidden = true }""",
"""                library.refreshFlag()
                if library.enabled && library.current == nil && !noJitSession.shown { MetalHostView.shared.isHidden = true }"""))
P.append(("""        logStore.log("[nojit-packed] NoJIT test (\\(why)): explorer /desktop + winemine.exe with JIT off", level: .success)
        runWineFullSequence()""",
"""        logStore.log("[nojit-packed] NoJIT test (\\(why)): explorer /desktop + winemine.exe with JIT off", level: .success)
        NoJitPacked.session.shown = true   // rev 3: full-screen session view, touches go to Wine
        MetalHostView.shared.isHidden = false
        runWineFullSequence()"""))
for o, n in P:
    c = s.count(o)
    if c != 1: sys.exit(f'anchor found {c} times:\n{o[:200]}')
    s = s.replace(o, n)
open(f, 'w').write(s)
print('edited')
