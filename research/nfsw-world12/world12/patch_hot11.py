#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Private per-process configuration, after patch_emit.py and before context creation."""
import sys
from pathlib import Path
src=Path(sys.argv[1]) if len(sys.argv)>1 else Path('src/FEX')
core=src/'FEXCore/Source/Interface/Core'
m=src/'Source/Windows/WOW64/Module.cpp'
h=core/'nf7_l1.h'
p=core/'Core.cpp'
def sub(file,a,b):
    s=file.read_text()
    if s.count(a)!=1 or b in s:raise RuntimeError('Unexpected input '+str(file))
    file.write_text(s.replace(a,b))
guard='#if defined(FEX_IOS_HOST) && defined(_WIN32) && defined(FEX_GUEST_WINDOW) && !defined(ARCHITECTURE_arm64ec)'
a='inline bool FixedL1 = false;'
sub(h,a,a+"""
inline bool Hot11 = false;
constexpr bool Select11(bool enabled, bool disk, const char* setting) {
  return enabled && !disk && (!setting || !*setting || std::string_view{setting}=="1");
}""")
a='  /* MADEIRA ml950: 64-bit x87 is the DEFAULT for 32-bit guests on this host.'
sub(m,a,guard+"""
  {
    FEX_CONFIG_OPT(NfswDisk, DISKCACHE);
    Nfsw7::Hot11 = Nfsw7::Select11(Nfsw7::Enabled, NfswDisk(), getenv("MADEIRA_NFSW_FEX11"));
    if (Nfsw7::Hot11 && !FEXCore::Config::Exists(FEXCore::Config::CONFIG_DISABLETELEMETRY)) {
      FEXCore::Config::Set(FEXCore::Config::CONFIG_DISABLETELEMETRY, "1");
    }
    FEX_CONFIG_OPT(NfswMetricsOff, DISABLETELEMETRY);
    if (Nfsw7::Enabled) {
      LogMan::Msg::EFmt("[nfsw-fex11] app=nfsw.exe hot={} telemetry_off={} disk={}",
                         static_cast<unsigned>(Nfsw7::Hot11), static_cast<unsigned>(NfswMetricsOff()),
                         static_cast<unsigned>(NfswDisk()));
    }
  }
#endif

"""+a)
a='#include "Interface/Core/ArchHelpers/Arm64Emitter.h"'
sub(p,a,a+'\n'+guard+'\n#include "Interface/Core/nf7_l1.h"\n#endif')
a='    FEXCORE_PROFILE_SCOPED("InvalidateCallRet");'
sub(p,a,a+'\n'+guard+"""
    // The executable map and code caches have already been invalidated.
    // In this module no call or callback writes the return predictor. Skip
    // redundant decommit on range invalidation only, keep full resets at
    // thread creation, code buffer changes, explicit clears and teardown.
    static_assert(!FEXCore::CPU::CallRetStackUsed());
    if (Nfsw7::Hot11) {
      return;
    }
#endif""")
print('World11: private i386 hot paths, respect telemetry overrides, skip unused predictor reset only on range invalidation')
