#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Summarize anonymous numeric frame and VB counters from a single Madeira run per file."""
import argparse
from collections import Counter
import re
from pathlib import Path
from read10 import pairs

def load(lines):
    frames, vb = [], []
    fex = {}
    for line in lines:
        if '[nfsw-fex11] app=nfsw.exe ' in line:
            fex = pairs(line)
        elif line.startswith('[nfsw-10] '):
            frames.clear()
            vb.clear()
        elif line.startswith('[nfsw-frame] native n='):
            row = pairs(line)
            if all(key in row for key in ('n','within60','meanUs','over20','over33','over50','p95Ms')):
                if 0 < row['n'] <= 120 and 0 <= row['within60'] <= row['n'] and row['meanUs']:
                    frames.append(row)
        elif line.startswith('[nfsw-vb11] frames='):
            row = pairs(line)
            if row.get('frames') and row.get('saved') == row.get('reused',-1)*2 and row['reused'] <= row.get('locks',-1):
                vb.append(row)
    return frames, vb, fex

def summarize(rows):
    n = sum(r['n'] for r in rows)
    us = sum(r['n']*r['meanUs'] for r in rows)
    return dict(n=n, fps=n*1e6/us, ms=us/1000/n,
                within=sum(r['within60'] for r in rows)*100/n,
                long=sum(r['over33'] for r in rows)*100/n,
                slow=sum(r['over20'] for r in rows)*100/n,
                hitches=sum(r['over50'] for r in rows),
                fast=sum(r['meanUs']*60<=1000000 for r in rows),
                stable=sum(r['within60']==r['n'] for r in rows),
                windows=len(rows))

def report(stream, last):
    frames, vb, fex = load(stream)
    if fex:
        print('FEX11 hot=%s telemetry_off=%s disk=%s' %
              tuple(fex.get(k,'?') for k in ('hot','telemetry_off','disk')))
    if frames:
        print(('{n} frames. {fps:.2f} FPS, mean {ms:.2f} ms, {within:.2f}% within 16.67 ms, '
               '{slow:.2f}% over 20 ms, {long:.2f}% over 33.33 ms, {hitches} over 50 ms.\n'
               '{fast}/{windows} windows averaged at least 60 FPS. '
               'In {stable}/{windows} windows every frame met the deadline.').format(**summarize(frames[-last:])))
    else:
        print('No completed D3D9 frame windows.')
    if vb:
        total = Counter()
        for row in vb[-last:]:
            total.update(row)
        # VB reports are on their own 120-frame boundary. Never join them to frame windows by index.
        print('VB11, independent sample of %d frames. Reused %d of %d locks. '
              '%.1f crossings avoided per frame. Peak cumulative errors %d.' % (
            total['frames'], total['reused'], total['locks'], total['saved']/total['frames'],
            max(row.get('errors',0) for row in vb)))
if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('logs',nargs='+',type=Path)
    p.add_argument('--last',type=int,default=0,help='Last N windows. Default is all windows, including menus.')
    args = p.parse_args()
    if args.last < 0:
        p.error('--last must be nonnegative')
    for no, path in enumerate(args.logs,1):
        print('Run',no)
        with path.open(encoding='utf-8-sig',errors='replace') as lines:
            report(lines,args.last)
