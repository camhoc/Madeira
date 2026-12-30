#!/usr/bin/env python3
"""Offline static link of the Native6 D3D9 receiver into the pinned Madeira 225 build.

Compile our own no-data arm64 translation unit. Use the existing __TEXT alignment
space to avoid moving any section or changing any Mach-O load command. Only the
WoW64 D3D9 init callback is retargeted. Its original implementation stays intact.
This step makes an intermediate for normal IPA signing. It does not sign it.
"""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
BASE_SHA = '45e90ab9113e3af867d71ee62f6c4eda77e0238e9774f63ea188e393f95834c7'
TABLE = b'_dxmt_d3d9_unix_call_wow64_funcs'
INIT = b'__d3d9_init'
ENTRY = b'_nf6_entry'
MASK36 = (1 << 36) - 1
FLAGS = ('-target arm64-apple-ios18.0 -O3 -ffreestanding -fno-stack-protector '
         '-fno-unwind-tables -fno-asynchronous-unwind-tables -fno-jump-tables '
         '-fno-builtin -fno-common -fno-lto -fno-vectorize -fno-slp-vectorize').split()


def digest(d):
    return hashlib.sha256(d).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def get(data, at, fmt):
    size = struct.calcsize('<' + fmt)
    require(0 <= at and at + size <= len(data), 'truncated Mach-O')
    return struct.unpack_from('<' + fmt, data, at)


def layout(d, filetype):
    magic, cpu, sub, ft, count, size, flags, _ = get(d, 0, '8I')
    require((magic, cpu, sub, ft) == (0xfeedfacf, 0x100000c, 0, filetype),
            'expected a thin arm64 Mach-O of the required file type')
    p = 32
    cmds, segments, sections = {}, [], []
    for _ in range(count):
        tag, n = get(d, p, 'II')
        require(n >= 8 and n % 8 == 0 and p+n <= min(len(d), 32+size), 'bad command size')
        if tag == 0x19:   # LC_SEGMENT_64
            name, addr, vs, off, fs, maxp, prot, ns, _ = get(d, p+8, '16s4Q4I')
            require(n == 72+80*ns and off+fs <= len(d), 'bad segment')
            segments.append((name.rstrip(b'\0'), addr, vs, off, fs, prot))
            for j in range(ns):
                name, seg, va, length, loc, align, reloc, nr, attrs = get(d, p+72+80*j, '16s16s2Q5I')
                sections.append((name.rstrip(b'\0'), seg.rstrip(b'\0'), va, length, loc, align, reloc, nr, attrs))
        else:
            cmds[tag] = p+8
        p += n
    require(p == 32+size and 2 in cmds and 0x32 in cmds, 'incomplete Mach-O')
    require(get(d, cmds[0x32], 'II') == (2, 18 << 16), 'requires an iOS 18 build')
    if 0x2c in cmds:
        require(get(d, cmds[0x2c]+8, 'I')[0] == 0, 'requires an unencrypted development build')
    return cmds, segments, sections


def symbols(d, cmds, wanted=None):
    off, n, strings, size = get(d, cmds[2], '4I')
    require(off+16*n <= len(d) and strings+size <= len(d), 'bad symbol table')
    result = {}
    if wanted is not None:
        start, ndef = get(d, cmds[0xb]+8, 'II')  # external definitions
        require(start+ndef <= n, 'bad external symbol range')
        indices = range(start, start+ndef)
    else:
        indices = range(n)
    for i in indices:
        ix, kind, section, _, val = get(d, off+16*i, 'IBBHQ')
        require(ix < size, 'bad string offset')
        end = d.find(b'\0', strings+ix, strings+size)
        require(end >= 0, 'unterminated symbol name')
        name = bytes(d[strings+ix:end])
        if wanted is None:
            result[i] = (name, kind, section, val)
        elif name in wanted:
            require(kind == 0xf and name not in result, 'ambiguous symbol')
            result[name] = (val, section)
    if wanted is not None:
        require(set(result) == wanted, 'missing a native D3D9 export')
    return result


def compiler():
    if os.environ.get('CLANG'):
        return os.environ['CLANG']
    folders = [Path(os.environ['LLVM_BIN'])] if os.environ.get('LLVM_BIN') else []
    folders.extend(p/'llvm'/'bin' for p in (Path(os.getenv('W', '.')), ROOT, Path.cwd()))
    for folder in folders:
        for name in ('clang-22', 'clang'):
            if (folder/name).is_file():
                return str((folder/name).resolve())
    return shutil.which('clang-22') or shutil.which('clang') or 'clang-22'


def compile_receiver(src):
    with tempfile.TemporaryDirectory() as tmp:
        dst = Path(tmp)/'host.o'
        subprocess.run([compiler(), *FLAGS, '-c', str(src), '-o', str(dst)], check=True)
        return dst.read_bytes()


def parse_object(obj):
    cmds, _, sections = layout(obj, 1)
    require(len(sections) == 1, 'receiver must be self-contained code only, without data or literals')
    name, seg, va, n, off, align, rel, nr, attrs = sections[0]
    require((name, seg, va) == (b'__text', b'__TEXT', 0) and attrs & 0x80000000,
            'unexpected receiver section')
    require(0 < n <= 0x1db0 and not n % 4 and off+n <= len(obj) and align <= 4, 'code size/alignment')
    code = bytearray(obj[off:off+n])
    syms = symbols(obj, cmds)
    defined = [(sym, value) for sym, kind, section, value in syms.values() if kind == 15 and section == 1]
    require(len(defined) == 1 and defined[0][0] == ENTRY, 'expected exactly one nf6_entry')
    entry = defined[0][1]
    require(entry < n and entry % 4 == 0, 'invalid entry point')
    calls = {}
    for j in range(nr):
        pos, info = get(obj, rel+8*j, 'II')
        require(info >> 24 == 0x2d, 'only PC-relative ARM64_RELOC_BRANCH26 allowed')
        require(pos % 4 == 0 and pos+4 <= n and pos not in calls, 'invalid branch location')
        name, kind, sec, val = syms[info & 0xffffff]
        require((kind, sec, val) == (1, 0, 0) and
                (name == INIT or name.startswith(b'__d3d9_Device9Ex_')), 'not a D3D9 target: '+repr(name))
        require(get(code, pos, 'I')[0] in (0x14000000, 0x94000000), 'invalid branch or nonzero addend')
        calls[pos] = name
    require(INIT in calls.values() and len(set(calls.values())) >= 2, 'missing init or draw API')
    return code, entry, calls


def check_chain(d, cmds, segs, segindex, slot):
    # Verify a DYLD_CHAINED_PTR_64 rebase on the actual dyld chain of the slot.
    off, length = get(d, cmds[0x80000034], 'II')
    version, start = get(d, off, 'II')
    first = off+start
    require(version == 0 and get(d, first, 'I')[0] == len(segs), 'bad dyld fixups')
    head = first+get(d, first+4+segindex*4, 'I')[0]
    size, page, fmt, vaoff, _, count = get(d, head, 'IHHQIH')
    name, addr, _, fileoff, fs, _ = segs[segindex]
    require(head+size <= off+length <= len(d) and size >= 22+2*count and fmt == 2 and
            page == 16384 and addr-segs[1][1] == vaoff, 'unexpected dyld pointer format')
    idx = (slot-fileoff)//page
    require(0 <= idx < count and slot+8 <= fileoff+fs, 'dispatch table outside segment')
    start = get(d, head+22+2*idx, 'H')[0]
    require(start < page, 'requires single starting offset on dispatch page')
    cursor = fileoff+idx*page+start
    while cursor < slot:
        step = (get(d, cursor, 'Q')[0] >> 51) & 0xfff
        require(step, 'dispatch table is not on fixup chain')
        cursor += 4*step
    require(cursor == slot, 'entry missing from fixup chain')
    value = get(d, slot, 'Q')[0]
    require(value >> 51 == 2 and (value >> 36) & 0x7fff == 0, 'not a simple rebase with next=2')
    return value


def link(base, obj, verbose=True):
    require(digest(base) == BASE_SHA, 'unexpected Madeira executable, requires Nightly 225 OG')
    code, entry, calls = parse_object(obj)
    cmds, segs, secs = layout(base, 2)
    require(segs[1][0] == b'__TEXT' and segs[1][3] == 0 and segs[1][5] == 5 and
            segs[2][0] == b'__DATA_CONST', 'unexpected segment layout')
    _, image, _, _, end, _ = segs[1]
    start = max(off+n for _, seg, _, n, off, *_ in secs if seg == b'__TEXT')
    start = (start+15) & ~15
    require(start == 0x3b2e250 and end == 0x3b30000 and start+len(code) <= end and
            not any(base[start:end]), 'requires reserved __TEXT alignment padding')
    syms = symbols(base, cmds, set(calls.values()) | {TABLE})
    table, secno = syms[TABLE]
    sn, sg, va, n, off = secs[secno-1][:5]
    require((sn, sg) == (b'__const', b'__DATA_CONST') and va <= table and
            table + 324*8 <= va+n, 'bad WoW64 dispatch table')
    slot = off+table-va
    old = check_chain(base, cmds, segs, 2, slot)
    require(old & MASK36 == syms[INIT][0], 'unexpected original D3D9 initialization target')
    allowed = {get(base, slot+i*8, 'Q')[0] & MASK36 for i in range(324)}
    load = image+start
    new = load+entry
    require(new < 1<<36, 'rebase overflow')
    for pos, symbol in sorted(calls.items()):
        target, secno = syms[symbol]
        require(secno == 1 and target in allowed, 'call outside stock D3D9 dispatch table')
        delta = target-(load+pos)
        require(delta % 4 == 0 and -(1 << 27) <= delta < (1 << 27), 'arm64 branch out of range')
        insn = get(code, pos, 'I')[0]
        struct.pack_into('<I', code, pos, insn | ((delta >> 2) & 0x3ffffff))
    result = bytearray(base)
    result[start:start+len(code)] = code
    struct.pack_into('<Q', result, slot, (old & ~MASK36) | new)

    # Re-read the final chain and independently decode every resolved call.
    actual = check_chain(result, *layout(result, 2)[:2], 2, slot)
    require((actual ^ old) & ~MASK36 == 0 and actual & MASK36 == new, 'invalid linked entry')
    for pos, symbol in calls.items():
        branch = get(result, start+pos, 'I')[0]
        units = (branch & 0x1ffffff)-(branch & 0x2000000)
        require(load+pos+4*units == syms[symbol][0], 'bad linked call')
    a, b = memoryview(base), memoryview(result)
    require(len(a) == len(b) and a[:start] == b[:start] and a[start+len(code):slot] == b[start+len(code):slot]
            and a[slot+8:] == b[slot+8:], 'unexpected changes outside code and slot 0')
    if verbose:
        print('Original Madeira SHA256', BASE_SHA)
        print(f'__TEXT file offset {start:#x}, {len(code)}/{end-start} bytes, receiver SHA256 {digest(code)}')
        print(f'WoW64 D3D9 slot 0 at {table:#x}: {old & MASK36:#x} -> {new:#x}, rebase chain verified')
        print('Verified ARM64 BRANCH26 relocations:', len(calls))
        for name in sorted(set(calls.values())):
            print(f'  {syms[name][0]:#x} {name.decode()}')
        print('Linked Madeira SHA256', digest(result))
        print('Intermediate requires normal signing before installation.')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    require(not args.output.exists() and not args.output.is_symlink(), 'choose a new output file')
    result = link(args.input.read_bytes(), compile_receiver(ROOT/'host.c'))
    with args.output.open('xb') as f:
        f.write(result)
    args.output.chmod(args.input.stat().st_mode & 0o777)


if __name__ == '__main__':
    main()
