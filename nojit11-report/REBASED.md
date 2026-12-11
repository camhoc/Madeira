# nojit-x64-interp rebased onto a43e0b91 + build/fex-patches 0001-0037

Apply from the FEX root: `git apply nojit11-report/rebased.patch` (checked: applies to fex-files/ of d6e0d362).
sha256 f90a8ab2b0a620536049d25660da1551d6c8cb9c757862a7b9d65c08b7b659c6

Changes vs the 1dc6ed49 patch:
- Interp/*.cpp/h: the interpreter's FEX-2611.1 version (your IR.json = 2611.1 + GuestWindow + 2 x87 ops) with the B2 changes merged.
- CodeBuffer RW in no-JIT mode moved to SharedCodeBufferManager.cpp (CPUBackend.cpp untouched).
- ContextImpl ctor: HostFeatures.ProcessFeatures.SupportsSVE128/256 (2611 layout), also BF16/I8MM/DotProd off.
- Module.cpp: FromInterp on your iOS RethrowGuestException(Thread, ...); your assert/ForcedAssert blocks kept;
  NOJIT frame asserts added beside yours (rip/gregs/xmm/flags offsets are the same in your CoreState.h).
- IosNoJitInterp is a .word in Module.S beside IosRetToJit (not new data in Module.cpp).
Cloud check: Interp/*.cpp + SharedCodeBufferManager.cpp compile for arm64ec against your headers (on a 2611.1 tree).
Not checked here: Core.cpp, Arm64Emitter.cpp, Module.cpp, Module.S (need your Madeira-only headers).
