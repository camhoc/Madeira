#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Game selection, atomic publication, nonzero stream guards and register delivery."""
from test_pair import *
from tex10 import TAG
import argparse
from collections import Counter
import os

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('host',type=Path)
    parser.add_argument('build',type=Path)
    parser.add_argument('--control',type=Path)
    opts=parser.parse_args()
    with open(os.environ['MADEIRA_BASE'],'rb') as base,opts.host.open('rb') as final:
        a=mmap.mmap(base.fileno(),0,access=mmap.ACCESS_READ)
        b=mmap.mmap(final.fileno(),0,access=mmap.ACCESS_READ)
    def pair(path=opts.build): return Pair(path,Machine(a,b))
    for app,match in [('nfsw.exe',True),('Z:\\foo\\NFSW.EXE',True),('SBRW.Launcher.exe',False),('othernfsw.exe',False)]:
        for i in range(4):
            p=pair()
            p.exe=app
            p.options={'MADEIRA_NFSW_CPU10':str(i&1),'MADEIRA_NFSW_TEX10':str(i>>1)}
            p.open()
            assert struct.unpack('<I',p.uc.mem_read(p.sym['_nf10_cpu'],4))[0]==(i&1 if match else 0)
            assert struct.unpack('<Q',p.host.uc.mem_read(TAG,8))[0]==(WINDOW>>32 if (match and i&2) else 0)
    print('PASS 16 game/launcher/other and CPU+texture option combinations, i386 PE to ARM64')
    for idx in range(1,16):
        for on in (False,True):
            p=pair()
            p.options['MADEIRA_NFSW_CPU10']=str(int(on))
            p.geometry()
            p.put(DEV+192+idx*4,VB)
            assert p.call('DrawIndexedPrimitive',*DRAW)==0
            assert p.log[1:]==[('direct',105,DRAW)]
    print('PASS all 15 secondary vertex stream guards, both CPU modes')
    def playback(p,mode):
        if mode is not None:p.options['MADEIRA_NFSW_CPU10']=str(int(mode))
        p.geometry()
        if mode is not None:assert struct.unpack('<I',p.uc.mem_read(p.sym['_nf10_cpu'],4))[0]==int(mode)
        ca=Counter()
        def trace(u,a,size,_):
            ca['steps']+=1
            if a==STOP+32:ca['enter']+=1
            if a==STOP+48:ca['leave']+=1
            if size>2 and u.mem_read(a,1)[0]==240:ca['locked']+=1
        p.uc.hook_add(UC_HOOK_CODE,trace)
        p.put(p.sym['_d3d9shim_hash']+4*(VH&16383),VB)
        p.put(p.sym['_d3d9shim_hash']+4*(IH&16383),IB)
        p.put(p.sym['_d3d9shim_table_ready'],2)
        for idx in range(8):
            assert p.call('SetStreamSource',0,VB,4*idx,STRIDE)==0
            assert p.call('SetIndices',IB)==0
            assert p.call('SetRenderState',7,idx&1)==0
            p.uc.mem_write(FLOATS,bytes([idx])*256)
            assert p.call('SetVertexShaderConstantF',0,FLOATS,16)==0
            assert p.call('DrawIndexedPrimitive',*DRAW)==0
        assert ca['enter']==ca['leave'] and ca['enter']>=8
        assert len(p.log)==2 and len([1 for op,_ in p.log[1] if op==105])==8
        return p.log,ca
    old,baseline=playback(pair(opts.control),None) if opts.control else playback(pair(),False)
    alt,off=playback(pair(),False)
    trace,now=playback(pair(),True)
    print('Synthetic i386 sequence x8. Baseline, off, CPU10:',baseline,off,now)
    assert old==alt==trace
    assert off['enter']==now['enter']==baseline['enter'] and off['locked']-now['locked']>=now['enter']
    assert now['steps']<baseline['steps']
    print('PASS identical order and parameters, same critical sections, fewer locked operations')
if __name__=='__main__':main()
