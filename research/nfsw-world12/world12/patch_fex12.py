#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""World 12. Cache the per-thread fixed L1 base in the unused WoW64 x25."""
import sys
from pathlib import Path
src=Path(sys.argv[1]) if len(sys.argv)>1 else Path('src/FEX')
core=src/'FEXCore/Source/Interface/Core'
m=src/'Source/Windows/WOW64/Module.cpp'
h=core/'nf7_l1.h'
e=core/'ArchHelpers/Arm64Emitter.cpp'
b=core/'JIT/BranchOps.cpp'
d=core/'Dispatcher/Dispatcher.cpp'
def sub(file,a,r):
    s=file.read_text()
    if s.count(a)!=1 or r in s:raise RuntimeError('Unexpected input '+str(file))
    file.write_text(s.replace(a,r))
guard='#if defined(FEX_IOS_HOST) && defined(_WIN32) && defined(FEX_GUEST_WINDOW) && !defined(ARCHITECTURE_arm64ec)'
a='inline bool Hot11 = false;'
sub(h,a,a+"""
inline bool Hot12 = false;""")
a='    Nfsw7::Hot11 = Nfsw7::Select11(Nfsw7::Enabled, NfswDisk(), getenv("MADEIRA_NFSW_FEX11"));'
sub(m,a,a+"""
    Nfsw7::Hot12 = Nfsw7::Select11(Nfsw7::Hot11 && Nfsw7::FixedL1, NfswDisk(), getenv("MADEIRA_NFSW_FEX12"));
    if (Nfsw7::Enabled) {
      LogMan::Msg::EFmt("[nfsw-fex12] app=nfsw.exe cached_l1={}", static_cast<unsigned>(Nfsw7::Hot12));
    }""")
a='    if (FEX::Windows::CallRetStack::HandleAccessViolation(Thread, FaultAddress, Context->X25)) {'
sub(m,a,guard+"""
    // The disabled predictor never reads X25. Keep guard accounting live
    // but do not replace the per-thread table address in a resume context.
    uint64_t UnusedCallRetSP {};
    auto& PredictorSP = Nfsw7::Hot12 ? UnusedCallRetSP : Context->X25;
#else
    auto& PredictorSP = Context->X25;
#endif
    if (FEX::Windows::CallRetStack::HandleAccessViolation(Thread, FaultAddress, PredictorSP)) {""")
a='#include "Interface/Core/ArchHelpers/Arm64Emitter.h"'
sub(e,a,a+'\n'+guard+'\n#include "Interface/Core/nf7_l1.h"\n#endif')
a='  LoadGuestBaseReg();\n#endif'
sub(e,a,a+'\n'+guard+"""
  // WoW64 has no return predictor. X25 is saved/restored by the dispatcher
  // and absent from both guest register lists. State.L1Pointer is assigned
  // exactly once at thread creation. Every entry, callback and re-entry
  // that fills X19 also restores this pointer before entering guest code.
  static_assert(!CallRetStackUsed() && REG_CALLRET_SP == ARMEmitter::XReg::x25);
  static_assert([]{
    for (auto r : x32::RA) if (r == REG_CALLRET_SP.R()) return false;
    for (auto r : x32::SRA) if (r == REG_CALLRET_SP.R()) return false;
    return true;
  }());
  if (Nfsw7::Hot12) {
    ldr(REG_CALLRET_SP, STATE.R(), offsetof(FEXCore::Core::CpuStateFrame, State.L1Pointer));
  }
#endif""")
for p,reg,spaces in [(b,'TMP3',6),(d,'TMP1',4)]:
    indent=' '*spaces
    a=indent+'  ldr('+reg+', STATE, offsetof(FEXCore::Core::CpuStateFrame, State.L1Pointer));'
    sub(p,a,guard+'\n'+indent+'  if (!Nfsw7::Hot12)\n#endif\n'+indent+'  {\n  '+a+'\n'+indent+'  }')
    a=indent+'add('+reg+', '+reg+', TMP2);'
    s=p.read_text()
    start=s.index('if (Nfsw7::FixedL1)')
    i=s.index(a,start)
    r=guard+'\n'+indent+'if (Nfsw7::Hot12 && Nfsw7::FixedL1) {\n'+indent+'  add('+reg+', ARMEmitter::XReg::x25, TMP2);\n'+indent+'} else\n#endif\n'+indent+'{\n  '+a+'\n'+indent+'}'
    p.write_text(s[:i]+r+s[i+len(a):])
print('World 12 WoW64 cached L1 probes, no guest memory changes')
