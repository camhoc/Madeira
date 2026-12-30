#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Summarize World12 frame windows only. No raw session details printed."""
import argparse
from pathlib import Path
from read10 import pairs
from read11 import load,summarize

def analyze(stream,last=0):
    data=[]
    probes=[]
    shadow=[]
    pending=None
    flags={}
    for line in stream:
        if '[nfsw-fex12] app=nfsw.exe ' in line:
            flags['FEX12']=pairs(line).get('cached_l1')
        elif line.startswith('[nfsw-arm12] negotiated='):
            flags['ARM12']=pairs(line).get('negotiated')
        elif line.startswith('[nfsw-10] '):
            data=[]; probes=[]; shadow=[]; pending=None
        elif line.startswith('[nfsw-arm12] frames='):
            d=pairs(line)
            if all(k in d for k in ('frames','checks','hits','vectors','errors')) and d['frames'] and d['checks']>=d['hits']:
                shadow.append(d)
        elif line.startswith('[nfsw-dispatch12] '):
            pending=pairs(line)
        elif line.startswith('[nfsw-frame] native start'):
            pending=None
        elif line.startswith('[nfsw-frame] native n='):
            v=load([line])[0]
            if v:
                data+=v
                ok=(pending and all(k in pending for k in ('n','calls','samples','rawUs','clockUs','peakUs'))
                    and pending['n']==v[0]['n'] and 0<pending['samples']<=pending['calls'])
                probes.append(pending if ok else None)
            pending=None
    print(' '.join('%s=%s'%item for item in flags.items()) or 'No World12 startup markers in log')
    if not data:
        print('No completed D3D9 frame windows.')
        return
    print(('{n} frames, {fps:.2f} FPS, mean {ms:.2f} ms, {within:.2f}% within 16.67 ms, '
           '{slow:.2f}% over 20 ms, {long:.2f}% over 33.33 ms, {hitches} over 50 ms. '
           '{fast}/{windows} windows averaged at least 60 FPS.').format(**summarize(data[-last:])))
    p=[r for r in probes[-last:] if r]
    if p:
        def total(k):return sum(r[k] for r in p)
        # Uniform sampling probability, one pooled mean. Do not equate time
        # inside dispatch to overhead or potential time saved.
        net=max(0,total('rawUs')-total('clockUs'))
        print('Packet calls sampled %d/%d over %d frames. Estimated %.2f ms/frame inside dispatch, '
              'including native work, scheduling and waits. Largest sampled call %.2f ms.' %
              (total('samples'),total('calls'),total('n'),
               net*total('calls')/total('samples')/total('n')/1000,max(r['peakUs'] for r in p)/1000))
    if shadow:
        s=shadow[-last:]
        frames=sum(i['frames'] for i in s)
        print('Separate ARM12 windows over %d frames. %.1f shader checks/frame, '
              '%.1f duplicates/frame, peak cumulative queue errors %d.'%
              (frames,sum(i['checks'] for i in s)/frames,sum(i['hits'] for i in s)/frames,
               max(i['errors'] for i in s)))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('logs',nargs='+',type=Path)
    parser.add_argument('--last',type=int,default=0,help='Last N windows. Default all, including menus.')
    args=parser.parse_args()
    if args.last<0:parser.error('expected a nonnegative window count')
    for no,path in enumerate(args.logs,1):
        print('Run',no)
        with path.open(encoding='utf-8-sig',errors='replace') as stream:
            analyze(stream,args.last)
