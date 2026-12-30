#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Make a way-zero hit fall through to a checked return or jump in NFSW."""
from pathlib import Path
import sys
src = Path(sys.argv[1]) if len(sys.argv)>1 else Path('src/FEX')
core = src / 'FEXCore/Source/Interface/Core'
if 'Hot11' not in (core/'nf7_l1.h').read_text():
    raise RuntimeError('Apply the NFSW Hot11 selector first')
p = core/'JIT/BranchOps.cpp'
s = p.read_text()
a = '''          ARMEmitter::ForwardLabel L1NullMiss;
          (void)cbnz(ARMEmitter::Size::i64Bit, TMP1, &L1NullMiss);
          (void)cbnz(ARMEmitter::Size::i64Bit, TMP2, &SkipFullLookup);
          (void)Bind(&L1NullMiss);'''
b = '''          ARMEmitter::ForwardLabel L1NullMiss;
          (void)cbnz(ARMEmitter::Size::i64Bit, TMP1, &L1NullMiss);
#if defined(FEX_IOS_HOST) && defined(_WIN32) && !defined(ARCHITECTURE_arm64ec)
          // The first hit now falls through after two non-taken checks. Never
          // change a call's LR, the null-host check, or the second-way path.
          if (Nfsw7::Hot11 && Nfsw7::FixedL1 && Way == 0 &&
              (Op->Hint == IR::BranchHint::Return || Op->Hint == IR::BranchHint::None)) {
            (void)cbz(ARMEmitter::Size::i64Bit, TMP2, &L1NullMiss);
            if (Op->Hint == IR::BranchHint::Return) {
              ret(TMP2);
            } else {
              br(TMP2);
            }
          } else
#endif
          {
            (void)cbnz(ARMEmitter::Size::i64Bit, TMP2, &SkipFullLookup);
          }
          (void)Bind(&L1NullMiss);'''
if s.count(a) != 1 or not s.index('if (Nfsw7::FixedL1)') < s.index(a) < s.index('    (void)Bind(&SkipFullLookup);'):
    raise RuntimeError('Unexpected WoW64 L1 branch probe')
p.write_text(s.replace(a,b))
print('NFSW Hot11: checked first-way hit falls through to RET or BR, call LR unchanged')
