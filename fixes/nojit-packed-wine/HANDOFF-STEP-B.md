# Handoff: no-JIT step B (x64 programs through the interpreter), Dec 10 2026, from thread "Make Madeira run without JIT"
His calls: Dec 10 ~8 PM MT, really do no-JIT by packing DLLs. Dec 11 02:56 UTC, next step = x64 via the interpreter, kept in this project as SIDE BUILDS ONLY (never main or nightly). Rules: project instructions. Rule 14: search online at every wall, BEFORE writing the "Online:" line. Rule 18: Fix Book header + off line. Short posts.

## State
- Step A DONE (NoJIT 10, iPad, JIT off): ARM64 Minesweeper is playable, every Windows module runs from signed copies packed in the app. Fix folder: pending-prs/nojit-packed-wine (README has every NoJIT 4-10 result). Memory: nojit-packed-wine.md, porthole-nojit.md.
- How step A works: tools/pe2dylib.py turns each PE into an iOS dylib with the image at its exact RVAs (code r-x, signed, x18 rewritten to TSD slot 6). Wine's virtual_map_image -> ios_nojit_packed_map creates the Wine view ON a free signed copy (filled from the file and relocated), so no code address ever points at unsigned memory. With JIT off, a jump to a non-exec page is an uncatchable SIGKILL (NoJIT 6 .ips). Each child process maps its own ntdll (ios_load_child_nojit_ntdll). The app (NoJitPacked.swift) starts Wine with no JIT pool.
- B1 written, not built (README "Step B"): loader rev 5 takes ARM64EC images; pe2dylib retargets FEX's Module.S TEB triplet; nojit-pack packs arm64ec-windows (77 modules OK, 1 copy). BLOCKERS: xtajit64.dll (FEX) is linked with 4K sections and needs `-Wl,--section-alignment=0x10000`; FEX makes a JIT dispatcher at startup.
- Interpreter: pending-prs/nojit-interp. src = upstream FEX 2611.1 version (7,646/7,647 FEX ASM tests on an x86 host). src-2607 = ported to Madeira's FEX pin (willfaust/FEX ios-port-2607 @1dc6ed49, public: `git clone -b ios-port-2607 https://github.com/willfaust/FEX`); compiles there. Its x86-host tests were blocked because that fork's Dispatcher asserts on x86, so interp mode must not create the Dispatcher. Switch env.MADEIRA_NOJIT = 1. Interp mode turns off SVE/AFP/RPRES/FCMA etc.

## B2 = the work left (in order)
1. FEX interp mode in the ARM64EC frontend (Source/Windows/ARM64EC/Module.cpp, ProcessInit ~946, ThreadInit ~2021): skip Dispatcher::Create (FEXCore Core.cpp InitCore ~475) and anything that allocates executable memory. InterpCore is the backend (Core.cpp InitializeCompiler hook in hooks-2607.diff).
2. Signed glue in Module.S, replacing the JIT dispatcher's generated EC entry points (Dispatcher.cpp EmitDispatcher ~95-330):
   - AbsoluteLoopTopAddressEnterEC: ntdll's x64 dispatch jumps here with the x64 state in the ARM64EC register mapping (FEX's x64::SRA in Arm64Emitter.cpp ~58 is chosen to match it), the target in EC_CALL_CHECKER_PC_REG, and the CPU area in EC_ENTRY_CPUAREA_REG. JIT: STATE = cpuarea->EmulatorData, store rip, swap to the emulator stack, RSP SRA = native sp, FillSpecialRegs. Interp glue: store every SRA GPR/FPR + NZCV-derived flags into the CpuStateFrame (exactly as the JIT's SpillStaticRegs layout does), swap stacks, call C++ (InterpCore loop).
   - The C++ loop runs IR blocks until the guest RIP is ARM64EC code (EC bitmap test, as at the dispatcher loop top), then returns. The glue fills the SRA registers from the frame (FillStaticRegs layout), sets sp = guest RSP, x9 = target, and branches to ExitFunctionEC (Module.S, already signed).
   - Also: EnterECFillSRA (entered from exception/suspend paths with the state already in the frame), Module.cpp's IsDispatcherAddress checks (Config.DispatcherBegin/End), JIT callbacks (HandleCallback -> InterpCore::RunCallback), and exceptions inside the interpreter (map a host fault in interpreter C++ code to the guest RIP: InterpCore::CurrentGuestRIP; ResetToConsistentState ~1339 assumes JIT code).
   - SMC: FEX invalidates blocks on guest code writes; the interpreter's block cache must drop them too (InterpCore::ClearCache / per-range invalidation).
3. Build (build thread): FEX with the interp sources + `-Wl,--section-alignment=0x10000`; Wine with the current hooks; nojit-pack `--arch a64,ec --ec-copies 6 --ec-copies-rest 0`. The app's no-JIT test needs a second button/hook command for an x64 program in an ARM64EC session.
4. Tests: first ARM64EC winemine in an ARM64EC session (FEX loads in interp mode; little x64 code). Then a tiny x64 GUI program built with mingw (x86_64-w64-mingw32): a window, a click counter, a timer.

## Watch out
- Hand-written TEB reads in FEX Module.S must stay the exact triplet (pe2dylib retargets it to slot 6). Any new asm that needs the TEB must use the same triplet.
- Everything executable must be in a signed image: no trampolines, no generated stubs, no RWX.
- Speed will be far below JIT (unmeasured guess 20-100x). Keep expectations at simple 2D.
- Local work dirs (/tmp/nj4, /tmp/pk, /tmp/fexios) are lost when a container ends. Everything that matters is in the fix folders.

## Step B2 (Dec 11)
Written and compile-checked in pending-prs/nojit-x64-interp (thread "Run x64 programs without JIT"). Build = NoJIT 11 there.
