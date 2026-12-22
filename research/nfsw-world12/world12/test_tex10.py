#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Test final code in the pinned app. No iPad or GPU timings are simulated."""
import argparse
import itertools
import os
from pathlib import Path
import struct
import sys
import random

import tex10 as t
import test_arm as ta
import test_link_native as tl
from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM, UC_HOOK_CODE
from unicorn import arm64_const as arm

if not __debug__:
    raise RuntimeError('Assertions must be enabled')

MIB=1024**2
COLD=32*MIB
HOT=80*MIB
TAG_PAGE=0x106e1b000
DEV=0x6500004000
OBJ=0x6500000000
GLOB=0x10479c8f8
WIN=0x7200000000
QUERY=0x41514e4644423031
ACK=0x41414e4644423031
OFFSETS=OBJ+0x800
BACK=WIN+0x4020000
X=ta.X
RET=b'\xc0\x03\x5f\xd6'


def read64(u,p):
    return struct.unpack('<Q',u.mem_read(p,8))[0]


def w64(u,p,v):
    u.mem_write(p,struct.pack('<Q',v))


class WithTag(ta.Machine):
    def __init__(self, base, linked):
        super().__init__(base,linked)
        if not any(a<=t.TAG<=b for a,b,_ in self.uc.mem_regions()):
            self.uc.mem_map(TAG_PAGE,4096,ta.RW)


def handshake(base,final):
    m=WithTag(base,final)
    ta.startup(m,QUERY,ACK)
    assert read64(m.uc,t.TAG)==0
    q=ta.INIT.pack(ta.API,QUERY,1,4,324,0)
    ret,data=m.invoke(q,init=(ta.API,0,0))
    assert ret==0 and data==ta.INIT.pack(ta.API,ACK,1,4,324,0)
    assert read64(m.uc,t.TAG)==WIN>>32
    # Address-space reuse or a later failed initialization revokes eligibility.
    for req,rc in ((0,0),(ta.QUERY,0),(ta.QUERY8,0),(ta.QUERY9,0),(QUERY,ta.BAD)):
        m.invoke(q,init=(ta.API,0,0))
        assert read64(m.uc,t.TAG)==WIN>>32
        m.invoke(ta.INIT.pack(ta.API,req,1,4,324,0),init=(ta.API,0,rc))
        assert read64(m.uc,t.TAG)==0
    # An unrelated active guest has a different arena. Its standard startup
    # cannot authorize it or clear our process's existing tag.
    w64(m.uc,t.TAG,0x71)
    m.invoke(ta.INIT.pack(ta.API,ta.QUERY9,1,4,324,0),init=(ta.API,0,0))
    assert read64(m.uc,t.TAG)==0x71
    print('PASS Texture10 handshake, revocation on ordinary same-window init, independent windows, failures')
    # Re-run all packet and legacy handshake cases against the *final* slot.
    original,args=ta.Machine,sys.argv
    try:
        ta.Machine=WithTag
        sys.argv=['test_arm.py',str(FINAL)]
        ta.main()
    finally:
        ta.Machine=original
        sys.argv=args


class Device:
    """Emulate the actual MTLD3D9Texture::noteLevelUploaded, mocking dropMirror
    at its call boundary. The D3D9 constants, masks, exclusive reservations,
    retention fields and instructions executed here are the actual app's."""
    def __init__(self,image,slide):
        self.slide=slide
        self.u=u=Uc(UC_ARCH_ARM64,UC_MODE_ARM)
        for page in [0x10251f000,0x103b2f000]:
            u.mem_map(page+slide,4096,ta.RX)
            u.mem_write(page+slide,image[page-t.BASE:page-t.BASE+4096])
        for page in [TAG_PAGE+slide,(GLOB & ~4095)+slide,DEV,OBJ,ta.STACK-4096]:
            u.mem_map(page,4096,ta.RW)
        u.mem_map(ta.STOP,4096,ta.RX)
        u.mem_write(t.DROP+slide,RET)
        u.hook_add(UC_HOOK_CODE,self.dropped,begin=t.DROP+slide,end=t.DROP+slide)
        u.mem_write(DEV+0x4c8,b'\x01') # device supports BC textures
        self.calls=0

    def dropped(self,u,address,size,data):
        assert u.reg_read(X[0])==OBJ
        self.drops+=1

    def run(self,tag,downloads,size,used,backing=BACK,pool=1,user=0,enabled=1,
            prior=0,mask=3,uploads=1,level=1,empty=False):
        self.drops=0
        self.calls+=1
        u=self.u
        p=self.slide+GLOB
        w64(u,self.slide+t.TAG,tag)
        w64(u,p,used)
        w64(u,p+8,enabled)
        w64(u,p+16,1)  # initialized guard for static smallMirrorRetentionEnabled()
        w64(u,OBJ+0x20,DEV)
        w64(u,OBJ+0x60,backing)
        w64(u,OBJ+0x68,OFFSETS)
        w64(u,OBJ+0x70,OFFSETS+(0 if empty else 16))
        w64(u,OFFSETS+8,size)
        w64(u,OBJ+0x80,user|(mask<<32))
        w64(u,OBJ+0x88,uploads|(mask<<32))
        w64(u,OBJ+0x90,downloads)
        w64(u,OBJ+0x98,prior)
        w64(u,OBJ+0xa0,mask)
        w64(u,OBJ+0xa8,pool)
        u.reg_write(X[0],OBJ)
        u.reg_write(X[1],level)
        u.reg_write(X[30],ta.STOP)
        u.reg_write(arm.UC_ARM64_REG_SP,ta.STACK)
        for reg in X[18:30]:
            u.reg_write(reg,reg+0x1234)
        u.emu_start(t.NOTE+self.slide,ta.STOP,count=256)
        assert u.reg_read(arm.UC_ARM64_REG_PC)==ta.STOP and u.reg_read(arm.UC_ARM64_REG_SP)==ta.STACK
        assert all(u.reg_read(reg)==reg+0x1234 for reg in X[18:30])
        assert read64(u,self.slide+t.TAG)==tag
        used_out=read64(u,p)
        charged=read64(u,OBJ+0x98)
        assert used_out-used==charged-prior and self.drops<=1
        return used_out,charged,self.drops,bytes(u.mem_read(OBJ+0x80,48))


def test_device(before,after,slide):
    stock=Device(before,slide)
    tuned=Device(after,slide)
    # Identical on all cold, ineligible or unselected surfaces, including
    # the original fallback after more than four downloads.
    for d,used,n in itertools.product((0,1,4,5),(0,COLD-21840,COLD,COLD+1,HOT),(0,21840,262144,262145)):
        for tag in (0,0x71):
            assert stock.run(tag,d,n,used)==tuned.run(tag,d,n,used)
        if d==0:
            assert stock.run(0x72,d,n,used)==tuned.run(0x72,d,n,used)
    for args in [dict(user=1),dict(pool=0),dict(pool=2),dict(pool=3),dict(uploads=0),
                 dict(backing=0),dict(backing=0x7100190000),dict(level=33),dict(empty=True),
                 dict(prior=21840),dict(enabled=0)]:
        assert stock.run(0x72,1,21840,COLD,**args)==tuned.run(0x72,1,21840,COLD,**args)
    for d,n in itertools.product((1,2,4,5),(0,1,10920,21840,43680,87376,174720,262144,262145)):
        for used in (0,COLD-n,COLD,COLD+1,HOT-n-1,HOT-n,HOT-n+1,HOT,HOT+1):
            a=stock.run(0x72,d,n,used)
            b=tuned.run(0x72,d,n,used)
            should_retain=0<n<=262144 and used+n<=HOT
            expected=(used+n,n,0) if should_retain else (used,0,int(d<=4))
            assert b[:3]==expected,(d,n,used,b[:3],expected)
            assert a[3][:24]==b[3][:24] and a[3][32:]==b[3][32:]
    # Replay arbitrary sizes through the actual reservation loop; do not
    # release any until exhaustion, check for overcharge on repeated uploads.
    used=COLD
    rng=random.Random(12)
    for i in range(600):
        n=rng.choice([10920,21840,43680,87376,174720,262144])
        new,charged,drop,_=tuned.run(0x72,1,n,used)
        assert new<=HOT and new==used+charged and drop==int(used+n>HOT)
        if charged:
            assert tuned.run(0x72,1,n,new,prior=n)[:3]==(new,n,0)
        used=new
    assert HOT-10920<used<=HOT
    return stock.calls+tuned.calls


def main():
    global FINAL
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('linked',type=Path)
    p.add_argument('final',type=Path)
    a=p.parse_args()
    FINAL=a.final
    base=Path(os.environ.get('MADEIRA_BASE','/tmp/Madeira.base')).read_bytes()
    before=a.linked.read_bytes()
    after=a.final.read_bytes()
    assert t.ln.digest(base)==t.ln.BASE_SHA
    t.verify(before,after)
    assert after[t.ENTRY-t.BASE:t.ENTRY-t.BASE+t.NEW_BYTES]==t.assemble()
    table=t.BASE+t.SLOT
    assert tl.external_rebases(a.final,[table])[table]==t.ENTRY
    handshake(base,after)
    count=sum(test_device(before,after,slide) for slide in (0,0x21c4000,0x825c000))
    print(f'PASS {count} ARM64 noteLevelUploaded trials at three image slides, disabled/foreign equivalence, '
          'resource guards, stock fallback, cold 32 MiB, adaptive 80 MiB cap, saturation, no double charging')


if __name__=='__main__':
    main()
