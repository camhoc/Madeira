#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Apply to the already patched 0.2.225 FEX source, after a stock control build."""
from pathlib import Path
import sys
src = Path(sys.argv[1]) if len(sys.argv)>1 else Path('src/FEX')
core = src / 'FEXCore/Source/Interface/Core'
p = core / 'SharedCodeBufferManager.cpp'
header = core / 'nf7_initial.h'
if header.exists(): raise SystemExit('Native7 FEX change already present')
def sub(s, before, after):
    if s.count(before) != 1: raise RuntimeError(f'unexpected source: {before}')
    return s.replace(before,after)
s = p.read_text()
a = '#include "Interface/Core/SharedCodeBufferManager.h"'
s = sub(s, a, a + '''
#if defined(FEX_IOS_HOST) && defined(_WIN32) && !defined(ARCHITECTURE_arm64ec)
#include "nf7_initial.h"
#endif''')
s = sub(s, '  AllocateNew(INITIAL_CODE_SIZE);\n  std::scoped_lock lk {LatestMutex};', '''  size_t First = INITIAL_CODE_SIZE;
#if defined(FEX_IOS_HOST) && defined(_WIN32) && !defined(ARCHITECTURE_arm64ec)
  // BTCpuProcessInit sets the executable basename before constructing the
  // context. Only the first ever allocation reaches this point.
  FEX_CONFIG_OPT(WorldExecutable, APP_CONFIG_NAME);
  const auto& Exe = WorldExecutable();
  const std::string_view Name{Exe.data(), Exe.size()};
  if (Nfsw7::Target(Name)) {
    static_assert(INITIAL_CODE_SIZE == (16U << 20) && MAX_CODE_SIZE == (128U << 20));
    First = Nfsw7::FirstBytes(Name, getenv("MADEIRA_NFSW_FEX"), INITIAL_CODE_SIZE);
    LogMan::Msg::EFmt("[nfsw-fex7] app=nfsw.exe first_mib={} next_mib={} enabled={}",
                       First >> 20, MAX_CODE_SIZE >> 20, static_cast<unsigned>(First != INITIAL_CODE_SIZE));
  }
#endif
  AllocateNew(First);
  std::scoped_lock lk {LatestMutex};''')
s = sub(s,'    size_t PrevSize = 0;', '    size_t PrevSize = 0, PrevUsed = 0;')
s = sub(s,'        PrevSize = Latest->TotalAllocationSize();',
         '        PrevSize = Latest->TotalAllocationSize();\n        PrevUsed = Latest->AllocatedSpaceUsed();')
s = sub(s,'prev_use_count={} rev=ml460", Gen, Size, PrevSize, PrevUseCount);',
         '''prev_use_count={} rev=ml460 granted_bytes={} prev_used_bytes={}",
                        Gen, Size, PrevSize, PrevUseCount, Buffer->TotalAllocationSize(), PrevUsed);''')
q = core / 'Core.cpp'
c = sub(q.read_text(), '                            "ua_emu={} ua_patch={}",',
        '                            "ua_emu={} ua_patch={} host_bytes_total={}",')
c = sub(c,'                            MadeiraStats::UnalignedAtomicPatched.load(std::memory_order_relaxed));',
        '                            MadeiraStats::UnalignedAtomicPatched.load(std::memory_order_relaxed), HostBytes);')
header.write_bytes(Path(__file__).with_name('nf7_initial.h').read_bytes())
p.write_text(s)
q.write_text(c)
print("FEX WoW64: 64 MiB startup only for nfsw.exe, normal replacement sizes and pressure fallback")
