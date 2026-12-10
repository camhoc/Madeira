import sys
f=sys.argv[1]; s=open(f).read()
anchor='''                    winios_display_mode_changed(Int32(deskW), Int32(deskH))
                    runWineFullSequence()
                }
                .buttonStyle(.borderedProminent)
                .tint(.mint)
'''
pairs=[
("""        guard jit_check_debugged() else {
            logStore.log("JIT not enabled. Press 'Enable JIT' first.", level: .error)
            unsetenv("MADEIRA_BEPINEX_DIRS")""",
"""        guard jit_check_debugged() || NoJitPacked.on else {   // nojit-packed-wine: the no-JIT side build starts with JIT off
            logStore.log("JIT not enabled. Press 'Enable JIT' first.", level: .error)
            unsetenv("MADEIRA_BEPINEX_DIRS")"""),
("""            let pool = StikJITHelper.allocatePool(poolSize: poolSizeMB * 1024 * 1024)""",
"""            // nojit-packed-wine: no pool request at all (it is a BRK only a debugger answers)
            let pool = NoJitPacked.on ? nil : StikJITHelper.allocatePool(poolSize: poolSizeMB * 1024 * 1024)"""),
("""            } else {
                // ml596: ABORT. "Continuing without it" produced ml595""",
"""            } else if NoJitPacked.on {
                // nojit-packed-wine: Windows modules run from the signed copies in the app
                NoJitPacked.exportEnv()
                logStore.log("[nojit-packed] no JIT pool: Wine starts with the signed copies in \\(NoJitPacked.dir) "
                             + "(env.MADEIRA_NOJIT_PACKED = 0 turns it off)", level: .success)
            } else {
                // ml596: ABORT. "Continuing without it" produced ml595"""),
("""            // Step 6: Detach debugger — main thread should have zero accumulated hang time
            logStore.log("Detaching debugger...")
            StikJITHelper.detachDebugger()
""",
"""            // Step 6: Detach debugger — main thread should have zero accumulated hang time
            if !NoJitPacked.on {   // nojit-packed-wine: no debugger was ever attached
                logStore.log("Detaching debugger...")
                StikJITHelper.detachDebugger()
            }
"""),
("""        if StikJITHelper.ready { return true }
        if inLibrary, let launch {""",
"""        if StikJITHelper.ready || NoJitPacked.on { return true }   // nojit-packed-wine
        if inLibrary, let launch {"""),
(anchor, anchor + """
                // nojit-packed-wine: NoJIT 4 test. Minesweeper (ARM64 Windows build) on a Wine
                // desktop, every module from the signed copies in the app, JIT off.
                if NoJitPacked.on {
                    Button("No-JIT test: Minesweeper") {
                        let (deskW, deskH) = configuredDesktopSize(default: ResolutionChoices.defaultSize())
                        setenv("MADEIRA_EXE", "explorer.exe", 1)
                        setenv("MADEIRA_ARGS", "/desktop=shell,\\(deskW)x\\(deskH) winemine.exe", 1)
                        setenv("MADEIRA_DESKTOP", "1", 1)
                        setenv("MADEIRA_SCREEN_W", String(deskW), 1)
                        setenv("MADEIRA_SCREEN_H", String(deskH), 1)
                        winios_display_mode_changed(Int32(deskW), Int32(deskH))
                        logStore.log("[nojit-packed] NoJIT 4 test: explorer /desktop + winemine.exe with JIT off", level: .success)
                        runWineFullSequence()
                    }
                    .buttonStyle(.borderedProminent)
                    .tint(.orange)
                }
"""),
]
for o,n in pairs:
    c=s.count(o); assert c==1,(o[:70],c); s=s.replace(o,n)
open(f,'w').write(s)
print('edited')
