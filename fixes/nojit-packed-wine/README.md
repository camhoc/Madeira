fix: nojit-packed-wine
kind: feature
off: env.MADEIRA_NOJIT_PACKED = 0
test-default: on in the no-JIT SIDE BUILD only (NoJitPacked.on falls back to madeira_nojit_probe_build(), and needs Madeira.app/nojit/manifest.txt); off in nightly (no define, no nojit folder)
games: none (engine: no-JIT step A, ARM64 Windows programs with JIT off)
retest: none (side build only)
status: written Dec 10; host test of the runtime logic passes (test/harness.c); Wine + Swift not compiled yet (the side build is the compile check); NoJIT 4 not run

# No-JIT step A: Wine runs ARM64 Windows modules from signed copies in the app

Thread: "Make Madeira run without JIT" (cmsg_01RYsSHVyBApabNeqTgzQudY5ThwthF9pacRNgnMYKkUNB). Cameron's call Dec 10: really do no-JIT by packing the DLLs into the app. NoJIT 1-3 proved a packed DLL runs with JIT off and that bundled copies sit side by side. This is the real Wine change.

## What it does
With JIT, mprotect_exec (virtual_ios.c) copies each PE image into the JIT pool, relocates it, rewrites x18 and registers the copy; the copy is the module from then on. With the switch on there is no pool at all. Instead:
- Build time (tools/nojit-pack.py): every aarch64-windows .dll/.exe becomes an iOS dylib holding the PE image at its exact RVAs, code signed, x18 already rewritten to read the TEB from TSD slot 6, and the ntdll/win32u syscall-stub literals (the only code relocations: 265 + 1540) turned into PC-relative `adr`. The ~66 files every Wine process loads get 5 copies (Wine runs each Windows process inside the one iOS process, and each needs its own copy); the rest get 1. manifest.txt lists them.
- Run time (src/ios_nojit_packed.inc): when Wine asks for EXEC on an image, it picks a free signed copy of that exact file (TimeDateStamp/size/checksum/entry + full header compare), copies the view's non-code sections into it, applies the same DIR64 relocations the pool path applies, and registers it exactly like a pool copy. Child processes get their own ntdll copy the same way (ios_jit_copy_module_for_child). Copies are freed when the process ends (ios_jit_reclaim_process). Wine mirrors the TEB into TSD slot 6 wherever it publishes it (ios_nojit_teb_mirror).
- App (app/): with the switch on, Wine starts without asking for a JIT pool and without the JIT check, and the dev screen gets a "No-JIT test: Minesweeper" button (explorer /desktop + winemine.exe).
Not handled (logged as `[nojit-packed] ... no signed copy`): x64 code (needs the interpreter, step B), ARM64EC modules (not packed in this build), the 11 4K-aligned files (d3d11, dxgi, winemetal, xtajit + test exes).

## Build steps (build thread, SEPARATE side build "Madeira NoJIT 4", not nightly)
Base: the same sources as the NoJIT 1-3 side builds (195 + nojit-pack-probe).
1. Copy src/ios_nojit_packed.h and src/ios_nojit_packed.inc next to virtual_ios.c (ntdll unix dir). The .inc is #included by virtual_ios.c, no Makefile change.
2. `python3 apply_hooks.py <ntdll unix dir>` (anchors from hooks-194.diff; it stops and names the hunk if an anchor moved).
3. App: add app/NoJitPacked.swift to the Madeira target; `python3 app/edit_cv.py <path>/ContentView.swift`. NoJitPacked needs madeira_nojit_probe_build() from the probe (already in the side build).
4. After the app is staged and BEFORE signing: `python3 tools/nojit-pack.py <staged Madeira.app> --copies 5`. Needs python3-pefile, clang, ld64.lld (apt install python3-pefile clang lld). About 35 s on 8 cores, adds ~345 MB. It must run on the build's own aarch64-windows files (the runtime refuses copies whose headers differ).
5. Keep the nojit-pack-probe startup probe in (its lines are still useful).
6. Version 0.2.195-nojit4, same test bundle ID as NoJIT 1-3.

## Test (Cameron or the iPad driver, JIT OFF)
1. Open Madeira with JIT off (don't enable JIT; tap Done if the JIT sheet shows).
2. Dev screen: tap "No-JIT test: Minesweeper".
Pass = the Wine desktop shows Minesweeper and it can be played. Either way, the log lines starting with `[nojit-packed]` say which modules ran from signed copies and where it stopped.

## Off line
```
env.MADEIRA_NOJIT_PACKED = 0
```
