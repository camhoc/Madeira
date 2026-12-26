#!/usr/bin/env python3
"""Check the Stream8 offline link against the original app and LLVM's dyld reader.

Usage: python3 test_link_native.py INPUT_MACHO [LINKED_MACHO]
Either argument refers to an executable before any re-signing.
"""
import argparse
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile
import link_native as ln


def check(ok, msg):
    if not ok:
        raise AssertionError(msg)


def refusal(fn, *args):
    try:
        fn(*args)
    except ValueError:
        return
    raise AssertionError('bad input accepted by '+fn.__name__)


def external_rebases(path, addresses):
    tool = Path(shutil.which(ln.compiler()) or ln.compiler()).resolve().with_name('llvm-objdump')
    if not tool.exists():
        tool = shutil.which('llvm-objdump')
    if not tool:
        raise RuntimeError('llvm-objdump is required for independent dyld verification')
    wanted = {f'0x{x:X}'.encode():x for x in addresses}
    rows = {}
    # Use the actual dyld chain, not a byte search. Stream to bound peak memory.
    with subprocess.Popen([str(tool), '--macho', '--dyld-info', str(path)],
                          stdout=subprocess.PIPE) as proc:
        for line in proc.stdout:
            if not line.startswith(b'__DATA_CONST __const '):
                continue
            fields = line.split()
            if len(fields) >= 6 and fields[2] in wanted:
                check(fields[4] == b'rebase', 'LLVM did not see a rebase')
                rows[wanted[fields[2]]] = int(fields[-1], 16)
        check(proc.wait() == 0, 'llvm-objdump failed')
    check(rows.keys() == set(addresses), 'missing dyld slots')
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input', type=Path)
    parser.add_argument('output', type=Path, nargs='?')
    args = parser.parse_args()
    base = args.input.read_bytes()
    check(ln.digest(base) == ln.BASE_SHA, 'unexpected input')
    obj = ln.compile_receiver(ln.ROOT/'host.c')
    linked = ln.link(base, obj, verbose=False)
    if args.output:
        check(ln.digest(args.output.read_bytes()) == ln.digest(linked), 'second static link differs')
    code, entry, calls = ln.parse_object(obj)
    text = 0x3b2e250
    table = 0x3cef5c0
    va = 0x100000000
    check(entry == 0 and len(code) <= 7600, 'unexpected receiver layout')
    check(len(linked) == len(base), 'size mismatch')
    orig, new = memoryview(base), memoryview(linked)
    check(orig[:text] == new[:text] and orig[text+len(code):table] == new[text+len(code):table]
          and orig[table+8:] == new[table+8:], 'changed unrelated data')
    check(struct.unpack_from('<Q', base, table)[0] == 0x00100001025a8850, 'old slot 0')
    check(struct.unpack_from('<Q', linked, table)[0] == 0x0010000103b2e250, 'new slot 0')
    print('All bytes except receiver and slot 0 unchanged. Rebase next preserved.')

    # Independently derive each destination from the original indexed WoW64 table.
    # This catches a wrong C function name, slot, displacement or branch type.
    ids = {b'__d3d9_init':0, b'__d3d9_Device9Ex_DrawPrimitiveUP':106,
           b'__d3d9_Device9Ex_DrawIndexedPrimitiveUP':107}
    wire = (ln.ROOT/'wire.h').read_text()
    for name, op in re.findall(r'X\(\s*(\w+),\s*(\d+),', wire):
        ids[b'__d3d9_Device9Ex_'+name.encode()] = int(op)
    check(set(calls.values()) == set(ids) and len(ids) == 16, 'missing methods')
    for pos, name in calls.items():
        expected = struct.unpack_from('<Q', base, table+ids[name]*8)[0] & ((1<<36)-1)
        ins, = struct.unpack_from('<I', linked, text+pos)
        old, = struct.unpack_from('<I', code, pos)
        check(ins & 0xfc000000 == old, 'branch type changed')
        delta = (ins & 0x03ffffff)*4
        if delta >= 0x8000000:
            delta -= 0x10000000
        for slide in (0, 0x378000, 0x25000000):
            check(va+slide+text+pos+delta == expected+slide, name.decode())
    print('Decoded all',len(calls),'branches against',len(ids),'indexed functions at three image slides.')

    checked = [va+table+k*8 for k in (0,1,80,105,106,107,117,123,127,322,323)]
    old = external_rebases(args.input, checked)
    with tempfile.TemporaryDirectory() as td:
        path = args.output or Path(td)/'Madeira'
        if not args.output:
            path.write_bytes(linked)
        new = external_rebases(path, checked)
    check(old[checked[0]] == 0x1025a8850, 'LLVM old receiver')
    old[checked[0]] = va+text
    check(old == new, 'LLVM dyld target mismatch')
    print('llvm-objdump verified the new dyld target and ten other table entries.')

    # Reject an altered base, malformed object and unsupported linker inputs.
    refusal(ln.link, linked, obj)
    refusal(ln.parse_object, obj[:64])
    section = ln.layout(obj, 1)[2][0]
    off, reloc = section[4], section[6]
    pos = struct.unpack_from('<I', obj, reloc)[0]
    for where, value in ((4, 7), (reloc+7, 0x3d), (reloc, 0xfe), (off+pos, 1)):
        corrupt = bytearray(obj)
        corrupt[where] = value
        refusal(ln.parse_object, corrupt)
    refusal(ln.parse_object, obj.replace(b'__d3d9_init', b'__other_xyz'))
    print('Seven negative tests passed. No source IPA modified.')


if __name__ == '__main__':
    main()
