#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Summarize FEX and frame metrics from one or more local Madeira log files.
Do not reproduce raw lines, paths, command arguments, process IDs, or absolute times.
All time windows from native frame statistics are approximations, not per-frame traces.
"""
from pathlib import Path
import sys, re, argparse
def analyze(path):
    def pairs(s): return {k:int(v,16 if v.startswith('0x') else 10) for k,v in re.findall(r'\b(\w+)=(0x[0-9a-fA-F]+|\d+)\b',s)}
    events=[]; frames=[]; stats=[]; jit={}; settings={}; now=None; start=None; day=0
    loaded=False; pending={}
    for line in path.open(encoding='utf-8-sig',errors='replace'):
        if line.startswith('[xp] '):
            m=re.match(r'\[xp\] (\d+):(\d+):([\d.]+) ',line)
            if not m:continue
            t=day+int(m[1])*3600+int(m[2])*60+float(m[3])
            if now is not None and t<now-43200:day+=86400;t+=86400
            now=t
        elif 'Load module nfsw.exe' in line:
            loaded=True; start=None
            events.clear();frames.clear();stats.clear();jit.clear();settings.clear();settings.update(pending);pending.clear()
        elif '[nfsw-fex7]' in line and 'app=nfsw.exe' in line:
            v=pairs(line)
            if 'fixed_l1' in v:pending=v
            settings.update(v)
        elif line.startswith('[nfsw-frame] native start'):
            if not frames:start=now
        elif line.startswith('[nfsw-frame] native n='):
            v=pairs(line)
            if all(k in v for k in ('n','meanUs','maxUs','within60')):frames.append((now,v))
        elif line.startswith('E ') and ' [gen] alloc#' in line and (loaded or start is not None):
            match=re.search(r'alloc#(\d+)',line)
            if match:events.append((now,int(match[1]),pairs(line),len(frames)))
        elif line.startswith('E ') and ' [fex-stats]' in line:
            v=pairs(line)
            if 'host_bytes_total' in v: stats.append((now,v['host_bytes_total']))
        elif line.startswith('E ') and ' [disk-cache]' in line and now is not None:
            v=pairs(line)
            if 'jit_ms' in v:jit.setdefault(line.split()[1],[]).append((now,v['jit_ms']))
    if settings:
        print('FEX7',*(k+'='+str(settings[k]) for k in ('enabled','fixed_l1','dynamic_l1','first_mib','next_mib') if k in settings))
    else:print('No FEX7 selection record')
    if not frames: print('No completed D3D9 frame windows'); return
    def report(name,fr):
        n=sum(v['n'] for _,v in fr)
        us=sum(v['n']*v['meanUs'] for _,v in fr)
        if n and us:
            print('%s: %d frames, %.2f s, %.2f FPS, %.3f ms/frame, %.1f%% within 16.67 ms, max %.1f ms' % (name,n,us/1e6,n*1e6/us,us/n/1000,sum(v['within60'] for _,v in fr)*100/n,max(v['maxUs'] for _,v in fr)/1000))
    report('All completed windows',frames)
    if start is not None and frames[-1][0] is not None and frames[-1][0]-start>=60:
        report('Final ~60 s',[x for x in frames if x[0] is not None and x[0]>=frames[-1][0]-60])
    if stats:print('Last total host code counter: %.1f MiB' % (stats[-1][1]/1048576))
    for t,gen,ev,pos in events:
        if t is None or start is None:continue
        print('At ~%+.1f s relative to D3D9 start, generation %d' % (t-start,gen),
              ' '.join('%s=%.2f MiB' % (k,ev[k]/1048576) for k in ('size','prev_size','granted_bytes','prev_used_bytes') if k in ev))
        if t<start or pos>=len(frames):continue
        report('First window ending near/after this event',frames[pos:pos+1])
        if jit:
            series=max(jit.values(),key=len)
            prev=[item for item in series if item[0]<t]
            after=[item for item in series if item[0]>t]
            if prev and after and 0<after[0][0]-prev[-1][0]<6 and after[0][1]>=prev[-1][1]:
                print('Nearby cumulative jit_ms delta +%d over ~%.2f s (not a single frame time)' % (after[0][1]-prev[-1][1],after[0][0]-prev[-1][0]))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('logs',nargs='+',type=Path)
    for i,path in enumerate(p.parse_args().logs):
        print('Run',i+1)
        analyze(path)
