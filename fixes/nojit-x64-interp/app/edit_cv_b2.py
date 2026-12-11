#!/usr/bin/env python3
# nojit-x64-interp app hooks for ContentView.swift (rev 4 = step B2). Run AFTER nojit-packed-wine/app/edit_cv.py.
# usage: edit_cv_b2.py <path>/ContentView.swift   (anchor-based; stops and names the anchor if one moved)
import sys
f = sys.argv[1]; s = open(f).read()
P = []
# Two more dev-screen buttons under the Minesweeper one.
P.append(("""                    Button("No-JIT test: Minesweeper") { startNoJitTest(from: "button") }
                        .buttonStyle(.borderedProminent)
                        .tint(.orange)
""",
"""                    Button("No-JIT test: Minesweeper") { startNoJitTest(from: "button") }
                        .buttonStyle(.borderedProminent)
                        .tint(.orange)
                    // nojit-x64-interp (rev 4): ARM64EC session (FEX interpreter), then a small x64 program
                    Button("No-JIT test: ARM64EC Minesweeper") { startNoJitTest(from: "button", kind: .ec) }
                        .buttonStyle(.borderedProminent)
                        .tint(.orange)
                    Button("No-JIT test: x64 program") { startNoJitTest(from: "button", kind: .x64) }
                        .buttonStyle(.borderedProminent)
                        .tint(.orange)
"""))
P.append(("""            .onReceive(NoJitPacked.testRequests) { why in startNoJitTest(from: why) }
""",
"""            .onReceive(NoJitPacked.testRequests) { why in startNoJitTest(from: why) }
            .onReceive(NoJitPacked.kindRequests) { req in startNoJitTest(from: req.0, kind: req.1) }   // nojit-x64-interp
"""))
P.append(("""    private func startNoJitTest(from why: String) {""",
"""    private func startNoJitTest(from why: String, kind: NoJitPacked.TestKind = .a64) {   // nojit-x64-interp: kind"""))
P.append(("""        setenv("MADEIRA_EXE", "explorer.exe", 1)
        setenv("MADEIRA_ARGS", "/desktop=shell,\\(deskW)x\\(deskH) winemine.exe", 1)""",
"""        // nojit-x64-interp: the program and the session (MADEIRA_USE_ARM64EC = 1 picks arm64ec-windows)
        let program = NoJitPacked.testProgram(kind)
        if program.ec { setenv("MADEIRA_USE_ARM64EC", "1", 1) } else { unsetenv("MADEIRA_USE_ARM64EC") }
        logStore.log("[nojit-x64] test kind \\(kind.rawValue): \\(program.exe) in an \\(program.ec ? "ARM64EC session, FEX as interpreter" : "ARM64 session")")
        setenv("MADEIRA_EXE", "explorer.exe", 1)
        setenv("MADEIRA_ARGS", "/desktop=shell,\\(deskW)x\\(deskH) \\(program.exe)", 1)"""))
for o, n in P:
    c = s.count(o)
    if c != 1: sys.exit(f'anchor found {c} times:\n{o[:200]}')
    s = s.replace(o, n)
open(f, 'w').write(s)
print('edited')
