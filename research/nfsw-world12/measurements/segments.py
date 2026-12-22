"""Aggregate completed World 12 display-link intervals without printing log lines."""
import argparse
import re
from statistics import median

LINK = re.compile(r'^\[(\d\d:\d\d:\d\d\.\d+)\] \[INFO\] \[promote\] link ran \d+ ticks in ([0-9.]+) s .* game presents \+(\d+)')
MODULE = re.compile(r'^D ([0-9A-Fa-f]+) Load module nfsw\.exe ')
GPU = re.compile(r'^err: +\[gpu-perf\] \S+ (\d+) frames in (\d+) ms .*?GPU busy (\d+) ms')
BATCH = re.compile(r'^\[nfsw-batch\] frames=(\d+) .*?packets=(\d+) .*?draws=(\d+) ')


def report(lines, count, skip):
    marks, tids = [], set()
    for i, line in enumerate(lines):
        if m := LINK.match(line):
            marks.append((i, float(m[2]), int(m[3])))
        if m := MODULE.match(line):
            tids.add(int(m[1], 16))
    if len(tids) != 1 or count <= 0 or skip < 0 or len(marks) <= count + skip:
        raise ValueError('Need a single game thread and enough complete display-link intervals')
    thread = re.compile(r' -%04x:(\d+)/(\d+):[0-9.]+/[0-9.]+:(\d+)' % tids.pop())
    marks = marks[len(marks)-1-skip-count:len(marks)-skip]
    frames = sum(n for _, _, n in marks[1:])
    duration = sum(s for _, s, _ in marks[1:])
    if not frames or any(s != 10 for _, s, _ in marks[1:]):
        raise ValueError('Expected consecutive 10 s reports with game activity')
    p = e = ins = ng = gt = busy = nf = packets = draws = found = samples = 0
    present = []
    for line in lines[marks[0][0]+1:marks[-1][0]]:
        if line.startswith('[xp-t] '):
            samples += 1
            if m := thread.search(line):
                found += 1
                p += int(m[1])
                e += int(m[2])
                ins += int(m[3])
        elif m := GPU.match(line):
            ng += int(m[1])
            gt += int(m[2])
            busy += int(m[3])
        elif m := BATCH.match(line):
            nf += int(m[1])
            packets += int(m[2])
            draws += int(m[3])
        elif line.startswith('[nfsw-frame] native n='):
            present.append(int(re.search(r' presentUs=(\d+)', line)[1]))
    if not (p + e and gt and ng and nf and present):
        raise ValueError('Missing counters')
    print(f'{frames} presents in ~{duration:g} s = {frames/duration:.2f} FPS')
    print(f'Thread found in {found}/{samples} samples. P {p} ms, E {e} ms, P share {p/(p+e):.2%}')
    print(f'Thread CPU {(p+e)/frames:.2f} ms/present, {ins/frames:.1f} million instructions/present')
    print(f'GPU {busy/gt:.1%} busy, {busy/ng:.2f} ms/frame. Median of Present window means {median(present)} us')
    print(f'Batch draws {draws/nf:.1f}/frame, packets {packets/nf:.1f}/frame')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('log', type=argparse.FileType('r', encoding='utf-8', errors='replace'))
    ap.add_argument('--count', type=int, default=10, help='number of display-link intervals')
    ap.add_argument('--skip', type=int, default=0, help='number of trailing intervals to exclude')
    args = ap.parse_args()
    with args.log:
        report(args.log.readlines(), args.count, args.skip)
