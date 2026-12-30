#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compile the live configuration and invalidation logic with mocked host services."""
from pathlib import Path
import subprocess
import sys
import tempfile

src = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('src/FEX')
core = src / 'FEXCore/Source/Interface/Core'
module = (src / 'Source/Windows/WOW64/Module.cpp').read_text()
ctx = (core / 'Core.cpp').read_text()
a = module.index('    FEX_CONFIG_OPT(NfswDisk, DISKCACHE);')
assert module.index('Nfsw7::Enabled =') < a < module.index('CTX = FEXCore::Context::Context::CreateNewContext')
settings = module[module.rindex('#if ', 0, a):module.index('#endif', a)+6]
a = ctx.index('void ContextImpl::InvalidateThreadCachedCodeRange(')
invalidate = ctx[a:ctx.index('\n}', a)+2]

harness = r"""
#include "nf7_l1.h"
#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <cstdio>
#include <initializer_list>
#include <string>
@definitions@
namespace cfg {
bool DISKCACHE, DISABLETELEMETRY, configured;
int writes;
}
namespace FEXCore::Config {
constexpr int CONFIG_DISABLETELEMETRY = 1;
bool Exists(int) { return cfg::configured; }
void Set(int key, const char* value) {
  assert(key == CONFIG_DISABLETELEMETRY && std::string_view{value} == "1");
  cfg::writes++;
  cfg::DISABLETELEMETRY = true;
}
}
namespace LogMan::Msg { template<class... T> void EFmt(const char*, T...) {} }
#define FEX_CONFIG_OPT(name, option) auto name = []{return cfg::option;}
#define FEXCORE_PROFILE_SCOPED(...)
#define LOGMAN_THROW_A_FMT(...)
std::string events;
bool hit, throttled;
namespace FEXCore::CPU { constexpr bool CallRetStackUsed() {return !@selected@;} }
namespace FEXCore::Core {
struct InternalThreadState {
  InternalThreadState *FrontendDecoder = this, *LookupCache = this;
  void ResetExecutableRangeCache() {events += "M";}
  bool InvalidateCacheRange(uint64_t start, uint64_t length) {
    assert(start == 0x1234 && length == 256);
    events += "C";
    return hit;
  }
};
void ResetCallRetStack(InternalThreadState*, const char*) {events += "R";}
}
bool IosSkipInvalidationCallRetReset(FEXCore::Core::InternalThreadState*) {
  events += "T";
  return throttled;
}
struct ContextImpl {
  void InvalidateThreadCachedCodeRange(FEXCore::Core::InternalThreadState*, uint64_t, uint64_t);
};
@invalidate@
int main() {
  int count = 0;
  FEXCore::Core::InternalThreadState thread;
  for (bool enabled : {false,true}) for (bool disk : {false,true})
  for (auto v : {"unset","","1","0","01","true","2"})
  for (int overrideValue : {-1,0,1}) {
    const std::string_view setting{v};
    if (setting=="unset") unsetenv("MADEIRA_NFSW_FEX11");
    else setenv("MADEIRA_NFSW_FEX11", v, 1);
    cfg::DISKCACHE = disk;
    cfg::configured = overrideValue != -1;
    cfg::DISABLETELEMETRY = overrideValue == 1;
    cfg::writes = 0;
    Nfsw7::Enabled = enabled;
    Nfsw7::Hot11 = false;
@settings@
    const bool hot = @selected@ && enabled && !disk && (setting=="unset" || setting.empty() || setting=="1");
    assert(Nfsw7::Hot11 == hot);
    assert(cfg::writes == (hot && !cfg::configured));
    assert(cfg::DISABLETELEMETRY == (cfg::configured ? overrideValue == 1 : hot));
    for (bool h : {false,true}) for (bool t : {false,true}) {
      hit = h;
      throttled = t;
      events.clear();
      ContextImpl{}.InvalidateThreadCachedCodeRange(&thread, 0x1234, 256);
      std::string expected = "MC";
      if (hit && !hot) {
        if (@ioswin@) expected += "T";
        if (!@ioswin@ || !throttled) expected += "R";
      }
      assert(events == expected);
      ++count;
    }
  }
  std::printf("%d\n", count);
}
"""
target = ['FEX_IOS_HOST', '_WIN32', 'FEX_GUEST_WINDOW']
variants = [target, target + ['ARCHITECTURE_arm64ec'], target[:2], target[1:], target[:1]]
with tempfile.TemporaryDirectory() as td:
    exe = Path(td)/'test'
    total = 0
    for defs in variants:
        cpp = harness.replace('@settings@', settings).replace('@invalidate@', invalidate)
        cpp = cpp.replace('@definitions@', '\n'.join('#define '+name for name in defs))
        cpp = cpp.replace('@selected@', str(defs == target).lower())
        cpp = cpp.replace('@ioswin@', str(set(target[:2]).issubset(defs)).lower())
        subprocess.run(['c++', '-std=c++20', '-Wall', '-Wextra', '-Werror', '-O1',
                        '-I'+str(core), '-x', 'c++', '-', '-o', str(exe)], input=cpp, text=True, check=True)
        total += int(subprocess.check_output([exe], text=True))
    print(f'PASS Hot11: {total} mocked configuration and invalidation cases across {len(variants)} targets, cache order, telemetry overrides and reset calls')
