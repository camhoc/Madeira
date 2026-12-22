#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare i386 scalar setter traces through the ARM64 receiver with mock DXMT."""
import argparse
import mmap
import os
from pathlib import Path
import random
import struct
from test_pair import Pair, Machine, METHODS, CAP, CACHE, DEV, UC_HOOK_CODE
METHODS.update({90:'<III',92:'<III'})
NAMES = {80:'SetRenderState', 92:'SetSamplerState', 90:'SetTextureStageState'}

def get(p, addr):
    return struct.unpack('<I',p.uc.mem_read(addr,4))[0]

def flush(p):
    assert p.call('GetAvailableTextureMem') == 0

def exercise(p):
    rng = random.Random(120791)
    def write(op,*args):
        assert p.call(NAMES[op],*args)==0
    # Owner must be established through the generic path.
    write(80,7,0)
    # Force fixed count limit and multiple full drains.
    for i in range(260):
        write(80,8,i)
    flush(p)
    # Per-command generation, boundaries including FETCH4 and vertex textures.
    for op,slots,states in [(80,[None],[0,6,7,8,255,256,0xffffffff]),
                             (92,[0,15,16,256,257,260,261,0xffffffff],[0,1,7,8,9,13,14,0xffffffff]),
                             (90,[0,7,8,0xffffffff],[0,1,8,32,33,0xffffffff])]:
        for slot in slots:
            for state in states:
                key=() if slot is None else (slot,)
                for v in (0,0,0xffffffff,0xffffffff,1):
                    write(op,*key,state,v)
    for i in range(810):
        if i%103==0:
            p.put(CACHE+0x38,1+get(p,CACHE+0x38))
        n=rng.randrange(3)
        v=rng.getrandbits(32)
        cmd=((80,rng.randrange(7,256),v),(92,rng.randrange(16),rng.randrange(1,14),v),
             (90,rng.randrange(8),rng.randrange(1,33),v))[n]
        write(*cmd)
        if i & 1:
            write(*cmd)
    flush(p)
    for addr,val in ((CACHE+0x34,1),(CACHE+0x30,0)):
        old=get(p,addr)
        p.put(addr,val)
        for _ in range(2):
            write(80,7,123)
            write(92,0,7,231)
            write(90,1,31,255)
        p.put(addr,old)
    flush(p)
    # A new owner must drain before reverting to direct calls.
    write(80,7,1)
    p.put(0x18,0x77000)
    write(92,1,1,2)
    write(90,0,1,3)
    flush(p)
    return p.log, bytes(p.uc.mem_read(CACHE+0x38,0x74+800*8-0x38))

def count(p):
    assert p.call('SetRenderState',7,1)==0
    steps=[]
    p.uc.hook_add(UC_HOOK_CODE, lambda *args:steps.append(1))
    row=[]
    for op,args in [(80,(7,)),(92,(0,1)),(90,(1,2))]:
        for v in (2,3,3):
            steps.clear()
            assert p.call(NAMES[op],*args,v)==0
            if v==3:row.append(len(steps))
    flush(p)
    return p.log,row

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('linked',type=Path)
    parser.add_argument('build',type=Path)
    parser.add_argument('--control',type=Path,help='Optional World 11 dx-build directory')
    args=parser.parse_args()
    base=Path(os.environ.get('MADEIRA_BASE','/tmp/Madeira.base'))
    with base.open('rb') as old, args.linked.open('rb') as new, \
            mmap.mmap(old.fileno(),0,access=mmap.ACCESS_READ) as a, \
            mmap.mmap(new.fileno(),0,access=mmap.ACCESS_READ) as b:
        def make(enabled,control=None):
            p=Pair(control or args.build,Machine(a,b))
            p.options['MADEIRA_NFSW_ARM12']=str(int(enabled))
            p.open()
            if control is None:
                assert get(p,p.sym['_nf12_arm'])==enabled
            return p
        ref=exercise(make(False))
        on=exercise(make(True))
        assert on==ref
        if args.control:assert exercise(make(False,args.control))==on
        before,old_steps=count(make(False,args.control))
        after,new_steps=count(make(True))
        assert before==after and sum(new_steps)<sum(old_steps)
        print('PASS scalar12 i386/ARM64: matching traces and cache state, packet limit, recording, '
              'off, thread change, epoch change, render, stage, sampler and FETCH4 boundaries')
        print('Synthetic i386 instructions, changed/repeated values, render, sampler, stage. '
              +('World 11' if args.control else 'off')+' '+str(old_steps)+' vs on '+str(new_steps))

if __name__=='__main__':main()
