#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Remove only the redundant ARM64EC doorbell check on the selected WoW64 path."""
import sys
from pathlib import Path
src = Path(sys.argv[1]) if len(sys.argv)>1 else Path('src/FEX')
core = src / 'FEXCore/Source/Interface/Core'
p = core / 'JIT/JIT.cpp'
code = p.read_text()
a = '#ifdef _WIN32\n  static constexpr uint16_t SuspendMagic {0xCAFE};'
assert code.count(a) == 1
inc = '#include "Interface/Core/LookupCache.h"'
assert code.count(inc) == 1
if '#include "Interface/Core/nf7_l1.h"' not in code:
    code = code.replace(inc, inc + '''
#if defined(FEX_IOS_HOST) && defined(_WIN32) && !defined(ARCHITECTURE_arm64ec)
#include "Interface/Core/nf7_l1.h"
#endif''')
assert 'Config.NeedsPendingInterruptFaultCheck = true;' in (core/'Core.cpp').read_text()
assert 'InterruptFaultPage' in (src/'Source/Windows/WOW64/Module.cpp').read_text()
assert 'SuspendDoorbell' not in (src/'Source/Windows/WOW64/Module.cpp').read_text()
idx = code.index('void Arm64JITCore::EmitSuspendInterruptCheck()')
assert idx < code.index('InterruptPageOffset',idx) < code.index(a)
replace = '''#ifdef _WIN32
#if defined(FEX_IOS_HOST) && !defined(ARCHITECTURE_arm64ec)
  // Madeira WoW64 never publishes a CHPE suspend doorbell. The write to
  // InterruptFaultPage above is what triggers a pending suspension here.
  // Keep the original sequence on every other path, including ARM64EC.
  if (Nfsw7::Enabled && CTX->Config.NeedsPendingInterruptFaultCheck) {
    return;
  }
#endif
  static constexpr uint16_t SuspendMagic {0xCAFE};'''
p.write_text(code.replace(a,replace))
print('Selected WoW64 emitter keeps InterruptFaultPage and omits the unused ARM64EC check')
