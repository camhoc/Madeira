#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Differential replay in real i386 PE + linked ARM64 receiver with mock DXMT.
Counts guest instructions in selected calls only. These are not timing figures.
"""
import argparse, mmap, os, random, struct, sys
from pathlib import Path
sys.dont_write_bytecode=True
from test_pair import Pair, Machine, UC_HOOK_CODE, CACHE, FLOATS, DRAW, LOST

def exercised(p,enabled):
    p.options['MADEIRA_NFSW_CPU10']=str(enabled)
    p.open()
    assert p.uc.mem_read(p.sym['_nf10_cpu'],4)==struct.pack('<I',enabled)
    rng=random.Random(74142)
    expected=[]
    values={117:[None]*256,132:[None]*224}
    changes=hits=0
    def write(op,reg,data,offset):
        nonlocal hits,changes
        count=len(data)//16
        regs=[data[j:j+16] for j in range(0,len(data),16)]
        shadow=values[op]
        assert len(data)==16*count and 1<=count<=32 and reg+count<=len(shadow)
        address=FLOATS+offset if offset!=-1 else 0x340000-len(data)
        p.uc.mem_write(address,data)
        assert p.call('Set'+('Pixel' if op==132 else 'Vertex')+'ShaderConstantF',reg,address,count)==0
        # The source data must have been copied while the API call was active.
        assert bytes(p.uc.mem_read(address,len(data))) == data
        p.uc.mem_write(address,bytes(len(data)))
        if shadow[reg:reg+count]!=regs:
            expected.append((op,(reg,data)))
            shadow[reg:reg+count]=regs
            changes+=1
        else: hits+=1
    for op in [117,132]:
        for n in range(1,33):
            reg=len(values[op])-n
            data=struct.pack('<4I',0,0x80000000,0x7f801234,0xffc56789)*n
            write(op,reg,data,n%16)
            write(op,reg,data,-1)
            for i in [3,0,len(data)-1,16*(n//2)+9]:
                changed=bytearray(data)
                changed[i]^=128
                write(op,reg,bytes(changed),1)
                write(op,reg,bytes(changed),11)
                write(op,reg,data,15)
            write(op,reg,data,-1)
        # Full opaque data, variable overlaps and random unaligned pointers.
        for _ in range(100):
            n=rng.randrange(1,33)
            reg=rng.randrange(0,len(values[op])+1-n)
            data=rng.randbytes(16*n)
            write(op,reg,data,rng.randrange(16))
            delta=rng.randrange(n)
            write(op,reg+delta,data[16*delta:],rng.randrange(16))
    # Exercise generation comparisons even when register bytes are identical.
    write(117,0,bytes(512),1)
    p.put(CACHE+0x38,2)
    values[117]=[None]*256
    values[132]=[None]*224
    write(117,0,bytes(512),1)
    write(117,0,bytes(512),9)
    p.draw_hr=LOST
    assert p.call('DrawIndexedPrimitive',*DRAW)==LOST
    assert not int.from_bytes(p.uc.mem_read(CACHE+0x30,4),'little')
    actual=[rec for batch in p.log[1:] for rec in batch]
    assert actual==expected+[(105,DRAW)]
    assert len(p.log)>10
    return changes,hits,p.log

def probe(p,enabled):
    if enabled is not None:p.options['MADEIRA_NFSW_CPU10']=str(enabled)
    p.open()
    assert p.call('SetRenderState',7,1)==0
    trace=[]
    p.uc.hook_add(UC_HOOK_CODE,lambda u,addr,size,data:trace.append(addr))
    out={}
    for n in (1,2,4,8,12,16,24,32):
        p.uc.mem_write(FLOATS+1,bytes([n])*16*n)
        for label in ('miss','hit'):
            trace.clear()
            assert p.call('SetVertexShaderConstantF',0,FLOATS+1,n)==0
            out[(n,label)]=len(trace)
    return out

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('linked',type=Path)
    parser.add_argument('build',type=Path)
    parser.add_argument('--control',type=Path,help='Optional original Draw9 DXMT build tree')
    args=parser.parse_args()
    base=Path(os.environ.get('MADEIRA_BASE','/tmp/Madeira.base'))
    with base.open('rb') as old, args.linked.open('rb') as new, \
            mmap.mmap(old.fileno(),0,access=mmap.ACCESS_READ) as a, \
            mmap.mmap(new.fileno(),0,access=mmap.ACCESS_READ) as b:
        def make(path=args.build):
            return Pair(path,Machine(a,b))
        off=exercised(make(),0)
        on=exercised(make(),1)
        assert off==on
        print('PASS constants: %d writes, %d duplicates on each path. Same packet trace, bit patterns, overlapping ranges, epoch change and loss.'%on[:2])
        prev=probe(make(args.control),None) if args.control else probe(make(),0)
        optimized=probe(make(),1)
        print('i386 guest instruction counts, baseline %s' % ('Draw9' if args.control else 'CPU option off'))
        for n in (1,2,4,8,12,16,24,32):
            print('%2d vec4: '%n+', '.join('%s %d -> %d'%(k,prev[n,k],optimized[n,k]) for k in ('miss','hit')))
        assert all(optimized[n,k]<prev[n,k] for n in (8,12,16,24,32) for k in ('miss','hit'))
if __name__=='__main__':main()
