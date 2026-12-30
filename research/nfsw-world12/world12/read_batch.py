#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Summarize D3D9, Stream8 and Draw9 windows without exposing raw log lines or user data."""
import argparse
from pathlib import Path
import re
from collections import Counter

def analyze(path):
    frame=Counter()
    cache=Counter()
    gpu=Counter()
    batches=Counter()
    stream8=Counter()
    draw9=Counter()
    peak9=0
    locks=Counter()
    kinds=set()
    status=[]
    notes=[]
    with path.open(encoding='utf-8-sig',errors='replace') as f:
        for line in f:
            if '[gpu-perf]' in line:
                m=re.search(r'(\d+) frames in (\d+) ms .*?GPU busy (\d+) ms',line)
                if m:
                    gpu.update(dict(zip(('frames','ms','busy'),map(int,m.groups()))))
                continue
            if '[nfsw-' not in line: continue
            line=line[line.index('[nfsw-'):]
            vals={k:int(v) for k,v in re.findall(r'\b(\w+)=(\d+)\b',line)}
            if line.startswith('[nfsw-frame] native n=') and 'meanUs' in vals:
                n=vals['n']
                frame.update(n=n,us=n*vals['meanUs'],within60=vals.get('within60',0),
                             over33=vals.get('over33',0),over50=vals.get('over50',0))
            elif line.startswith('[nfsw-batch] frames='):
                batches.update(vals)
                if not vals.get('enabled',0): notes.append('inactive')
            elif line.startswith('[nfsw-batch] host='):
                status.append((vals.get('host'),vals.get('enabled')))
            elif line.startswith('[nfsw-batch] disabled'): notes.append('error')
            elif line.startswith('[nfsw-batch] thread changed'): notes.append('thread changed')
            elif line.startswith('[nfsw-stream8] frames='):
                stream8.update(vals)
                if vals.get('errors'):notes.append('stream error reported')
            elif line.startswith('[nfsw-draw9] frames='):
                draw9.update(vals)
                peak9=max(peak9,vals.get('peak',0))
                if vals.get('errors'):notes.append('Draw9 error reported')
                if not vals.get('enabled'):notes.append('Draw9 off')
            elif line.startswith('[nfsw-lock]'): locks.update(vals)
            elif line.startswith('[nfsw-cache]'): cache.update(vals)
            else:
                m=re.match(r'\[nfsw-native(\d+)\] create',line)
                if m: kinds.add(m[1])
    print('Native',','.join(sorted(kinds)) or '?')
    n=frame['n']
    if n and frame['us']:
        print(f"{n} frames over {frame['us']/1e6:.2f} s, {n*1e6/frame['us']:.2f} FPS, "
              f"{frame['us']/n/1000:.3f} ms/frame, {frame['within60']*100/n:.1f}% within 60 FPS budget, "
              f"{frame['over33']*100/n:.1f}% > 33.33 ms")
    else: print('No completed native frame windows')
    if gpu['frames'] and gpu['ms']:
        print(f"GPU busy {100*gpu['busy']/gpu['ms']:.1f}%, {gpu['busy']/gpu['frames']:.2f} ms/frame")
    if locks and cache['frames']:
        print(f"Texture LockRect {locks['textureUs']/cache['frames']/1000:.3f} ms/frame "
              f"({cache['frames']} frames in cache windows)")
    if status: print('Batch (host, enabled)', status)
    if batches['frames']:
        saved=batches['saved']
        actual=batches['direct']+batches['packets']
        total=batches['direct']+batches['ops']
        print(f"{batches['frames']} frames, {actual/batches['frames']:.1f} dispatcher calls/frame, "
              f"{saved/batches['frames']:.1f} avoided/frame ({100*saved/max(total,1):.1f}% of counted calls)")
        if batches['errors']: notes.append('batch error reported')
    if stream8['frames']:
        n=stream8['frames']
        base=batches['direct']+batches['packets']+stream8['avoided']
        print(f"Stream8: {n} frames, {stream8['merged']/n:.1f} combined draws/frame, "
              f"{stream8['avoided']/n:.1f} extra crossings avoided/frame "
              f"({100*stream8['avoided']/max(1,base):.1f}% vs estimated count without Stream8 merges)")
    if draw9['frames']:
        n=draw9['frames']
        print(f"Draw9: {n} frames, {draw9['candidates']/n:.1f} checked per frame, "
              f"{draw9['grouped']/n:.1f} eligible draws/frame, "
              f"{draw9['packets']/n:.1f} grouped packets/frame, "
              f"{draw9['grouped']/max(1,draw9['packets']):.2f} draws per group, peak {peak9}")
        print('Fallback counts', [(k,draw9[k]) for k in ('topology','state','binding','buffer','range')])
    if notes: print('Check these windows:', ', '.join(sorted(set(notes))))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('logs',nargs='+',type=Path)
    for path in p.parse_args().logs: analyze(path)
