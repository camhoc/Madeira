#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compile the live frontend with instrumented IR helpers, then execute two AArch64 models.

The short AArch64 sequence models the intended lowering, not a capture of
the new compiler running in Madeira. The baseline uses the four instructions
observed for a stdcall return, parameterized by its immediate.
"""
from pathlib import Path
import tempfile, subprocess, sys
import struct
from unicorn import Uc, UcError, UC_ARCH_ARM64, UC_MODE_ARM, UC_HOOK_MEM_READ, UC_ERR_READ_UNMAPPED
from unicorn.arm64_const import UC_ARM64_REG_X8, UC_ARM64_REG_X19, UC_ARM64_REG_X21, UC_ARM64_REG_NZCV
src = Path(sys.argv[1]) if len(sys.argv)>1 else Path('src/FEX')
core = src / 'FEXCore/Source/Interface/Core'
code = (core/'OpcodeDispatcher.cpp').read_text()
i = code.index('void OpDispatchBuilder::RETOp(OpcodeArgs)')
j = code.index('\n}',i)+2
assert 'NFSW11 stdcall' in code[i:j]
harness = r"""
#include <cstdint>
#include <cassert>
#include <initializer_list>
using Ref = uint64_t;
enum class OpSize : int {i8Bit = 1, i32Bit = 4, i64Bit = 8};
enum class BranchHint {Return};
namespace X86State { enum { REG_RSP }; }
namespace Nfsw7 { bool Hot11; }
struct Arg {
  struct { struct { unsigned Size; } Literal; } Data;
  unsigned Kind;
  uint64_t Value;
  bool IsLiteral() const { return Kind==0; }
  uint64_t Literal() const { assert(IsLiteral());return Value; }
};
struct Input { unsigned Flags; int OP; Arg Src[1]; };
struct Fault {};
#define OpcodeArgs const Input* Op
struct OpDispatchBuilder {
  struct Context {
    uint64_t Base=0;
    uint64_t GetGuestBase() const { return Base; }
  } Instance, *CTX = &Instance;
  uint64_t sp{},ip{},read_addr{},mem{};
  bool BlockSetRIP=false, fault=false;
  unsigned reads=0, pops=0, added=0, stores=0, exits=0;
  OpSize mode=OpSize::i32Bit;
  uint64_t trunc(uint64_t a) const {return mode==OpSize::i32Bit?uint32_t(a):a;}
  OpSize GetGPROpSize() const {return mode;}
  Ref LoadGPRRegister(int reg) const {assert(reg==X86State::REG_RSP); return sp;}
  Ref _RMWHandle(Ref a) const {return a;}
  Ref stackread(Ref a) {
    assert(!reads && !stores && !exits && !added);
    ++reads; read_addr=CTX->Base+trunc(a);
    if(fault) throw Fault{};
    return trunc(mem);
  }
  Ref _LoadMemGPR(OpSize size, Ref a, OpSize align) {
    assert(size==OpSize::i32Bit && align==OpSize::i8Bit && mode==size);
    return stackread(a);
  }
  Ref Pop(OpSize size,Ref& a) {
    assert(size==mode);
    ++pops; Ref v=stackread(a);a=trunc(a+unsigned(size));return v;
  }
  Ref LoadSourceGPR(const Input*,Arg arg,unsigned) const {return arg.Value;}
  Ref Add(OpSize size,Ref a,uint64_t d) {
    assert(reads==1 && size==mode && stores==0 && added==0);
    if(!pops) assert(4<=d && d<=4095);
    ++added;
    return trunc(a+d);
  }
  void StoreGPRRegister(int reg,Ref v) {
    assert(reg==X86State::REG_RSP && reads==1 && stores==0 && exits==0);sp=v;++stores;
  }
  void ExitFunction(Ref ptr,BranchHint hint) {
    assert(stores==1 && !exits && hint==BranchHint::Return);ip=ptr;++exits;
  }
  void RETOp(OpcodeArgs);
};
""" + code[i:j] + r"""
void check(int opcode,unsigned kind,unsigned width,unsigned imm,uint64_t base,
           OpSize mode,bool opt,bool fault,uint64_t sp) {
  Nfsw7::Hot11=opt;
  OpDispatchBuilder b;
  b.CTX->Base=base; b.mode=mode; b.fault=fault;
  b.sp=sp; b.mem=0xdeadbeef00000000ull|(uint32_t(imm*36313u)^uint32_t(sp));
  Input arg{};arg.OP=opcode;
  arg.Src[0].Kind=kind;arg.Src[0].Data.Literal.Size=width;arg.Src[0].Value=imm;
  bool fast = SELECTED && opt && base && mode==OpSize::i32Bit && opcode==0xc2 && !kind && width==2 && imm<=4091;
  bool threw=false;
  try {b.RETOp(&arg);} catch (const Fault&) {threw=true;}
  assert(b.reads==1 && b.read_addr==base+b.trunc(sp));
  assert(b.pops==unsigned(!fast));
  assert(threw==fault && b.BlockSetRIP==!fault);
  assert(b.exits==unsigned(!fault) && b.stores==unsigned(!fault));
  if(fault){assert(b.sp==sp && !b.added);return;}
  assert(b.ip==b.trunc(b.mem) && b.added==unsigned(opcode==0xc2));
  assert(b.sp==b.trunc(sp+unsigned(mode)+(opcode==0xc2?imm:0)));
}
int main() {
  for (int opcode:{0xc2,0xc3})
  for (unsigned kind:{0u,1u,2u})
  for (unsigned width:{1u,2u,4u})
  for (unsigned imm:{0u,1u,4u,12u,20u,4091u,4092u,65535u,65536u})
  for (uint64_t base:{0ull,0x7200000000ull})
  for (auto mode:{OpSize::i32Bit,OpSize::i64Bit})
  for (bool opt:{false,true})
  for (bool fault:{false,true})
  for (uint64_t sp:{0ull,1ull,0x12345678fff00000ull,0xfffffffcull,0xffffffffull})
    check(opcode,kind,width,imm,base,mode,opt,fault,sp);
  for(unsigned imm=0;imm<65536;imm++)
    check(0xc2,0,2,imm,0x7200000000ull,OpSize::i32Bit,true,false,0xfeedbeeffffffffcull);
}
"""
with tempfile.TemporaryDirectory() as td:
    dest = Path(td)/'ret'
    for mode, defines in enumerate(([], ['_WIN32'], ['_WIN32','FEX_IOS_HOST'],
                                     ['_WIN32','FEX_IOS_HOST','FEX_GUEST_WINDOW','ARCHITECTURE_arm64ec'],
                                     ['_WIN32','FEX_IOS_HOST','FEX_GUEST_WINDOW'])):
        subprocess.run(['g++','-std=c++20','-Wall','-Wextra','-Werror','-x','c++',
                        '-DSELECTED='+str(int(mode==4)),
                        *['-D'+d for d in defines],'-','-o',str(dest)],input=harness,text=True,check=True)
        subprocess.run([dest],check=True)
print('PASS RETOp with modeled helpers, five targets, all imm16 values, C3 and patched-source exclusions, fault ordering')

def evaluate():
    base=0x7200000000
    code=0x10000
    u=Uc(UC_ARCH_ARM64,UC_MODE_ARM)
    u.mem_map(code,0x20000)
    u.mem_map(base,4096)
    u.mem_map(base+0xfffff000,4096)
    reads=[]
    def on_read(u,access,a,size,value,data):
        reads.append((a,size))
    u.hook_add(UC_HOOK_MEM_READ,on_read)
    runs=0
    for seq,imm in enumerate((*range(0,132,4),1,3,7,255,2048,4090,4091)):
        # Baseline: MOV x20,x8; LDR w21,[x19,w20,UXTW]; ADD w20,w20,#4; ADD w8,w20,#imm
        # Fused: LDR w21,[x19,w8,UXTW]; ADD w8,w8,#(imm+4)
        reference=(0xaa0803f4,0xb8744a75,0x11001294,0x11000288|(imm<<10))
        candidate=(0xb8684a75,0x11000108|((imm+4)<<10))
        for index,words in enumerate((reference,candidate)):
            pc=code+64*seq+32*index
            u.mem_write(pc,struct.pack('<'+'I'*len(words),*words))
            for addr in [0,1,16,4092,0xfffff000,0xfffffff9,0xfffffffc,0x60000000]:
                fault=addr==0x60000000
                for flags in [0,0x50000000,0xa0000000,0xf0000000]:
                    raw=0xabc0000000000000|addr
                    val=(imm*11111 ^ addr ^ flags)&0xffffffff
                    if not fault:u.mem_write(base+addr,struct.pack('<I',val))
                    reads.clear()
                    for reg,x in [(UC_ARM64_REG_X8,raw),(UC_ARM64_REG_X19,base),(UC_ARM64_REG_X21,0x123400000004),(UC_ARM64_REG_NZCV,flags)]:
                        u.reg_write(reg,x)
                    try:u.emu_start(pc,pc+len(words)*4);assert not fault
                    except UcError as e:assert fault and e.errno==UC_ERR_READ_UNMAPPED
                    assert u.reg_read(UC_ARM64_REG_X8)==(raw if fault else (addr+imm+4)&0xffffffff)
                    assert u.reg_read(UC_ARM64_REG_X21)==(0x123400000004 if fault else val)
                    assert u.reg_read(UC_ARM64_REG_X19)==base and u.reg_read(UC_ARM64_REG_NZCV)==flags
                    if not fault:assert reads==[(base+addr,4)]
                    runs+=1
    print(f'PASS {runs} AArch64 RET model runs, 4 vs 2 instructions, ESP wrap, flags, one read and unmapped stack')
evaluate()
