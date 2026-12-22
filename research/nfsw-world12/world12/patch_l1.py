#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Run after patch_fex7.py. Specialize only the fixed NFSW WoW64 L1 probes."""
from pathlib import Path
import sys
src = Path(sys.argv[1]) if len(sys.argv)>1 else Path('src/FEX')
core = src / 'FEXCore/Source/Interface/Core'
header = core / 'nf7_l1.h'
if header.exists() or not (core / 'nf7_initial.h').is_file():
    raise SystemExit('Apply patch_fex7.py first and patch_l1.py only once')
guard = '#if defined(FEX_IOS_HOST) && defined(_WIN32) && !defined(ARCHITECTURE_arm64ec)'
def sub(s, before, after):
    if s.count(before)!=1: raise RuntimeError(f'unexpected source: {before}')
    return s.replace(before,after)
m = src / 'Source/Windows/WOW64/Module.cpp'
h = core / 'LookupCache.h'
b = core / 'JIT/BranchOps.cpp'
d = core / 'Dispatcher/Dispatcher.cpp'
mi = '#include <FEXCore/Config/Config.h>'
module = sub(m.read_text(), mi, mi+'\n'+guard+'''
#include "../../../FEXCore/Source/Interface/Core/nf7_l1.h"
#endif''')
start = '  FEXCore::Config::Set(FEXCore::Config::CONFIG_IS64BIT_MODE, "0");'
module = sub(module, start, start+'\n'+guard+'''
  {
    // All threads construct their LookupCache after this process-wide decision.
    FEX_CONFIG_OPT(NfswExecutable, APP_CONFIG_NAME);
    const auto& Exe = NfswExecutable();
    const std::string_view Name{Exe.data(), Exe.size()};
    Nfsw7::Enabled = Nfsw7::Target(Name) && Nfsw7::FirstBytes(Name, getenv("MADEIRA_NFSW_FEX"), 0) != 0;
    if (Nfsw7::Enabled && !FEXCore::Config::Exists(FEXCore::Config::CONFIG_DYNAMICL1CACHE)) {
      FEXCore::Config::Set(FEXCore::Config::CONFIG_DYNAMICL1CACHE, "0");
    }
    FEX_CONFIG_OPT(NfswDynamic, DYNAMICL1CACHE);
    Nfsw7::FixedL1 = Nfsw7::Enabled && !NfswDynamic();
    if (Nfsw7::Target(Name)) {
      LogMan::Msg::EFmt("[nfsw-fex7] app=nfsw.exe enabled={} fixed_l1={} dynamic_l1={}",
                        static_cast<unsigned>(Nfsw7::Enabled), static_cast<unsigned>(Nfsw7::FixedL1),
                        static_cast<unsigned>(NfswDynamic()));
    }
  }
#endif''')
point = '  constexpr static size_t L1_SET_BYTES = L1_WAYS * sizeof(LookupCacheEntry);'
lookup = sub(h.read_text(), point,point+'\n'+guard+'''
  static constexpr size_t FixedL1SetBits() {
    static_assert(L1_WAYS == 2 && MAX_L1_ENTRIES == 131072 && L1_SET_BYTES == 32);
    return FEXCore::ilog2(MAX_L1_ENTRIES / L1_WAYS);
  }
#endif''')
def probe(s, ptr, indent, first, last):
    inc = '#include "Interface/Core/LookupCache.h"'
    s = sub(s, inc, inc+'\n'+guard+'\n#include "Interface/Core/nf7_l1.h"\n#endif')
    start = s.index(first)
    end = s.index(last,start)
    code = s[start:end]
    assert code.count('ldp<')==1 and code.count('and_(')==1
    out = guard+'\n'+indent+'''if (Nfsw7::FixedL1) {
'''+indent+'''  // Same set as the pre-scaled mask. Extract RIP bits independently of the pointer load.
'''+indent+f'''  ldr({ptr}, STATE, offsetof(FEXCore::Core::CpuStateFrame, State.L1Pointer));
'''+indent+'''  ubfiz(ARMEmitter::Size::i64Bit, TMP2, RipReg, FEXCore::ilog2(LookupCache::L1_SET_BYTES), LookupCache::FixedL1SetBits());
'''+indent+'''} else
#endif
'''+indent+'{\n'+''.join('  '+x for x in code.splitlines(True))+indent+'}\n'
    return sub(s,code,out)
branch = probe(b.read_text(),'TMP3','      ','      ldp<ARMEmitter::IndexType::OFFSET>(TMP3, TMP2, STATE, offsetof(FEXCore::Core::CpuStateFrame, State.L1Pointer));','      add(TMP3, TMP3, TMP2);')
dispatch = probe(d.read_text(),'TMP1','    ','    ldp<ARMEmitter::IndexType::OFFSET>(TMP1, TMP2, STATE, offsetof(FEXCore::Core::CpuStateFrame, State.L1Pointer));\n    // Set address =','    add(TMP1, TMP1, TMP2);')
header.write_text('''// SPDX-License-Identifier: MIT
#pragma once
#include "nf7_initial.h"
namespace Nfsw7 {
// Set once during BTCpuProcessInit, before creation of the dispatcher or any JIT.
inline bool Enabled = false;
inline bool FixedL1 = false;
} // namespace Nfsw7
''')
for path,text in [(h,lookup),(m,module),(b,branch),(d,dispatch)]:
    path.write_text(text)
print('WoW64 NFSW fixed L1, preserving dynamic and other application paths')

