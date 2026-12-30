#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise real i386 PE thunks and the linked ARM64 receiver with mocked DXMT.

Usage: python3 test_arm12.py Madeira.tuned dx-build
Supply --control OLD/dx-build --control-host OLD/Madeira.tuned to measure
the old guest and receiver. Otherwise the baseline is the disabled new path.
Dynamic instruction counts describe the synthetic replay, not device timing.
"""
import argparse
from contextlib import ExitStack
import mmap
import os
from pathlib import Path
import random
import struct
import sys
sys.dont_write_bytecode = True

from test_pair import (Pair, Machine, UC_HOOK_CODE, CACHE, DEV, FLOATS, DRAW, LOST,
                       VEC, DEVICE, PACKET8, PACKET9, WINDOW,
                       ARM12, OFFSET12, EXT12, MAGIC12, FLAG12, METHODS)
from test_arm import ARG, BAD, OUT, SEAL, RW, packet
from test_const10 import exercised

NAMES = {117:'SetVertexShaderConstantF', 132:'SetPixelShaderConstantF'}
MAGIC = struct.Struct('<QQ4I')


def u32(p, address):
    return struct.unpack('<I',p.uc.mem_read(address,4))[0]


def counters(p):
    magic, dev, c, h, v, last = MAGIC.unpack(p.uc.mem_read(p.sym['_q6']+OFFSET12,MAGIC.size))
    assert magic == MAGIC12 and dev == DEVICE and h <= c and (not c or last != 0)
    return c, h, v


def write(p, op, reg, data, shift=1):
    ptr = FLOATS + shift
    assert 0 < len(data) <= 512 and len(data) % 16 == 0
    p.uc.mem_write(ptr,data)
    result = p.call(NAMES[op],reg,ptr,len(data)//16)
    assert result == 0, (op,reg,len(data),hex(result))
    assert p.uc.mem_read(ptr,len(data)) == data
    # The source can disappear before the receiver actually executes.
    p.uc.mem_write(ptr,bytes([0xd9])*len(data))


def flattened(p):
    return [rec for batch in p.log[1:] for rec in batch]


def replay(p, with_hits, mixed=False):
    """The first six post-cache histogram buckets in a World11 5,000-frame window.
    The original histogram does not identify sizes within a bucket or duplicate
    lengths. Draws, operands, repeats and interleaving are deterministic fixtures.
    """
    hist = [1364151,834625,2291992,1597917,2708317,1759992]
    bins = [(1,1),(2,2),(3,4),(5,8),(9,16),(17,32)]
    weights = [round(384*i/sum(hist)) for i in hist]
    weights[2] += 384-sum(weights)
    rng = random.Random(0x12d3d9)
    sizes = [rng.randint(lo,hi) for ((lo,hi),cnt) in zip(bins,weights) for _ in range(cnt)]
    rng.shuffle(sizes)
    assert len(sizes) == 384
    p.geometry()
    assert p.call('SetRenderState',7,1) == 0
    expected = [(80,(7,1))]
    inst = [0,0,0]   # i386 shader, i386 all, ARM64 receiver including mock returns
    inside = False
    def guest(*_):
        inst[1] += 1
        if inside:
            inst[0] += 1
    def native(*_):
        inst[2] += 1
    p.uc.hook_add(UC_HOOK_CODE,guest)
    p.host.uc.hook_add(UC_HOOK_CODE,native)
    writes = vectors = repeated = 0
    if mixed:
        METHODS.update({90:"<III",92:"<III"})
    for i,n in enumerate(sizes):
        if mixed:
            # Approximate the scalar proportions in a 5k-frame window.
            # Deterministic values, not captured game frames.
            if i<286:
                assert p.call("SetRenderState", 7, i&1)==0
                expected.append((80,(7,i&1)))
                for repeat in range(1+int(i<88)):
                    assert p.call("SetRenderState",7,i&1)==0
            if i<144:
                val=1+(i&1)
                assert p.call("SetSamplerState",1,5,val)==0
                expected.append((92,(1,5,val)))
                if i<124: assert p.call("SetSamplerState",1,5,val)==0
            if i<4:
                val=2+(i&1)
                assert p.call("SetTextureStageState",0,1,val)==0
                expected.append((90,(0,1,val)))
                for repeat in range(2+int(i==0)):
                    assert p.call("SetTextureStageState",0,1,val)==0
        op = 117 if i%11 < 9 else 132
        data = struct.pack('<I',i+11)+rng.randbytes(16*n-4)
        reg = rng.randrange(0,(256 if op==117 else 224)-n+1)
        expected.append((op,(reg,data)))
        inside = True
        write(p,op,reg,data,i%16)
        writes += 1
        vectors += n
        if with_hits and i%3==0:
            write(p,op,reg,data,(i+9)%16)
            writes += 1
            vectors += n
            repeated += 1
        inside = False
        if i%6!=0:
            expected.append((105,DRAW))
            assert p.call('DrawIndexedPrimitive',*DRAW)==0
    assert len(p.magics)==40 and p.magics==[PACKET9]*40, len(p.magics)
    assert flattened(p)==expected and len(expected)==(1139 if mixed else 705)
    if p.arm12:
        checks,hits,values=counters(p)
        assert (checks,hits)==(writes,repeated), ((checks,hits),(writes,repeated))
        assert values == vectors
    return inst


def count_replay(make):
    for hits,mixed in [(False,False),(True,False),(True,True)]:
        if mixed:print("Mixed trace also includes 941 scalar requests, 434 changed.")
        old = replay(make('control'),hits,mixed)
        disabled = replay(make('0'),hits,mixed)
        new = replay(make('1'),hits,mixed)
        print('Replay %d synthetic writes, %d duplicates, 320 draws, 40 packets. '
              'i386 shader / i386 full / ARM64 receiver'%((512,128) if hits else (384,0)))
        print('  control %s   ARM12 off %s   ARM12 on %s'%(old,disabled,new))
        print('  i386 shader reduction %.1f%%; full synthetic sequence %.1f%%'%
              (100*(1-new[0]/old[0]),100*(1-new[1]/old[1])))
    print('PASS identical delivered shader values and draw order in all synthetic replays')


def combinations(make):
    for exe,match in [(r'C:\Games\NFSW.EXE',True),('SBRW.Launcher.exe',False),('othernfsw.exe',False)]:
        for i in range(8):
            p = make(str(i&1))
            p.exe = exe
            p.options['MADEIRA_NFSW_TEX10'] = str(i>>1&1)
            p.options['MADEIRA_NFSW_CPU10'] = str(i>>2)
            p.open()
            on = i==7 and match
            assert p.arm12==on and u32(p,p.sym['_nf12_arm'])==int(on)
    p=make('')
    p.open()
    assert p.arm12 and counters(p)==(0,0,0)
    print('PASS ARM12 default and 24 switch/game/launcher combinations')


def differential(make):
    # test_const10 includes ranges ending at the last mapped byte, all vector
    # counts, signed zeros, noncanonical NaN payloads, unaligned addresses,
    # overlapping writes, generation changes, queue pressure and device loss.
    p=make('1')
    old=exercised(make('control'),1)
    new=exercised(p,1)
    assert old[:2]==new[:2]
    assert [r for seq in old[2][1:] for r in seq] == flattened(p)
    print('PASS %d modified and %d duplicate writes, byte-identical native delivery, '
          'full-queue flush, epochs and device loss'%new[:2])


def epochs_and_stream(make):
    p=make('1')
    p.open()
    assert p.call('SetRenderState',7,1)==0
    result=[(80,(7,1))]
    for generation in (1,2,3,0xfffffffe,0xffffffff,1):
        p.put(CACHE+0x38,generation)
        for op in NAMES:
            for shift in range(16):
                write(p,op,5,VEC,shift)
            result.append((op,(5,VEC)))
    assert p.call('DrawIndexedPrimitive',*DRAW)==0
    assert flattened(p)==result+[(105,DRAW)]
    assert counters(p)[:2]==(192,180), counters(p)
    p=make('1')
    assert p.stream(2)==0
    assert p.log[-1][:2]==[(80,(7,1)),(117,(3,VEC))]
    write(p,117,3,VEC)
    assert p.call('DrawIndexedPrimitive',4,0xfffffffc,11,4,1,2)==0
    assert p.magics==[PACKET8,PACKET8]
    assert p.log[-1]==p.log[-2][2:] and counters(p)[:2]==(2,1)
    print('PASS 16 source alignments, independent VS/PS banks, nonzero epochs, '
          'duplicate-only Stream8 prefix with indexed draw and restore')



def receiver(m):
    # The test_arm harness maps the packet and regular tail. Extend exactly
    # one page for the larger reserved mirror following the same packet.
    m.uc.mem_map(ARG+0x6000,0x1000,RW)
    address=ARG+OFFSET12
    empty=MAGIC.pack(MAGIC12,DEVICE,0,0,0,0)+bytes(EXT12-MAGIC.size)
    m.uc.mem_write(address+EXT12,b'after')
    m.uc.mem_write(address-6,b'before')

    def make(ops=(80,117,132)):
        blob,calls=packet(ops)
        for op,ptr in calls:
            if op in NAMES:
                struct.pack_into('<I',blob,ptr-ARG-8,op|FLAG12)
                struct.pack_into('<I',blob,ptr-ARG+20,7)
        return blob
    def reject(where, value, shadow=empty):
        data=make()
        if where is not None:
            struct.pack_into('<I',data,where,value)
        m.uc.mem_write(address,shadow)
        rc,reply=m.invoke(data)
        data[24:48]=bytes(24)
        assert rc==BAD and not m.calls and reply==data, (where,value,rc)
        assert m.uc.mem_read(address,EXT12)==shadow
    for ofs in (0,8):
        broken=bytearray(empty)
        broken[ofs]^=1
        reject(None,None,bytes(broken))
    # A bad last shader must prevent dispatch or shadow updates of all
    # previous records, even with a perfectly formed state command first.
    at=48+32+64
    for field,value in [
        (0,FLAG12|80),(0,FLAG12|105),(0,FLAG12|0xffff),
        (4,0),(4,24),(4,32),(4,48),(4,80),(4,0xffffffff),
        (8,0),(12,0),(16,223),(16,0xffffffff),(20,0),(20,0xfffffffc),
        (24,0),(24,3),(24,33),(24,0xffffffff),(28,0)]:
        reject(at+field,value)
    reject(48,FLAG12|80)
    blob=make((117,))
    # Header + data fit, mirror cannot fit into the 32-bit process.
    high=WINDOW+0xfffff000
    struct.pack_into('<I',blob,48+20,(high+48+32)&0xffffffff)
    assert m.invoke(blob,arg=high)[0]==BAD and not m.calls
    blob=make((117,117,132,132,105))
    m.uc.mem_write(address,empty)
    rc,reply=m.invoke(blob)
    assert rc==0 and [op for op,ptr in m.calls]==[117,132,105]
    assert OUT.unpack_from(reply,24)==(5,0,0,0,0,SEAL)
    assert MAGIC.unpack(m.uc.mem_read(address,MAGIC.size))==(MAGIC12,DEVICE,4,2,8,7)
    for i in range(4):
        assert struct.unpack_from('<I',reply,48+64*i+28)==(0,)
    for hr,code in [(LOST,0),(0,BAD)]:
        m.uc.mem_write(address,empty)
        rc,reply=m.invoke(blob,results={2:(hr,code)})
        assert rc==0 and [op for op,ptr in m.calls]==[117,132]
        assert OUT.unpack_from(reply,24)==(3,3,132,hr,code,SEAL)
    assert m.uc.mem_read(address+EXT12,5)==b'after'
    assert m.uc.mem_read(address-6,6)==b'before'
    print('PASS ARM12 receiver rejection before prefix, window and bank bounds, '
          'per-record status, duplicate accounting, HRESULT and transport failure')


def bypass(make):
    METHODS.update({117:'<III',132:'<III'})
    for op in NAMES:
        p=make('1')
        p.open()
        write(p,op,0,VEC)
        p.uc.mem_write(FLOATS,bytes(16*33))
        # A longer range that is valid for D3D9 bypasses the fast path.
        # It must flush pending writes and invalidate the affected mirror.
        assert p.call(NAMES[op],0,FLOATS,33)==0
        write(p,op,0,VEC)
        write(p,op,0,VEC)
        assert p.call('GetAvailableTextureMem')==0
        assert p.log[1:]==[[(op,(0,VEC))],('direct',op,(0,FLOATS,33)),
                           [(op,(0,VEC))],('direct',27,())]
        assert counters(p)==(3,1,6)
        for field,val in [(0x30,0),(0x34,1)]:
            p=make('1')
            p.open()
            p.put(CACHE+field,val)
            write(p,op,0,VEC)
            assert p.log[1:]==[('direct',op,(0,FLOATS+1,2))]
            assert counters(p)==(0,0,0)
    print('PASS long direct writes invalidate prior mirrors, cache-disabled and recording paths')


def failure_replay(make):
    for hr,rc in [(LOST,0),(0,BAD)]:
        p=make('1')
        p.geometry()
        p.failures={3:(hr,rc)}
        assert p.call('SetRenderState',7,1)==0
        write(p,117,1,VEC)
        write(p,117,1,VEC)
        write(p,132,1,VEC)
        assert p.call('DrawIndexedPrimitive',*DRAW)==0
        assert p.call('GetAvailableTextureMem')==0
        assert p.magics==[PACKET9]
        assert p.multi_results==[(4,4,132,hr,rc)],p.multi_results
        assert p.log[1:]==[[(80,(7,1)),(117,(1,VEC)),(132,(1,VEC))],('direct',27,())]
        assert u32(p,CACHE+0x30)==0
        assert p.call('SetRenderState',7,1)==0
        assert p.log[-1]==('direct',80,(7,1)) and p.magics==[PACKET9]
    print('PASS ARM12 failure after duplicate disables queue and does not replay a draw')


def clock_replay(make):
    from test_pair import STOP, x
    for mode in ('0','1'):
        p=make(mode)
        p.open()
        clock=STOP+768
        p.put(p.sym['__imp__QueryPerformanceCounter@4'],clock)
        p.put(p.sym['_sampling12'],1)
        p.uc.mem_write(clock,b'\xb8\x01\x00\x00\x00\xc2\x04\x00')
        read=[]
        def sample(u,addr,size,ctx):
            sp=u.reg_read(x.UC_X86_REG_ESP)
            dest=u32(p,sp+4)
            t=(len(read)//3)*200+1+(0,3,23)[len(read)%3]
            read.append(t)
            p.uc.mem_write(dest,struct.pack('<Q',t))
        p.uc.hook_add(UC_HOOK_CODE,sample,begin=clock,end=clock)
        for i in range(512):
            assert p.call('SetRenderState',7,i&1)==0
            assert p.call('GetAvailableTextureMem')==0
        count,calls,raw,tick,peak=struct.unpack('<IIQQQ',p.uc.mem_read(p.sym['_s12'],32))
        assert calls==512 and count>0 and len(read)==count*3
        assert (raw,tick,peak)==(count*20,count*3,20)
        assert [x for x in p.log[1:] if isinstance(x,list)]==[[(80,(7,i&1))] for i in range(512)]
    print('PASS timer mock inside actual 32-bit dispatch with 1024 flushes and both ARM12 modes')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('host',type=Path)
    parser.add_argument('build',type=Path)
    parser.add_argument('--control',type=Path,help='Optional World11 dx-build directory')
    parser.add_argument('--control-host',type=Path,help='Optional World11 tuned host')
    args=parser.parse_args()
    if args.control_host and not args.control:
        parser.error('--control-host also requires --control')
    base=Path(os.environ.get('MADEIRA_BASE','/tmp/Madeira.base'))
    with ExitStack() as context, base.open('rb') as old, args.host.open('rb') as new, \
            mmap.mmap(old.fileno(),0,access=mmap.ACCESS_READ) as a, \
            mmap.mmap(new.fileno(),0,access=mmap.ACCESS_READ) as b:
        previous=b
        if args.control_host:
            oldhost=context.enter_context(args.control_host.open('rb'))
            previous=context.enter_context(mmap.mmap(oldhost.fileno(),0,access=mmap.ACCESS_READ))
        print('Baseline guest:', 'external' if args.control else 'current, disabled',
              'receiver:', 'external' if args.control_host else 'current')
        def make(mode):
            import gc
            gc.collect()
            build=(args.control or args.build) if mode=='control' else args.build
            p=Pair(build,Machine(a,previous if mode=='control' else b))
            p.options[ARM12]='0' if mode=='control' else mode
            return p
        receiver(Machine(a,b))
        combinations(make)
        epochs_and_stream(make)
        bypass(make)
        failure_replay(make)
        differential(make)
        count_replay(make)
        clock_replay(make)


if __name__=='__main__':
    main()
