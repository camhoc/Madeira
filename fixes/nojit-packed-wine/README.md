fix: nojit-packed-wine
kind: feature
off: env.MADEIRA_NOJIT_PACKED = 0
test-default: on in the no-JIT SIDE BUILD only (NoJitPacked.on falls back to madeira_nojit_probe_build(), and needs Madeira.app/nojit/manifest.txt); off in nightly (no define, no nojit folder)
games: none (engine: no-JIT step A, ARM64 Windows programs with JIT off)
retest: none (side build only)
status: STEP A DONE Dec 10: Minesweeper (ARM64) playable with JIT off on NoJIT 10 (iPad). Side builds only.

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

## Notes from NoJIT 4 (Dec 10)
- Installed on the iPad with JIT off, and the startup probe passed (0 failed). The Minesweeper button only shows in the dev screen's portrait layout, because landscape shows only the game surface. Next no-JIT build: also put the button in the landscape / library UI.
- On the PC with LLVM 21, Swift's own ld64.lld is on PATH and can't make iOS files. pe2dylib.py now prefers /usr/bin/ld64.lld (env PE2DYLIB_LD overrides it).
- rev 2 (for the NEXT no-JIT build, not sent as its own build, because the iPad driver can rotate the iPad): edit_cv.py adds startNoJitTest(from:), the env.MADEIRA_NOJIT_AUTOSTART = 1 line (starts the test 5 s after the app opens) and a "nojit-test" test-hooks command (app/edit_hooks_cmd.py on SavesAndShortcuts.swift). The button uses the same function. Not compiled yet.

## NoJIT 4 result (Dec 10, iPhone + iPad, JIT off) and rev 2
- Big step: Wine started with no JIT pool. explorer.exe and ntdll ran from their signed copies ("redirected PC ... → 0x12424a9d0", bt[1] ntdll.dll.c1.dylib), and the loader got as far as relocating explorer.exe.
- Wall, the same on both devices: `[prot-img] #1 ... rva 0x10000 new_prot=0x4 ... section #0 '.text' rva 0x10000+0xe544`, then `[mach_exc] UNHANDLED #1 pc=..._platform_memmove+0xa8 addr=0x1140de544 ... PROTECTION_FAILURE`, lr NtProtectVirtualMemory. The IAT sync skips .text only up to its VirtualSize (0x1e544) and memmoves the rest of that page (up to the next section at 0x20000) into the signed copy. That range is read-only there.
- Fix (src rev 2): code ranges are registered up to the next section, which is the whole read-only segment, so the sync skips all of it. Also: the 64K check refused copies that dyld put on a 16K boundary (explorer copies 0-2, ntdll copies 0-1 on the iPad), so the check is now 16K.
- Online: searched the iOS dlopen / signed text-page write PROTECTION_FAILURE symptom and found nothing relevant (the cause is in our own sync code).

## NoJIT 5 result (Dec 10, iPad) and rev 3
- The rev 2 fix worked: explorer's .text protect round trip (prot-img #1-#12) went through. The next wall: `[bus-data-av] ... addr=0x124b5c000` (the first byte of explorer.exe copy #0, region prot=1 max=3), memmove from NtProtectVirtualMemory, src = view+0x40, 0xfe0 bytes. The protect-time sync copies the view's header page into the copy, and pe2dylib made the header segment read-only.
- Fix (tools rev 3): pe2dylib makes the header segment rw. Only the packing step changes; Wine and app are the same as NoJIT 5.
- Online: no relevant hits (our own sync path), same as NoJIT 4.

## NoJIT 6 result (Dec 10, iPad 15:21) and the design change it forces
- rev 3 worked: no explorer write any more, and 13 modules ran from signed copies (through gdi32, win32u).
- Wall: crash report Madeira-2026-12-10-152149.ips: `EXC_BAD_ACCESS (SIGKILL) KERN_PROTECTION_FAILURE at 0x71ff1e080c`, `termination namespace CODESIGNING, indicator Invalid Page`; region `mapped file 71ff1c0000-71ff1f0000 r--/rw-`. 0x71ff1e080c = win32u view + 0x3080c = win32u's AddressOfEntryPoint. Caller 0x12877e5c0 = ntdll copy + 0x425c0 (just past LdrGetDllPath: the loader calling DllMain).
- Meaning (proven by this report): with JIT off, iOS KILLS the app outright when code jumps to a non-executable page (CODESIGNING, not a catchable EXC_BAD_ACCESS). With JIT on, that jump was a catchable fault that Madeira redirected to the pool copy. Every "PE address -> copy" redirect that relies on an exec fault therefore cannot exist without JIT. The view must never be jumped to.
- Next design (rev 4): make the signed copy BE the module. The Wine view for a packed image gets created ON the signed copy's memory (like virtual_create_builtin_view over existing memory), so DllBase, exports, the entry point and IAT values are all copy addresses and no translation is needed. Needs: map_image_into_view hook, relocation skipping in read-only code (ntdll/win32u literals are already adr'd), protect of code pages kept as a no-op success, the view freed back to the copy pool at unmap.
- Online: searched the CODESIGNING "Invalid Page" kill when executing a non-executable page; nothing relevant beyond generic code-signing crash threads.

## Rev 4 (written Dec 10, for NoJIT 7): the Wine view IS the signed copy
- virtual_map_image: with the switch on, an aarch64 image that has a free signed copy is not mapped from the file at all. ios_nojit_packed_map reads the file's headers and writable sections straight into the copy, applies DIR64 relocations for the copy's own address, writes ImageBase = copy, and creates the Wine view over the copy (create_view on existing memory, like virtual_create_builtin_view). So DllBase, exports, entry points, IATs and unwind tables are copy addresses: nothing ever jumps to a non-exec page, and nothing is registered in the JIT mapping table (no translation, no sync).
- mprotect_exec, first step: inside such a view the code segments are never mprotect'ed (signed r-x stays), header/data get the asked protection without exec.
- delete_view never unmaps a signed copy; the copy is free again when its view goes. A copy freed at process death (ios_jit_reclaim_process) that still carries the dead process's view gets that view removed by the next taker. A reused copy's data/header are made writable before refilling.
- Child processes: no pool copy of the session ntdll any more. A same-machine child maps ntdll once more (ios_load_child_nojit_ntdll, modelled on the x64-child ios_load_child_ec_ntdll), which lands on its own signed copy; its entry points go in the child's ident (IOS_PFUNC), and the dispatcher slots are written as load_ntdll_functions does. call_raise_user_exception_dispatcher uses IOS_PFUNC when the switch is on.
- ARM64EC images keep the rev 2 path (not packed in this build anyway). All of it only when env MADEIRA_NOJIT_PACKED=1; the old rev 2 code is still there for anything rev 4 does not take.
- Host test: test/harness.c `./h view.img d <aarch64 ntdll.dll>`: 195/195 relocations right, protect skips code, 2 copies then refusal, unmap frees, peb release + stale view removal. PASSED.
- Build: same steps as before, `--copies 8` (each process now needs its own ntdll copy too; 8 is a guess, the log says `no free signed copy` if it runs short). Version 0.2.195-nojit7.

## NoJIT 7 result (Dec 10, iPad 17:12) and the pack fix for NoJIT 8
- Rev 4 worked: 46 modules mapped AS signed copies, three processes (explorer, services, a second child) each ran their own ntdll copy, a dead process's copies were freed and reused (log nojit7-madeira-log.txt).
- Wall: `map ... cryptbase.dll: no free signed copy`. cryptbase is loaded with LoadLibrary (advapi32), so the import closure missed it and it shipped ONE copy; explorer held it, the third process's load fell back to the normal map and the jump into it was the same CODESIGNING kill (Madeira-2026-12-10-171215.ips).
- Fix (tools/nojit-pack.py only, no Wine/app change): common set = import closure of the start-up exes PLUS a list of DLLs Wine loads at run time (DYNAMIC, 82 files, ~65 MB); defaults now --copies 8 for that set and --copies-rest 2 for everything else. Measured on 181's files: about 620 MB of copies.

## NoJIT 8 result (Dec 10, iPad, JIT off) and the fix for NoJIT 9
- Got further again: no crash, 57 modules mapped as signed copies, no "no signed copy" line, the Windows desktop showed (~100 s). Minesweeper did not open: `import_dll Loading library comctl32.dll (which is needed by L"C:\windows\system32\winemine.exe") failed (error c000007b)` (also in explorer, line 905).
- Cause (from code + log, no log line names the file loaded): the app seeds `[WineProc] winsxs: 64-bit Common-Controls 6.0 seeded (arm64_, ARM64EC comctl32_v6, native ARM64 session)` (comctl-v6-native-target, 188). winemine's manifest asks for Common-Controls 6.0, actctx finds that arm64_ entry, and its file is the ARM64EC (machine AMD64) comctl32_v6, which a native ARM64 process can't load = c000007b. No `[nojit-packed] map` line for comctl32 because rev 4 only takes ARM64 images.
- Fix: NoJitPacked.exportEnv sets MADEIRA_WINSXS_COMCTL_NATIVE=0 (the existing off switch of comctl-v6-native-target), so the no-JIT build leaves that entry out and comctl32 v5 (aarch64-windows, packed x8) is used. App-only change; Wine and the pack are unchanged.

## NoJIT 9 result (Dec 10, iPad, JIT off): MINESWEEPER OPENS. Fix for NoJIT 10: input
- With JIT off: no .ips, 65 signed copies, comctl32 loaded as a signed copy. The WineMine window shows its menu, its counters and a 9x9 grid.
- Taps did not reach it: `[tap] PlatformGroupContainer at 81,156 (6%,19%) on the library`, and the tap hook answered "needs a running game". ContentView shows the full-screen sessionBody only while `library.current != nil` (a library game). The test session isn't one, so the library stayed up over the Wine surface and took the touches.
- Fix (app only, edit_cv.py + edit_hooks_cmd.py rev 3, NoJitPacked.swift): `NoJitPacked.session.shown` is set when the test starts. ContentView then shows sessionBody for it (and doesn't hide MetalHostView on resume), and the key/tap test hooks accept it. Wine and the pack are unchanged.

## NoJIT 10 result (Dec 10, iPad, JIT off): MINESWEEPER PLAYABLE
- The finger works trackpad-style: a drag moves the pointer and a tap opens a square ("1"). The timer runs, and F2 sent through the test hook starts a new game. Touches go to MetalBackedView. No .ips, 65 signed copies (nojit10-madeira-log.txt, nojit10-tile-open.jpg). The controller was not tried.
- So step A is done: an ARM64 Windows program runs and plays in Madeira with JIT off, with every Windows module running from code signed into the app.

## Step B (x64 through the interpreter), B1 written Dec 10 (rev 5, not built)
Plan: plans/nojit-step-b-x64-plan.md.
- src/ios_nojit_packed.inc rev 5: ios_nojit_packed_map also takes ARM64EC images (machine AMD64 with .hexpthk/.a64xrm, manifest arch `ec`). After the fill it runs update_arm64ec_ranges, as map_image_into_view does, so the EC code bitmap and the entry point are right. Pure x64 images keep the normal map, because the interpreter only reads them. Harness: `EC_PE=<arm64ec ntdll.dll> ./h ...` maps arm64ec ntdll as a signed copy (628 relocations) and calls the EC ranges once. PASSED.
- tools/pe2dylib.py: also retargets FEX's hand-written TEB read (Module.S `mrs xN, TPIDRRO_EL0; and xN, xN, #~7; ldr xN, [xN, #0x898]`; Wine patches that placeholder at load today) to TSD slot 6.
- tools/nojit-pack.py: ARM64EC common set = same roots + DYNAMIC + xtajit64.dll. New flags --ec-copies / --ec-copies-rest (0 = not packed). Dry run on 181's arm64ec-windows, 1 copy: 77 modules, 79 MB, checkdylib 0 bad on all 77. SKIPPED: xtajit64.dll (FEX itself) and winemetal.dll, both linked with 4K sections. FEX must be linked with `-Wl,--section-alignment=0x10000` (build thread).
- Sizes: ARM64EC common set ~85 MB per copy. Suggested for the x64 side build: aarch64 as now (8/2) + `--ec-copies 6 --ec-copies-rest 0`, which comes to about 1.1 GB of copies in total.
- Not testable alone: FEX (xtajit64) currently makes its JIT dispatcher at process start, which needs executable memory. B2 (FEX interpreter mode in the ARM64EC frontend, plus signed glue in Module.S) comes first. See HANDOFF-STEP-B.md.
