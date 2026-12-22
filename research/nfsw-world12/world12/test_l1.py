#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compile the two actual fixed/dynamic probe bodies with FEX's AArch64 emitter.
Run the emitted code in Unicorn, independently checking targets and preserved state.
Usage: python3 test_l1.py patched-FEX [FEX-with-emitter-headers]
Requires g++ with C++20 and unicorn==2.1.4. No iOS device or timing measurements.
"""
from pathlib import Path
import re, struct, random, sys, subprocess, tempfile
import unicorn as u
from unicorn import arm64_const as arm

CORE = Path("FEXCore/Source/Interface/Core")
GUARD = "#if defined(FEX_IOS_HOST) && defined(_WIN32) && !defined(ARCHITECTURE_arm64ec)"
def between(s, start, end):
    a = s.index(start)
    return s[a:s.index(end,a)]

def assemble(src, hdr, matrix=False, cached=False):
    core = src / CORE
    lookup = (core / "LookupCache.h").read_text()
    branch = (core / "JIT/BranchOps.cpp").read_text()
    dispatcher = (core / "Dispatcher/Dispatcher.cpp").read_text()
    module = (src / "Source/Windows/WOW64/Module.cpp").read_text()
    if not (module.index("CONFIG_APP_CONFIG_NAME, ExecutableName") < module.index("Nfsw7::FixedL1 =")
            < module.index("CTX = FEXCore::Context::Context::CreateNewContext(HostFeatures)")):
        raise ValueError("Unexpected configuration order")
    selection = between(module[module.index("CONFIG_IS64BIT_MODE,"):], GUARD, "#endif")
    # Keep production statements and labels. Test the normal null-host guard and
    # a returning branch. The dispatcher miss continuation is a test sentinel.
    branch = between(branch[branch.index("set-associative probe (LookupCache::L1_WAYS)"):],
                     GUARD, "    if (Op->Hint == IR::BranchHint::Call)")
    branch = branch.replace("\n    }\n    ldr(TMP2, STATE,", "\n    ldr(TMP2, STATE,")
    dispatcher = between(dispatcher, "ARMEmitter::ForwardLabel L1Miss;", "\n  }\n\n  if (DisableL2Cache())")
    assert GUARD in branch and GUARD in dispatcher and GUARD in selection
    # Frame offsets and register selection from Native6's logged RET probe.
    def offsets(s):
        for field,off in [("State.L1Pointer",160),("Pointers.DispatcherLoopTop",0xab8),("State.rip",24)]:
            s = s.replace(f"offsetof(FEXCore::Core::CpuStateFrame, {field})",str(off))
        return s
    def constant(name):
        return re.search(r"constexpr static size_t "+name+r" = [^;]+;",lookup)[0]
    layout = (between(lookup, "struct LookupCacheEntry {", "};") + "};\n" +
              "\n".join(map(constant, ["L1_WAYS", "L1_SET_BYTES", "MIN_L1_ENTRIES", "MAX_L1_ENTRIES"])) +
              "\n" + between(lookup, "static constexpr size_t FixedL1SetBits()", "#endif"))
    fill = ""
    if cached:
        emitter = (core / "ArchHelpers/Arm64Emitter.cpp").read_text()
        fill = offsets(between(emitter, "  if (Nfsw7::Hot12) {", "\n#endif"))
    source = r"""
#include <CodeEmitter/Emitter.h>
#include <cstdio>
#include <cstdlib>
#include <cassert>
#include "nf7_l1.h"
#define FEX_IOS_HOST
#define _WIN32
namespace FEXCore::Allocator {
  void* aligned_alloc(size_t a, size_t n) { assert(a <= alignof(std::max_align_t)); return std::malloc(n); }
  void aligned_free(void* p) { std::free(p); }
}
namespace fextl { [[noreturn]] void ReportAllocationFailure(size_t,size_t) { std::abort(); } }
namespace FEXCore::Config {
  constexpr int CONFIG_DYNAMICL1CACHE = 1;
  int dynamic = -1;
  bool Exists(int) { return dynamic >= 0; }
  void Set(int,const char* s) { dynamic = std::atoi(s); }
}
#define EFmt(...) FexTestLogger()
namespace LogMan::Msg { void FexTestLogger() {} }
#define FEX_CONFIG_OPT(name,key) auto name = [&](){ return key; }
#define APP_CONFIG_NAME app
#define DYNAMICL1CACHE (FEXCore::Config::dynamic != 0)
void select_test() {
  for (std::string_view app: {"nfsw.exe","NfSw.ExE","xNFSW.exe","nfsw.exe.old","SBRW.Launcher.exe",""})
    for (auto val: {"unset","","1","0","2","01","invalid"})
      for (int dyn: {-1,0,1}) {
        if (std::string_view{val}=="unset") unsetenv("MADEIRA_NFSW_FEX");
        else setenv("MADEIRA_NFSW_FEX", val, 1);
        FEXCore::Config::dynamic = dyn;
""" + selection + r"""
#endif
        bool enabled = (app=="nfsw.exe" || app=="NfSw.ExE") &&
          (std::string_view{val}=="unset" || !*val || std::string_view{val}=="1");
        assert(Nfsw7::Enabled==enabled);
        assert(Nfsw7::FixedL1==(enabled && dyn!=1));
        assert(FEXCore::Config::dynamic==((enabled && dyn==-1) ? 0 : dyn));
      }
}
struct LookupCache {
""" + layout + r"""
};
static_assert(LookupCache::FixedL1SetBits()==16 && LookupCache::MIN_L1_ENTRIES==8192);
static_assert(LookupCache::L1_WAYS==2 && LookupCache::MAX_L1_ENTRIES==131072);
namespace IR { enum class BranchHint { None, Call, Return, CheckTF }; }
struct TestOp { IR::BranchHint Hint; };
struct Probe : ARMEmitter::Emitter {
  using Emitter::Emitter;
  bool guard=true, fill_only=false;
  bool IosL1NullGuardEnabled() const { return guard; }
  void emit(bool dispatch, IR::BranchHint hint) {
    TestOp op{hint};
    auto* Op=&op;
    using namespace ARMEmitter;
    const auto STATE=XReg::x28, TMP1=XReg::x0, TMP2=XReg::x1, TMP3=XReg::x2, TMP4=XReg::x3;
#ifdef TEST_PIN
    constexpr auto REG_CALLRET_SP=XReg::x25;
    if (fill_only) {
""" + fill + r"""
      return;
    }
#endif
    if (dispatch) {
      auto RipReg=TMP3;
""" + offsets(dispatcher) + r"""
      ldr(TMP4, STATE, 0xab8);
      br(TMP4);
    } else {
      auto RipReg=XReg::x20.R();
      ForwardLabel SkipFullLookup;
""" + offsets(branch) + r"""
      if (hint==IR::BranchHint::Return) ret(TMP2);
      else if (hint==IR::BranchHint::Call) blr(TMP2);
      else br(TMP2);
    }
  }
};
int main(){
  select_test();
#ifdef TEST_PIN
  {
    uint8_t bytes[128]{};
    Probe p(bytes, sizeof(bytes));
    p.fill_only=true;
    Nfsw7::Hot12=true;
    p.emit(false, IR::BranchHint::Return);
    for (size_t i=0; i<p.GetCursorOffset(); ++i) printf("%02x", bytes[i]);
    puts("");
  }
#endif
#ifdef TEST_PIN
  constexpr bool hot=true, guard=true;
  for (auto hint: {IR::BranchHint::None, IR::BranchHint::Call, IR::BranchHint::Return, IR::BranchHint::CheckTF})
    for (bool dispatch: {false,true}) for (bool fixed: {false,true}) for (bool pin: {false,true}) {
      bool fill_only=false;
      Nfsw7::Hot12=fixed && pin;
#elif defined(TEST_BRANCH_MATRIX)
  constexpr bool dispatch=false;
  for (auto hint: {IR::BranchHint::None, IR::BranchHint::Call, IR::BranchHint::Return, IR::BranchHint::CheckTF})
    for (bool guard: {false,true}) for (bool fixed: {false,true}) for (bool hot: {false,true}) {
#else
  constexpr bool hot=false, guard=true;
  constexpr auto hint=IR::BranchHint::Return;
  for (bool dispatch: {false,true}) for (bool fixed: {false,true}) {
#endif
    Nfsw7::Hot11=hot;
    Nfsw7::FixedL1 = fixed;
    uint8_t bytes[256]{};
    Probe p(bytes, sizeof(bytes));
    p.guard=guard;
    p.emit(dispatch, hint);
    assert(p.GetCursorOffset()<=sizeof(bytes));
    for (size_t i=0; i<p.GetCursorOffset(); ++i) printf("%02x", bytes[i]);
    puts("");
  }
}
"""
    if cached:
        source=source.replace("#define FEX_IOS_HOST", "#define FEX_IOS_HOST\n#define FEX_GUEST_WINDOW\n#define TEST_PIN")
    with tempfile.TemporaryDirectory() as td:
        binary = Path(td)/"test"
        inc = [core, *(hdr / p for p in ["CodeEmitter","FEXCore/include","FEXHeaderUtils","External/fmt/include",
                                            "build-wow64/include","External/unordered_dense/include"])]
        subprocess.run(["g++","-std=c++20","-O1", *(["-DTEST_BRANCH_MATRIX"] if matrix else []), *["-I"+str(p) for p in inc],
                        "-x","c++","-","-o",str(binary)], input=source, text=True, check=True)
        words = [bytes.fromhex(l) for l in subprocess.check_output([binary],text=True).splitlines()]
    if cached:
        assert len(words)==33
        return words
    if matrix:
        assert len(words)==32
        return words
    assert len(words)==4
    # Cross-check the complete baseline RET probe against a captured Native6 block.
    expected = """a94a0782 8a141421 8b010042 a9400041 cb140000 b5000040 b50000e1
                  a9410041 cb140000 b5000040 b5000061 f9455f81 f9000f94 d65f0020"""
    assert words[0] == b"".join(struct.pack("<I",int(v,16)) for v in expected.split())
    for i in [0,2]:
        assert words[i][8:]==words[i+1][8:] and words[i][:8]!=words[i+1][:8]
        print(("Dispatcher" if i else "RET"),"stock and fixed first three words:",
              *[" ".join(f"{w:08x}" for w in struct.unpack("<III",v[:12])) for v in words[i:i+2]])
    print("126 selector cases passed with simulated configuration storage")
    return words

def execute(probes):
    if not __debug__ or u.__version__ != "2.1.4":
        raise RuntimeError("Run with assertions enabled and unicorn==2.1.4")
    code, state, l1 = 0x100000, 0x7c00001000, 0x7c12345000
    host0, host1, miss = 0x15d014180, 0x15d014200, 0x15d014300
    vm = u.Uc(u.UC_ARCH_ARM64, u.UC_MODE_ARM)
    for start, length in ((code,4096),(state,4096),(l1,2*1024*1024),(host0&~4095,4096)):
        vm.mem_map(start,length)
    for n,probe in enumerate(probes):
        vm.mem_write(code + 256*n, probe)
    vm.mem_write(state+0xab8, struct.pack("<Q", miss))
    vm.reg_write(arm.UC_ARM64_REG_X28, state)
    vm.reg_write(arm.UC_ARM64_REG_LR, 0xfeedc0de)
    vm.reg_write(arm.UC_ARM64_REG_SP, 0x7cfffffff0)
    # Check every lookup's first address and confirm that the optimized code
    # never loads L1Mask. Extra mask contents cannot change the fixed case.
    loads = []
    def record(_vm, access, addr, size, value, _user):
        loads.append((addr,size))
    vm.hook_add(u.UC_HOOK_MEM_READ, record)
    rng = random.Random(225)
    ips = [0,1,0xfff,0x1000,0x7fff,0x8000,0xfffe,0xffff,0x10000,0x10001,0x1ffff,
           0x7fffffff,0x80000000,0xfffffffe,0xffffffff,0x100000000,0x1234abcdeeee,
           0xffffffffffffffff] + [rng.getrandbits(32) for _ in range(46)]
    count, pairs = 0, 0
    for dispatch in (False,True):
        reg = arm.UC_ARM64_REG_X2 if dispatch else arm.UC_ARM64_REG_X20
        setreg = arm.UC_ARM64_REG_X0 if dispatch else arm.UC_ARM64_REG_X2
        for entries in (8192,16384,32768,65536,131072):
            set_mask = entries//2 - 1
            for i,ip in enumerate(ips):
                slot = l1 + (ip & set_mask)*32
                alias = ip ^ 0x10000
                # Both ways, alias misses, null host, alias with identical low
                # 32 bits, duplicate matching entries, and all-zero cache line.
                cases = [(host0,ip,host1,alias,host0),
                         (host0,alias,host1,ip,host1),
                         (host0,alias,host1,ip ^ (1<<32),miss),
                         (0,ip,host1,ip,host1),
                         (host0,alias,0,ip,miss),
                         (host0,ip,host1,ip,host0),
                         (0,0,0,0,miss)]
                for k,(*ways,expected) in enumerate(cases):
                    flags = ((i+3*k)&15)<<28
                    vm.mem_write(slot, struct.pack("<QQQQ", *ways))
                    results = []
                    for fixed in ([False,True] if entries==131072 else [False]):
                        mask = (0 if i%2 else 0xffffffffffffffff) if fixed else set_mask * 32
                        vm.mem_write(state+160,struct.pack("<QQ", l1, mask))
                        vm.mem_write(state+24,struct.pack("<Q",0xdeadbeef))
                        vm.reg_write(reg,ip)
                        vm.reg_write(arm.UC_ARM64_REG_NZCV,flags)
                        loads.clear()
                        vm.emu_start(code + 256*(2*dispatch+fixed), expected, count=24)
                        actual = (vm.reg_read(arm.UC_ARM64_REG_PC),vm.reg_read(setreg),
                                  vm.reg_read(reg),vm.reg_read(arm.UC_ARM64_REG_NZCV),
                                  struct.unpack("<Q",vm.mem_read(state+24,8))[0],
                                  vm.reg_read(arm.UC_ARM64_REG_X28),vm.reg_read(arm.UC_ARM64_REG_SP),
                                  vm.reg_read(arm.UC_ARM64_REG_LR))
                        assert actual == (expected,slot,ip,flags,ip if expected==miss and not dispatch else 0xdeadbeef,
                                          state,0x7cfffffff0,0xfeedc0de), (dispatch,fixed,entries,i,k,actual)
                        assert any(a==slot for a,n in loads)
                        assert all(slot<=a<slot+32 for a,n in loads if l1<=a<l1+2*1024*1024)
                        assert any(a<=state+168<a+n for a,n in loads)==(not fixed)
                        results.append(actual)
                        count+=1
                    if len(results)==2:
                        assert results[0]==results[1]
                        pairs+=1
    print(f"Unicorn {u.__version__}: {count} AArch64 probes passed, {pairs} stock/fixed pairs."
          " Both ways, collisions, null targets, misses, all NZCV patterns, 5 dynamic sizes.")

if __name__=="__main__":
    src=Path(sys.argv[1]) if len(sys.argv)>1 else Path("src/FEX")
    hdr=Path(sys.argv[2]) if len(sys.argv)>2 else src
    execute(assemble(src,hdr))
