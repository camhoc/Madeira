#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Summarize only timing counters. Does not export raw lines or arguments."""
from pathlib import Path
import argparse, re
from collections import Counter

def pairs(line):
    return {k:int(v) for k,v in re.findall(r'\b(\w+)=(\d+)\b',line)}
def report(lines):
    state={}
    totals=Counter()
    pending=None
    bad=0
    peak=0
    for line in lines:
        if line.startswith('[nfsw-10] '):
            state=pairs(line)
            totals.clear()
            bad=0;peak=0;pending=None
        elif line.startswith('[nfsw-timing10] '):
            if pending is not None:bad+=1
            pending=pairs(line)
        elif line.startswith('[nfsw-frame] native n='):
            d=pairs(line)
            n=d['n']
            totals.update(frames=n,us=d['meanUs']*n,ok=d['within60'],long=d['over33'],hitches=d['over50'])
            if pending is None:
                if state:bad+=1
                continue
            t=pending;pending=None
            if (t['n']!=n or t['over33']!=d['over33'] or not 0<=t['over33Lock']<=min(t['over33'],t['lockFrames'])
                    or t['lockFrames']>n):
                bad+=1;continue
            totals.update(n=n,locked=t['lockFrames'],both=t['over33Lock'],matchedlong=t['over33'],
                          lockMs=t['lockMs'],residual=t['restUs']*n)
            peak=max(peak,t['lockMaxUs'])
    if pending is not None:bad+=1
    if state:
        print('CPU10 %d, TEX10 %d, protocol %d'%(state['cpu'],state['textures'],state['host']))
    n=totals['frames']
    if not n or not totals['us']:
        print('No completed D3D9 frame windows');return
    print('%d frames, %.2f FPS, %.2f ms/frame, %.1f%% within 16.67 ms, %.2f%% over 33.33 ms, %d over 50 ms'%
        (n,n*1e6/totals['us'],totals['us']/1000/n,100*totals['ok']/n,100*totals['long']/n,totals['hitches']))
    n=totals['n']
    if n:
        print('Matched %d frames. %d with >=1 ms inside texture LockRect. %d of %d long frames also had >=1 ms in LockRect.'%
            (n,totals['locked'],totals['both'],totals['matchedlong']))
        print('LockRect %.2f ms/frame (max %.2f ms), remaining wall interval %.2f ms/frame.'%
            (totals['lockMs']/n,peak/1000,totals['residual']/1000/n))
    if bad:print('Unmatched or inconsistent windows:',bad)
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('logs',nargs='+',type=Path)
    for i,f in enumerate(a.parse_args().logs):
        print('Run',i+1)
        with f.open(encoding='utf-8-sig',errors='replace') as lines:
            report(lines)
