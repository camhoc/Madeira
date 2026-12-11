# REVIEW: nojit-x64-interp
- Author: Claude (thread "Run x64 programs without JIT"), Dec 11 2026. Credits: camhawk.
- Licences: the FEX changes are Madeira modifications in Madeira's FEX fork (GPL-3.0-or-later per the fork's LICENSE-MADEIRA.md; new interpreter files carry SPDX MIT as written Dec 10). App Swift GPL-3.0-or-later. Test program GPL-3.0-or-later, our own. No BCD, no outside code, no AGPL. Never for FEX-Emu upstream (rule 6).
- Off: env.MADEIRA_NOJIT = 0 (FEX then behaves exactly as without the patch, except the CodeBuffer exec flag which is computed from the same switch). Only the no-JIT side build exports MADEIRA_NOJIT=1. The 64K section alignment is a CMake option, OFF by default.
- Own checks: see README "Checks done here".
- Risks: (1) the interpreter abandons its C++ frames on a guest fault; a fault while it holds a lock (it does not hold one while running guest code; CompileBlock runs with InGuest = 0) would deadlock. (2) Faults inside xtajit64's signed copy depend on Wine's fault path knowing those PCs (step A risk). (3) Self-modifying x64 code relies on the tracker's unprotect working in no-JIT Wine. (4) Interp files not compiled for the iOS-native FEX libs.
