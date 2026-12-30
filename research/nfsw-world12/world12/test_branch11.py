#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Compile the private WoW64 L1 probes and execute their AArch64 branch paths.
Usage: python3 test_branch11.py src/FEX [FEX-with-emitter-headers]
"""
from pathlib import Path
import itertools, random, struct, sys
import unicorn as u
from unicorn import arm64_const as arm
from test_l1 import assemble

def verify(src,hdr):
    if not __debug__ or u.__version__ != '2.1.4':
        raise RuntimeError('Assertions and Unicorn 2.1.4 required')
    words=assemble(src,hdr,matrix=True)
    branches=list(itertools.product(('BR','BLR','RET','CheckTF'),(False,True),(False,True)))
    code, state, l1 = 0x100000, 0x7c00001000, 0x7c12345000
    host0,host1,miss = 0x15d014180,0x15d014200,0x15d014300
    vm=u.Uc(u.UC_ARCH_ARM64,u.UC_MODE_ARM)
    for start,length in ((code,8192),(state,4096),(l1,2*1024*1024),(host0&~4095,4096)):
        vm.mem_map(start,length)
    vm.mem_write(state+0xab8,struct.pack('<Q',miss))
    pc_trace=[]
    reads=[]
    vm.hook_add(u.UC_HOOK_CODE,lambda _,pc,*a:pc_trace.append(pc))
    vm.hook_add(u.UC_HOOK_MEM_READ,lambda _,access,addr,size,*a:reads.append((addr,size)))
    rng=random.Random(22511)
    ips=[0,1,0xfffe,0xffff,0x10000,0x10001,0x7fffffff,0x80000000,
         0xfffffffe,0xffffffff,0x100000000,0xffffffffffffffff]+[rng.getrandbits(32) for i in range(52)]
    trials=changes=fast=0
    for idx,(hint,guard,fixed) in enumerate(branches):
        old,new=words[2*idx:2*idx+2]
        change=fixed and guard and hint in ('RET','BR')
        if not change:
            # Dynamic cache, explicit guard opt-out, calls and debug exits.
            assert old==new,(hint,guard,fixed)
        else:
            changes+=1
            assert len(old)==56 and len(new)==60
            assert old[:20]==new[:20] and old[28:]==new[32:]
            assert struct.unpack_from('<III',new,20)==(0xb5000060,0xb4000041,0xd65f0020 if hint=='RET' else 0xd61f0020)
        if not guard:
            continue
        for opt,probe in enumerate((old,new)):
            pc=code+256*(idx*2+opt)
            vm.mem_write(pc,probe)
            for i,ip in enumerate(ips):
                mask=65535 if fixed else (1<<(12+i%5))-1
                slot=l1+(ip&mask)*32
                alias=ip^0x10000
                vm.mem_write(state+160,struct.pack('<QQ',l1,mask*32))
                cases=[
                    (host0,ip,host1,alias,host0),
                    (host0,alias,host1,ip,host1),
                    (host0,alias,host1,ip^(1<<32),miss),
                    (0,ip,host1,ip,host1),
                    (host0,alias,0,ip,miss),
                    (host0,ip,host1,ip,host0),
                    (0,0,0,0,miss),
                    (0,ip,0,ip,miss)]
                for k,(*ways,expected) in enumerate(cases):
                    flags=((i+3*k)&15)<<28
                    vm.mem_write(slot,struct.pack('<QQQQ',*ways))
                    vm.mem_write(state+24,struct.pack('<Q',0xdeadbeef))
                    for reg,val in [(arm.UC_ARM64_REG_X28,state),(arm.UC_ARM64_REG_X20,ip),
                                    (arm.UC_ARM64_REG_SP,0x7cfffffff0),(arm.UC_ARM64_REG_LR,0xfeedc0de),
                                    (arm.UC_ARM64_REG_NZCV,flags)]:
                        vm.reg_write(reg,val)
                    pc_trace.clear()
                    reads.clear()
                    vm.emu_start(pc,expected,count=24)
                    assert vm.reg_read(arm.UC_ARM64_REG_PC)==expected
                    assert vm.reg_read(arm.UC_ARM64_REG_X28)==state
                    assert vm.reg_read(arm.UC_ARM64_REG_X2)==slot
                    assert vm.reg_read(arm.UC_ARM64_REG_X20)==ip
                    assert vm.reg_read(arm.UC_ARM64_REG_NZCV)==flags
                    assert vm.reg_read(arm.UC_ARM64_REG_SP)==0x7cfffffff0
                    assert vm.reg_read(arm.UC_ARM64_REG_LR)==(pc+len(probe) if hint=='BLR' else 0xfeedc0de)
                    assert struct.unpack('<Q',vm.mem_read(state+24,8))[0]==(ip if expected==miss else 0xdeadbeef)
                    assert any(a==slot for a,n in reads)
                    assert all(slot<=a and a+n<=slot+(16 if expected==host0 else 32)
                               for a,n in reads if l1<=a<l1+2*1024*1024)
                    if change and expected==host0:
                        taken=sum((a+4)!=b for a,b in zip(pc_trace,pc_trace[1:]))
                        assert len(pc_trace)==8 and taken==1-opt
                        fast+=opt
                    trials+=1
    assert (changes,fast,trials)==(2,256,8192)
    print(f'PASS Hot11 L1 branch: {trials} AArch64 trials, 14 unchanged probe pairs, {fast} first-way RET/BR hits with 0 vs 1 preceding taken branches and 8 instructions on both paths')
if __name__=='__main__':
    src=Path(sys.argv[1]) if len(sys.argv)>1 else Path('src/FEX')
    verify(src,Path(sys.argv[2]) if len(sys.argv)>2 else src)
