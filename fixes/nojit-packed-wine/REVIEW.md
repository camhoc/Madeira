# REVIEW: nojit-packed-wine
- Author: Claude (thread "Make Madeira run without JIT"), Dec 10 2026. Credits: camhawk.
- Licences: src/ios_nojit_packed.{h,inc} LGPL-2.1-or-later (included by Wine's virtual_ios.c and friends). tools/pe2dylib.py, checkdylib.py, nojit-pack.py LGPL-2.1-or-later (pe2dylib's x18 rules are ported from Madeira Wine's ios_jit_patch_x18). app/NoJitPacked.swift GPL-3.0-or-later (Madeira app). The packed dylibs are Wine's own LGPL DLLs from the same build: the build's source zip covers them. No BCD, no outside code, no AGPL.
- Off by default everywhere except the no-JIT side build; nightly gets no nojit folder, so NoJitPacked.on is false there even if the code is merged.
- Own checks: test/harness.c (host, x86-64 + ASan): manifest read, copy pick, header compare, fill + relocation (ntdll: 195 data fixups + 265 adr'd in code = all 460 DIR64), child copy, copy exhaustion, release on process end. pe2dylib + checkdylib on all 140 packable aarch64 files from 181: 0 bad words. nojit-pack.py dry run on 181's aarch64-windows: 140 modules, 345 MB.
- Not checked: compile of the hooked Wine files and Swift (no iOS toolchain here; the side build is the compile check); anything on a device.
- Risks: signal paths that test "is this PC in the JIT pool" do not know signed copies (only matters for faults inside Windows code); dlopen runs under Wine's virtual mutex.
