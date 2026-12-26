#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compile the actual emitter function with recording emitter operations on Linux."""
from pathlib import Path
import tempfile, subprocess, sys
src = Path(sys.argv[1]) if len(sys.argv)>1 else Path('src/FEX')
code = (src/'FEXCore/Source/Interface/Core/JIT/JIT.cpp').read_text()
i = code.index('void Arm64JITCore::EmitSuspendInterruptCheck()')
j = code.index('\n}',i)+2
harness = '''
#include <cstddef>
#include <string>
#include <cassert>
#include <cstdint>
namespace FEXCore::Core { struct InternalThreadState { int BaseFrameState; char pad[OFFSET]; int InterruptFaultPage; }; }
namespace Nfsw7 { bool Enabled; }
namespace ARMEmitter {
  namespace XReg { constexpr int zr=0; }
  namespace QReg { constexpr int q0=1; }
  enum class Size {i32Bit};
  struct ForwardLabel {};
}
#define STATE_PTR(a,b) 77
struct Arm64JITCore {
  struct Context {struct {bool NeedsPendingInterruptFaultCheck;} Config;} Instance, *CTX = &Instance;
  int STATE = 1;
  struct Reg {int W() {return 2;}} TMP2;
  std::string ops;
  void str(int reg,int,int) {ops += reg == 0 ? 'S' : 'Q';}
  void ldr(int,int) {ops+='L';}
  void cbz(ARMEmitter::Size, Reg, ARMEmitter::ForwardLabel*) {ops+='C';}
  void brk(uint16_t magic) {assert(magic==0xCAFE); ops+='B';}
  void Bind(ARMEmitter::ForwardLabel*) {ops+='.';}
  void EmitSuspendInterruptCheck();
};
''' + code[i:j] + '''
int main() {
  for (bool enabled: {false,true}) for (bool pending: {false,true}) {
    Nfsw7::Enabled=enabled;
    Arm64JITCore jit;
    jit.CTX->Config.NeedsPendingInterruptFaultCheck=pending;
    jit.EmitSuspendInterruptCheck();
    std::string want;
    if (pending) want += OFFSET > 32760 ? "Q" : "S";
#ifdef _WIN32
    if (!(SELECTED && enabled && pending)) want += "LCB.";
#endif
    assert(want==jit.ops);
  }
}
'''
with tempfile.TemporaryDirectory() as td:
    dest = Path(td)/'emit'
    for mode, defines in enumerate(([], ['_WIN32'], ['_WIN32','FEX_IOS_HOST','ARCHITECTURE_arm64ec'], ['_WIN32','FEX_IOS_HOST'])):
        for offset in (32,51200):
            subprocess.run(['g++','-std=c++20','-Wall','-Wextra','-Werror','-x','c++',
                            '-DOFFSET='+str(offset),'-DSELECTED='+str(int(mode==3)),
                            *['-D'+d for d in defines],'-','-o',str(dest)],input=harness,text=True,check=True)
            subprocess.run([dest],check=True)
print('PASS 32 emitter cases covering WoW64, ARM64EC, generic Windows, non-Windows, on/off, both interrupt-page stores')
