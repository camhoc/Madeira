#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compile the production L1 emitter bodies. Exercise fill, switch, return and miss cases."""
from pathlib import Path
import itertools, random, struct, subprocess, sys, tempfile
import unicorn as u
from unicorn import arm64_const as arm
from test_l1 import assemble, CORE, between

def verify_configuration(src):
    core=src/CORE
    module=(src/'Source/Windows/WOW64/Module.cpp').read_text()
    cfg=between(module,'    Nfsw7::Hot12 =','    if (Nfsw7::Enabled) {')
    context=between(module,'    uint64_t UnusedCallRetSP {};','#else')
    assert module.index('Nfsw7::FixedL1 =')<module.index('Nfsw7::Hot11 =')<module.index('Nfsw7::Hot12 =')<module.index('CTX = FEXCore::Context::Context::CreateNewContext')
    assert module.count('HandleAccessViolation(Thread, FaultAddress, PredictorSP)')==1
    assert (core/'Core.cpp').read_text().count('State.L1Pointer = Thread->LookupCache->GetL1Pointer();')==1
    em=(core/'ArchHelpers/Arm64Emitter.cpp').read_text()
    assert em.index('void Arm64Emitter::FillStaticRegs(')<em.index('  LoadGuestBaseReg();')<em.index('if (Nfsw7::Hot12)')
    assert em.count('ARMEmitter::XReg::x25, ARMEmitter::XReg::x26')==2
    body=r"""
#include "nf7_l1.h"
#include <cassert>
#include <cstdlib>
#include <cstdint>
#include <cstdio>
struct Regs {uint64_t X25;} regs;
int main() {
  int n=0;
  auto *Context = &regs;
  for (auto v: {"unset","","0","1","2","01","invalid"})
    for (bool hot: {true,false}) for (bool fixed: {true,false}) for (bool disk: {true,false}) {
      auto NfswDisk = [=]{return disk;};
      Nfsw7::Hot11=hot;
      Nfsw7::FixedL1=fixed;
      if (std::string_view{v}=="unset") unsetenv("MADEIRA_NFSW_FEX12");
      else setenv("MADEIRA_NFSW_FEX12",v,1);
      @cfg@
      bool expect=hot && fixed && !disk && (!*v || std::string_view{v}=="unset" || std::string_view{v}=="1");
      assert(Nfsw7::Hot12==expect);
      Context->X25=0xcafefeed;
      @context@
      PredictorSP=0xdeadbeef;
      assert(Context->X25==(expect ? 0xcafefeed : 0xdeadbeef));
      ++n;
    }
  printf("PASS FEX12: %d selector and simulated callret reset contexts\n",n);
}
""".replace('@cfg@',cfg).replace('@context@',context)
    with tempfile.TemporaryDirectory() as td:
        binary=Path(td)/'select'
        subprocess.run(['g++','-std=c++20','-I'+str(core),'-x','c++','-','-o',str(binary)],input=body,text=True,check=True)
        subprocess.run([binary],check=True)

def verify(src,hdr):
    if not __debug__ or u.__version__!='2.1.4':
        raise RuntimeError('Assertions and Unicorn 2.1.4 required')
    verify_configuration(src)
    fill,*words=assemble(src,hdr,cached=True)
    old_matrix=assemble(src,hdr,matrix=True)
    old_dispatch=assemble(src,hdr)
    assert fill==struct.pack('<I',0xf9405399) # ldr x25, [x28, #160]
    code=0x100000
    states=[0x7c00001000,0x7c00004000]
    tables=[0x7c12345000,0x7c223b0000]
    host0,host1,miss=0x15d014180,0x15d014200,0x15d014300
    vm=u.Uc(u.UC_ARCH_ARM64,u.UC_MODE_ARM)
    vm.mem_map(code,16384)
    vm.mem_map(host0&~4095,4096)
    vm.mem_write(code,fill)
    for state,table in zip(states,tables):
        vm.mem_map(state,4096)
        vm.mem_write(state+0xab8,struct.pack('<Q',miss))
        vm.mem_map(table,2*1024*1024)
    pcs,reads=[],[]
    vm.hook_add(u.UC_HOOK_CODE,lambda _,pc,*a:pcs.append(pc))
    vm.hook_add(u.UC_HOOK_MEM_READ,lambda _,access,addr,size,*a:reads.append((addr,size)))
    rng=random.Random(22512)
    ips=[0,1,0xfffe,0xffff,0x10000,0x10001,0x7fffffff,0x80000000,
         0xfffffffe,0xffffffff,0x100000000,0xffffffffffffffff]+[rng.getrandbits(32) for i in range(52)]
    trials=first=changes=0
    for idx,(hint,dispatch,fixed) in enumerate(itertools.product(('BR','BLR','RET','CheckTF'),(False,True),(False,True))):
        old,new=words[2*idx:2*idx+2]
        if dispatch:
            assert old==old_dispatch[2+int(fixed)]
        else:
            assert old==old_matrix[(idx//4)*8+5+2*int(fixed)]
        if not fixed:
            assert old==new
        else:
            assert len(new)==len(old)-4 and old[4:8]==new[:4] and old[12:]==new[8:]
            changes+=1
        ripreg=arm.UC_ARM64_REG_X2 if dispatch else arm.UC_ARM64_REG_X20
        setreg=arm.UC_ARM64_REG_X0 if dispatch else arm.UC_ARM64_REG_X2
        for opt,probe in enumerate((old,new)):
            pc=code+256*(1+idx*2+opt)
            vm.mem_write(pc,probe)
            for i,ip in enumerate(ips):
                table=tables[i%2];state=states[i%2]
                mask=65535 if fixed else (1<<(12+i%5))-1
                slot=table+(ip&mask)*32
                alias=ip^0x10000
                vm.mem_write(state+160,struct.pack('<QQ',table,mask*32))
                vm.reg_write(arm.UC_ARM64_REG_X28,state)
                vm.reg_write(arm.UC_ARM64_REG_X25,0xf00d)
                if opt and fixed:
                    vm.emu_start(code,code+len(fill))
                    assert vm.reg_read(arm.UC_ARM64_REG_X25)==table
                cases=[(host0,ip,host1,alias,host0),(host0,alias,host1,ip,host1),
                       (host0,alias,host1,ip^(1<<32),miss),(0,ip,host1,ip,host1),
                       (host0,alias,0,ip,miss),(host0,ip,host1,ip,host0),
                       (0,0,0,0,miss),(0,ip,0,ip,miss)]
                for k,(*ways,expected) in enumerate(cases):
                    flags=((i+3*k)&15)<<28
                    vm.mem_write(slot,struct.pack('<QQQQ',*ways))
                    vm.mem_write(state+24,struct.pack('<Q',0xdeadbeef))
                    for reg,val in [(ripreg,ip),(arm.UC_ARM64_REG_SP,0x7cfffffff0),(arm.UC_ARM64_REG_LR,0xfeedc0de),
                                    (arm.UC_ARM64_REG_NZCV,flags)]:
                        vm.reg_write(reg,val)
                    pcs.clear();reads.clear()
                    vm.emu_start(pc,expected,count=24)
                    assert vm.reg_read(arm.UC_ARM64_REG_PC)==expected
                    assert vm.reg_read(arm.UC_ARM64_REG_X28)==state
                    assert vm.reg_read(arm.UC_ARM64_REG_X25)==(table if fixed and opt else 0xf00d)
                    assert vm.reg_read(setreg)==slot and vm.reg_read(ripreg)==ip
                    assert vm.reg_read(arm.UC_ARM64_REG_NZCV)==flags
                    assert vm.reg_read(arm.UC_ARM64_REG_SP)==0x7cfffffff0
                    assert vm.reg_read(arm.UC_ARM64_REG_LR)==(pc+len(probe) if hint=='BLR' and not dispatch else 0xfeedc0de)
                    assert struct.unpack('<Q',vm.mem_read(state+24,8))[0]==(ip if expected==miss and not dispatch else 0xdeadbeef)
                    assert any(a==slot for a,n in reads)
                    assert all(slot<=a and a+n<=slot+(16 if expected==host0 else 32)
                               for a,n in reads if table<=a<table+2*1024*1024)
                    assert any(a==state+160 for a,n in reads)==(not(fixed and opt))
                    if fixed and expected==host0 and (dispatch or hint in ('RET','BR')):
                        assert len(pcs)==8-opt
                        first+=opt
                    trials+=1
    assert (changes,first,trials)==(8,768,16384)
    print(f'PASS FEX12: {trials} AArch64 probes, thread switches, re-entry, both ways, collisions, null targets, flags, wrap, dynamic fallbacks')
    print(f'PASS FEX12: {first} first-way RET/BR/dispatcher hits saw 8 to 7 instructions and no per-probe L1Pointer load after register fill')
if __name__=='__main__':
    src=Path(sys.argv[1]) if len(sys.argv)>1 else Path('src/FEX')
    verify(src,Path(sys.argv[2]) if len(sys.argv)>2 else src)
