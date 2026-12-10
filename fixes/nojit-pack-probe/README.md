fix: nojit-pack-probe
kind: feature
off: env.MADEIRA_NOJIT_PROBE = 0
test-default: on in the no-JIT SIDE BUILD only (compiled with -DMADEIRA_NOJIT_PROBE_BUILD); off in nightly (no define)
games: none (engine: no-JIT feasibility)
retest: none
status: rev 1 PASSED on Cameron's iPhone Dec 10 (NoJIT 1); rev 2 written (adds step 5)

# No-JIT feasibility probe: Windows DLL code packed into a signed dylib

Cameron's call Dec 10 2026: really do no-JIT, by packing Wine's ARM64 Windows DLLs into the signed app ("pack DLLs into the app"), starting with a short feasibility test. This is that test. Thread: "Make Madeira run without JIT" (cmsg_01RYsSHVyBApabNeqTgzQudY5ThwthF9pacRNgnMYKkUNB).

## Why
On iOS, Madeira copies every ARM64EC/aarch64 PE image into the JIT pool (virtual_ios.c mprotect_exec copy path; FEX IosJitAlias.cpp), because iOS will not execute file-mapped PE code. With no JIT there is no pool, so the x86 interpreter alone can't make Madeira run without JIT.

## What it does
At app start, if env.MADEIRA_NOJIT_PROBE is on, it writes these lines to madeira-log.txt:
1. Whether JIT is on (CS_DEBUGGED). A real result needs JIT OFF.
2. It dlopens `<app>/nojit/a64-msvcrt.dylib` and `a64-kernelbase.dylib`. These are Madeira 181's aarch64-windows msvcrt.dll and kernelbase.dll, converted by tools/pe2dylib.py.
3. It calls msvcrt `strlen("madeira")` and `abs(-42)` natively. Expected: 7 and 42.
4. It puts a fake TEB in pthread TSD slot 6 and calls kernelbase `GetLastError`, whose original code is `ldr w0, [x18, #0x68]` (rewritten at build time to read TSD slot 6). Expected: 0x1234.

5. (rev 2) It copies a64-msvcrt.dylib twice into Documents/nojit-copies/, dlopens both, and checks that they are two separate images with separate .data. This matters because Wine runs several Windows processes inside one iOS process, and each one needs its own copy of a DLL. It also calls strlen in both.

Pass = every line OK with JIT OFF, and the last line says `0 failed step(s)`.

## Build steps (build thread, SEPARATE side build, not nightly)
1. Copy `app/MadeiraNoJitProbe.c` and `app/MadeiraNoJitProbe.h` into app/Madeira/ and add the .c to the Madeira target. Compile it with `-DMADEIRA_NOJIT_PROBE_BUILD` in the side build only.
2. Add to Madeira-Bridging-Header.h: `#import "MadeiraNoJitProbe.h"`
3. In MadeiraApp.swift `init()`, right after `KillList.apply()`:
```swift
        // (nojit-pack-probe) no-JIT feasibility probe; on only in the no-JIT side build; off: env.MADEIRA_NOJIT_PROBE = 0.
        if MadeiraConfig.flag("MADEIRA_NOJIT_PROBE", fallback: madeira_nojit_probe_build() != 0) {
            var buf = [CChar](repeating: 0, count: 4096)
            let docs = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask).first?.path ?? ""
            let fails = madeira_nojit_probe(Bundle.main.bundlePath, docs, &buf, buf.count)
            for line in String(cString: buf).split(separator: "\n") {
                LogStore.shared.log(String(line), level: fails == 0 ? .success : .error)
            }
        }
```
4. Copy `dylibs/a64-msvcrt.dylib` and `dylibs/a64-kernelbase.dylib` into the bundle at `Madeira.app/nojit/`, signed like the gl/ and d3d12/ dylibs. They are linker ad-hoc signed; KravaSigner re-signs them.
5. Optional: regenerate the dylibs from the build's own `aarch64-windows/msvcrt.dll` and `kernelbase.dll` with `python3 tools/pe2dylib.py <dll> <out.dylib>` (needs `pip install pefile` and `ld64.lld`). Then run `python3 tools/checkdylib.py <dll> <out.dylib>`; it must report `0 bad`.

## Host checks done (x86 Linux, not a device)
- The converter ran on 181's arm64ec ntdll, kernel32, kernelbase, user32, win32u, gdi32, ucrtbase and msvcrt, and on aarch64 msvcrt and kernelbase. For every one: layout OK, and every rewritten word is a correct round-trip branch (checkdylib: 0 bad).
- I disassembled the GetLastError trampoline: `mrs x0, TPIDRRO_EL0; and x0, x0, #~7; ldr x0, [x0, #0x30]; ldr w0, [x0, #0x68]; b back`.
- The probe C file passed a syntax check (aarch64 clang). It hasn't been compiled against the iOS SDK; the laptop compile check is still needed.
- Survey of all 529 ARM64 DLLs in 181:
  - 0 arm64ec DLLs have relocations in code. 2 aarch64 DLLs do (ntdll, win32u syscall-stub literals); the converter needs a rewrite for those later.
  - 16 DLLs use 4K section alignment and need relinking at 16K or 64K (xtajit64, xtajit, d3d9/10/11/12, dxgi, winemetal, nvapi64, faultrep, tftrace-x64, madeira_d3d12, d3d12core).
  - About 62,000 x18 sites in total.

## Not checked
- Whether iOS loads these dylibs with JIT off. That is the point of this test.
- Whether slot 6 is really free on iOS 27. The probe logs its old value.

## Results
- rev 1, Dec 10 00:07 MT, Cameron's iPhone (iOS 27.3), build "Madeira NoJIT 1": JIT OFF (cs 0x22003305), strlen = 7, abs = 42, GetLastError = 0x1234 via slot 6 (slot held 0 before), 0 failed. PASS.

## Rev 2 change for the build thread
The C signature changed: `madeira_nojit_probe(app_dir, docs_dir, buf, len)`. Use the Swift hook in step 3 above, which now passes Documents.
- rev 2, Dec 10 01:08 MT, Cameron's iPhone, "Madeira NoJIT 2": steps 1-4 OK again. Step 5 FAILED: dlopen of a copy made in Documents gives "code signature invalid ... (errno=1)". Apple DTS (developer.apple.com/forums/thread/773210) says iOS dlopen only takes libraries built into the OS or embedded in the app. So per-process copies must ship in the bundle. (The rev 2 probe also printed copy2's error for copy1, because dlerror reuses one buffer; fixed in rev 3.)

## Rev 3 change for the build thread (NoJIT 3)
- Updated app/MadeiraNoJitProbe.c and .h. Step 5 now loads `Madeira.app/nojit/copies/a64-msvcrt-c1.dylib` and `-c2.dylib`.
- Copy `dylibs/copies/a64-msvcrt-c1.dylib` and `a64-msvcrt-c2.dylib` into `Madeira.app/nojit/copies/`, signed like the other nojit dylibs. Check them against SHA256SUMS. They are two builds of the same DLL that differ only in install name, so their signatures differ.
- The Swift hook is unchanged from rev 2.
