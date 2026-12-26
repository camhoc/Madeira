#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Specialize the i386 stdcall return sequence in this private Madeira build."""
from pathlib import Path
import sys
src = Path(sys.argv[1]) if len(sys.argv)>1 else Path('src/FEX')
core = src / 'FEXCore/Source/Interface/Core'
f = core / 'OpcodeDispatcher.cpp'
s = f.read_text()
a = '#include "Interface/Core/OpcodeDispatcher.h"'
b = '''void OpDispatchBuilder::RETOp(OpcodeArgs) {
  const auto GPRSize = GetGPROpSize();
'''
guard = '#if defined(FEX_IOS_HOST) && defined(_WIN32) && defined(FEX_GUEST_WINDOW) && !defined(ARCHITECTURE_arm64ec)'
if (s.count(a)!=1 or s.count(b)!=1 or 'NFSW11 stdcall' in s or 'Hot11' not in (core/'nf7_l1.h').read_text()):
    raise SystemExit('Expected Hot11 setup and the original Madeira RETOp')
if '#include "Interface/Core/nf7_l1.h"' not in s:
    s = s.replace(a, a+'\n'+guard+'\n#include "Interface/Core/nf7_l1.h"\n#endif')
s = s.replace(b, b+'\n'+guard+'''
  // NFSW11 stdcall: Pop in a guest window is a plain load through the original
  // 32-bit ESP followed by an increment. Keep that load first (including on a
  // fault) and fold the argument bytes into the increment. C3 stays available
  // for PopTwo. Never specialize a relocatable or patchable operand.
  if (Nfsw7::Hot11 && GPRSize == OpSize::i32Bit && CTX->GetGuestBase() && Op->OP == 0xC2 &&
      Op->Src[0].IsLiteral() && Op->Src[0].Data.Literal.Size == 2 && Op->Src[0].Literal() <= 4091) {
    const Ref OldSP = LoadGPRRegister(X86State::REG_RSP);
    const Ref RetPC = _LoadMemGPR(GPRSize, OldSP, OpSize::i8Bit);
    StoreGPRRegister(X86State::REG_RSP, Add(GPRSize, OldSP, 4ULL + Op->Src[0].Literal()));
    ExitFunction(RetPC, BranchHint::Return);
    BlockSetRIP = true;
    return;
  }
#endif
''')
f.write_text(s)
print('World 11: fuse the i386 RET imm16 stack increment for small fixed pop sizes only')
