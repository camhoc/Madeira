fix: nojit-x64-interp
kind: feature
off: env.MADEIRA_NOJIT = 0
test-default: on in the no-JIT SIDE BUILD only (NoJitPacked.exportEnv sets MADEIRA_NOJIT=1); nightly never sets it, and FEX is unchanged without it
games: none (engine: no-JIT step B2, x64 programs through the FEX interpreter in ARM64EC sessions)
retest: none (side build only)
status: written Dec 11 (compile-checked, not built into an IPA, not run on a device)

# No-JIT step B2: FEX runs x64 code as an interpreter inside Madeira's ARM64EC frontend

Thread: "Run x64 programs without JIT". Cameron's call Dec 10 7:56 PM MT: next no-JIT step = x64 programs via the interpreter; side builds only. Plan: plans/nojit-step-b-x64-plan.md. Handoff: pending-prs/nojit-packed-wine/HANDOFF-STEP-B.md. Step A (ARM64 programs from signed copies) and B1 (ARM64EC modules as signed copies, packing tools): pending-prs/nojit-packed-wine.

## What it does (env MADEIRA_NOJIT=1, only in ARM64EC sessions, i.e. in xtajit64.dll)
- FEXCore: no JIT dispatcher is made (it is generated code, and a no-JIT process has no executable memory). The SRA register layout the frontend needs comes from the emitter's static tables (MakeInterpSignalDelegatorConfig). Code buffers are plain RW (the interpreter never runs code from them). The CPU backend is our IR interpreter (pending-prs/nojit-interp, now included in this patch).
- Module.S (signed into xtajit64): two small hand-written entry points replace the dispatcher's generated EnterEC and EnterECFillSRA, with the same register contract. InterpEnterEC stores the x64 registers (ARM64EC mapping), NZCV and the target RIP into the CpuStateFrame, moves to the emulator stack and calls the interpreter. When the guest RIP is ARM64EC code (EC bitmap test, as at the JIT loop top), it fills the registers back and leaves through the existing ExitFunctionEC.
- InterpCore::RunEC: the loop (EC bitmap check, suspend doorbell, block lookup/compile, run). Starts from the native FPCR (MXCSR rounding).
- Module.cpp: picks the glue in ThreadInit, skips the dispatcher-scan patch, X64ReturnInstr is RW, the "WINE_IOS_JIT_RW/RX missing" FATAL line is replaced by a [nojit-x64] line. Faults: a fault while the interpreter runs guest code is raised to the guest (frame state, RIP of the guest instruction); a guest code write caught by the SMC tracker is retried without touching the interpreter's own instructions. Suspend: at a block boundary, continue from the packed x64 context (same as the JIT's brk #0xCAFE path).
- CMake option MADEIRA_NOJIT_SECTION_ALIGN (default OFF): links xtajit64 with 64K sections so pe2dylib can pack it.
- App (rev 4 of NoJitPacked): exports MADEIRA_NOJIT=1; two more dev-screen buttons and test-hooks commands: "No-JIT test: ARM64EC Minesweeper" (nojit-test-ec) and "No-JIT test: x64 program" (nojit-test-x64); env.MADEIRA_NOJIT_AUTOSTART = ec | x64 picks the autostart test.
- test/nojit-hello-x64.exe: a 5 KB x64 GUI program (window, click counter, 0.5 s timer; kernel32/user32/gdi32 only, no C runtime). Source next to it.

## Files
- fex/nojit-x64-interp.patch: whole change on willfaust/FEX ios-port-2607 @1dc6ed49 + build/fex-patches/0001 (includes the interpreter sources and the old hooks-2607.diff; do NOT apply those separately). fex/b2-only.patch: just this step's change on top of the interpreter, for reading.
- app/NoJitPacked.swift (replaces nojit-packed-wine/app/NoJitPacked.swift), app/edit_cv_b2.py (after edit_cv.py), app/edit_hooks_cmd_b2.py (after edit_hooks_cmd.py).
- test/nojit-hello-x64.c, test/nojit-hello-x64.exe (sha256 a91c0f56...87f7a).

## Build steps (build thread, side build "Madeira NoJIT 11", never main or nightly)
Base: the NoJIT 10 sources (nojit-packed-wine rev 4 app + Wine), plus B1 (nojit-packed-wine src rev 5 + tools, not built yet).
1. Wine: nojit-packed-wine/src rev 5 (ios_nojit_packed.inc takes ARM64EC images), same hooks as before.
2. FEX: after build/fex-patches, `git -C FEX apply fex/nojit-x64-interp.patch` (if the tree has more FEX patches than 0001 and a hunk fails, use `git apply -3` and say which file). ARM64EC configure gets `-DMADEIRA_NOJIT_SECTION_ALIGN=ON`. Only xtajit64.dll needs rebuilding; the native iOS FEX libs and wow64 can stay as in NoJIT 10 (the interpreter files were compile-checked for arm64ec and aarch64-mingw here, not for the iOS-native libs).
3. App: copy app/NoJitPacked.swift over the old one; run nojit-packed-wine/app/edit_cv.py then app/edit_cv_b2.py on ContentView.swift; nojit-packed-wine/app/edit_hooks_cmd.py then app/edit_hooks_cmd_b2.py on SavesAndShortcuts.swift.
4. Copy test/nojit-hello-x64.exe into Madeira.app/arm64ec-windows/ (pure x64: not packed, the interpreter only reads it).
5. Pack before signing: `nojit-pack.py <Madeira.app> --arch a64,ec --ec-copies 6 --ec-copies-rest 0` (aarch64 copies as in NoJIT 10). Check that xtajit64.dll is packed (no "4K sections" skip line).
6. Version 0.2.195-nojit11, same test bundle ID.

## Test (JIT OFF)
1. Dev screen "No-JIT test: ARM64EC Minesweeper" (or test-hooks command `nojit-test-ec`). Pass = Minesweeper playable in an ARM64EC session. Log: `[nojit-x64] FEX interpreter mode`, `[nojit] FEX interpreter backend active`, `[nojit-packed] map ... xtajit64.dll`.
2. Then "No-JIT test: x64 program" (`nojit-test-x64`). Pass = a window "x64 without JIT: clicks N, timer ticks M" whose tick count goes up and whose click count goes up on a tap.
Either way the `[nojit-x64]` / `[nojit]` lines and any .ips say where it stopped.

## Off line
```
env.MADEIRA_NOJIT = 0
```

## Checks done here (Dec 11)
- ARM64EC compile + link of xtajit64 (libarm64ecfex.dll) with llvm-mingw 20260421 (the pinned version), FEX_IOS_HOST flags as build/fex-arm64ec/build.sh: OK. The static_asserts on the frame offsets the glue uses pass. Disassembly: InterpEnterEC/FillSRA/exit as written, `bl InterpRunEC` is a direct native call.
- With MADEIRA_NOJIT_SECTION_ALIGN=ON: SectionAlignment 0x10000; pe2dylib packs it (137 x18 sites, 6 TEB reads retargeted to slot 6); checkdylib: the only non-x18 differences are those 6 `ldr #0x898 -> #0x30` (expected; checkdylib does not know that rewrite yet).
- WoW64 (aarch64-mingw) wow64fex build with the patch: OK.
- The patch applies cleanly on a fresh 1dc6ed49 + 0001 and gives the same tree.
- Not checked: Swift (no iOS toolchain here), iOS-native FEX libs, anything on a device.

## Watch (unproven, from reading the code)
- Wine side: how no-JIT Wine treats PAGE_EXECUTE_* protects on x64 pages (FEX's SMC tracker asks for them) and x64 image maps. A failure there shows as a Wine log line or a loop of `[nojit-x64] guest code write` lines.
- Guest faults: they are taken inside xtajit64's signed copy; step A's review notes that Wine's fault path may not know signed-copy PCs. The first guest exception will show it.
- Speed: unmeasured. Expect simple 2D only.
