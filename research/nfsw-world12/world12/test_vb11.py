#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Run the i386 VB thunks and linked ARM64 Stream8 receiver in Unicorn.

Usage: python3 test_vb11.py Madeira.tuned dx-build
Pass --baseline-only to check the mock and disabled path against the old PE.
As in test_pair.py, DXMT and Wine external endpoints are mocked. Counts below
are dispatcher crossings for synthetic workloads only, not hardware timings.
"""
import argparse
from collections import Counter
import mmap
import os
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
from test_pair import (Pair, Machine, x, DEV, EXTRA, CACHE, VB, VH, IB, IH,
                       OFF, STRIDE, FIRST, STREAM, IDATA, SCRATCH, ELEMENTS,
                       REBASED, HANDLE, LOST, PACKET8, CAP)

SIZE = 768 * 1024
LOCK, UNLOCK = 275, 276
LOCK_THUNK = '_d3d9shim_VertexBuffer9_Lock@20'
UNLOCK_THUNK = '_d3d9shim_VertexBuffer9_Unlock@4'
OTHER, OTHER_H = DEV + 0x8000, VH + 17
# Use disjoint, fully mapped mirrors so writes at both ends are safe.
BASE, ALT, OUT = 0x800000, 0x900000, DEV + 0x9000
MIRRORS = {VH: BASE, OTHER_H: ALT}
OBJECTS = {VB: VH, OTHER: OTHER_H}
INVALID = 0x8876086c
FLAGS = (0, 0x1000, 0x2000)
QUERY = ('direct', 27, ())
START = OFF + STRIDE * FIRST
VERTICES = 6 * STRIDE


class VertexPair(Pair):
    def get(self, address):
        return struct.unpack('<I', self.uc.mem_read(address, 4))[0]

    def dispatch(self, u, address, size, data):
        sp = u.reg_read(x.UC_X86_REG_ESP)
        transport, op, ptr = struct.unpack('<QII', u.mem_read(sp + 4, 16))
        assert transport == HANDLE
        if op not in (LOCK, UNLOCK):
            return super().dispatch(u, address, size, data)
        handle = struct.unpack('<Q', u.mem_read(ptr, 8))[0]
        assert handle in MIRRORS, hex(handle)
        hr, rc = self.fail_next.pop(op, (0, 0))
        if op == LOCK:
            offset, length, _, flags = struct.unpack('<4I', u.mem_read(ptr + 8, 16))
            self.log.append((LOCK, handle, offset, length, flags))
            assert hr or rc or (offset < SIZE and length <= SIZE - offset)
            success = not rc and hr < 0x80000000
            self.put(ptr + 16, MIRRORS[handle] + offset if success else 0)
            self.put(ptr + 24, hr)
            self.physical[handle] += int(success)
        else:
            assert self.physical[handle] > 0, ('unpaired unlock', self.log[-5:])
            self.log.append((UNLOCK, handle))
            self.put(ptr + 8, hr)
            if not rc and hr < 0x80000000:
                self.physical[handle] -= 1
        u.reg_write(x.UC_X86_REG_EAX, rc)

    def start(self, enabled=True, stream=True, baseline=False):
        self.fail_next = {}
        self.physical = Counter()
        self.open()
        self.run('_nf8_open', (int(stream),), caller_cleanup=True)
        if not baseline:
            self.run('_nf11_open', (int(enabled),), caller_cleanup=True)
        else:
            assert not enabled
        # Exact World10/11 i386 layout, like Pair.stream plus real VB ownership.
        self.put(DEV + 192, VB)
        self.put(DEV + 256, OFF)
        self.put(DEV + 320, STRIDE)
        self.put(DEV + 384, IB)
        self.put(DEV + 388, 256)
        self.put(DEV + 392, 1)
        self.put(DEV + 400, 1)
        self.put(DEV + 408, 0x40)
        self.put(EXTRA + 100, 1)
        self.put(STREAM, 2)
        self.put(STREAM + 16, 7)
        self.put(STREAM + 20, STRIDE)
        for obj, kind, handle, length, mirror, fmt in (
                (VB, 8, VH, SIZE, 0, 0), (OTHER, 8, OTHER_H, SIZE, 0, 0),
                (IB, 9, IH, 64, IDATA, 101)):
            self.put(obj + 4, 1)
            self.put(obj + 8, 1)
            self.put(obj + 12, kind)
            self.uc.mem_write(obj + 24, struct.pack('<Q', handle))
            self.put(obj + 32, DEV)
            self.put(obj + 40, DEV)
            # No VB base, dirty indication or active lock until real Lock succeeds.
            self.uc.mem_write(obj + 440, struct.pack('<6I', length, mirror, fmt,
                                                    0, int(obj == IB), 0))
        self.uc.mem_write(IDATA + 2, struct.pack('<6H', *ELEMENTS))
        for base in MIRRORS.values():
            self.uc.mem_map(base, SIZE)
        assert self.call('SetRenderState', 7, 1) == 0
        assert self.call('GetAvailableTextureMem') == 0
        assert self.log[1:] == [[(80, (7, 1))], QUERY], self.log
        assert self.get(self.sym['_q6'] + 48 + CAP + 40 + 8) == self.get(0x18)
        self.log[1:] = []
        self.magics.clear()
        return self

    def raw(self):
        return [v for v in self.log if isinstance(v, tuple) and v[0] in (LOCK, UNLOCK)]

    def lock(self, offset=START, length=VERTICES, flags=0, obj=VB, hr=0):
        self.put(OUT, 0xbad0bad0)
        got = self.run(LOCK_THUNK, (obj, offset, length, OUT, flags))
        assert got == hr, (hex(got), hex(hr), self.log[-4:])
        if not hr:
            assert self.get(OUT) == MIRRORS[OBJECTS[obj]] + offset, self.log[-4:]
        return self.get(OUT)

    def unlock(self, obj=VB, hr=0):
        got = self.run(UNLOCK_THUNK, (obj,))
        assert got == hr, (hex(got), hex(hr), self.log[-4:])

    def flush(self):
        assert self.run('_nf11_flush', (), caller_cleanup=True) == 0
        assert not any(self.physical.values()), self.log[-4:]

    def draw(self, indexed, image):
        detach = (123, (0, 0, 0, 0))
        restore = (123, (VH, 0, OFF, STRIDE))
        if indexed:
            assert self.call('DrawIndexedPrimitive', 4, 0xfffffffc, 11, 4, 1, 2) == 0
            draw = (107, (4, 0, 4, 2, SCRATCH, 101, BASE + START, STRIDE))
            expected = [detach, draw, (127, (IH,)), restore]
            assert struct.unpack('<6H', self.uc.mem_read(SCRATCH, 12)) == REBASED
            assert struct.unpack('<6H', self.uc.mem_read(IDATA + 2, 12)) == ELEMENTS
        else:
            assert self.call('DrawPrimitive', 4, FIRST, 2) == 0
            draw = (106, (4, 2, BASE + START, STRIDE))
            expected = [detach, draw, restore]
        assert self.magics[-1] == PACKET8 and self.stream_replies[-1] == (0, 1)
        assert self.log[-1] == expected, self.log[-3:]
        # Compare the bytes addressed by the actual ARM64 UP parameter block.
        ptr = self.log[-1][1][1][-2]
        assert self.uc.mem_read(ptr, len(image)) == image
        assert self.get(STREAM + 8) == 0 and self.get(DEV + 192) == VB
        assert self.get(DEV + 384) == IB


def replay(p, enabled, n=96):
    calls = []
    for i in range(n):
        flags = FLAGS[i % 3]
        # Partial, overlapping, unaligned ranges plus changed starting addresses.
        delta = i % 13
        offset, length = START - delta, VERTICES + delta
        pointer = p.lock(offset, length, flags)
        assert p.get(VB + 444) == BASE and p.get(VB + 460) == 1
        image = struct.pack('<I', 0xabcdef00 + i) * (VERTICES // 4)
        p.uc.mem_write(pointer + delta, image)
        p.unlock()
        assert p.get(VB + 456) == 1 and p.get(VB + 460) == 0
        if not enabled or i == 0:
            calls.append((LOCK, VH, offset, length, flags))
        if not enabled:
            calls.append((UNLOCK, VH))
        assert p.raw() == calls, (i, p.raw()[-4:])
        p.draw(i & 1, image)
        assert p.raw() == calls and p.physical[VH] == int(enabled)
    assert p.call('GetAvailableTextureMem') == 0
    if enabled:
        calls.append((UNLOCK, VH))
    assert p.log[-1] == QUERY
    if enabled:
        assert p.log[-2] == (UNLOCK, VH)
    assert p.raw() == calls and not any(p.physical.values())
    packets = [row for row in p.log[1:] if isinstance(row, list)]
    assert len(packets) == len(p.magics) == len(p.stream_replies) == n
    return packets, len(calls)


def barriers(pair):
    for flags in FLAGS:
        p = pair()
        p.lock(flags=flags)
        p.unlock()
        first = (LOCK, VH, START, VERTICES, flags)
        assert p.raw() == [first], p.log
        p.flush()
        p.flush()
        assert p.raw() == [first, (UNLOCK, VH)]
        p.lock(SIZE - 4, 4, flags)
        p.unlock()
        assert p.raw()[-1] == (LOCK, VH, SIZE - 4, 4, flags)
        p.flush()
        assert len(p.raw()) == 4
    p = pair()
    p.lock()
    p.unlock()
    p.lock(obj=OTHER)
    assert p.raw() == [(LOCK, VH, START, VERTICES, 0), (UNLOCK, VH),
                       (LOCK, OTHER_H, START, VERTICES, 0)], p.log
    p.unlock(OTHER)
    p.flush()
    assert p.raw()[-1] == (UNLOCK, OTHER_H)
    # A non-UP draw can use the bound VB. It must see a physical unlock,
    # including when a queued state turns that draw into a Batch6 packet.
    for state in (False, True):
        p = pair()
        p.lock()
        p.unlock()
        p.put(STREAM + 20, 0)  # unknown vertex width, forces ordinary draw
        if state:
            assert p.call('SetRenderState', 7, 0) == 0
        args = (4, FIRST, 2)
        assert p.call('DrawPrimitive', *args) == 0
        expected = [(80, (7, 0)), (104, args)] if state else ('direct', 104, args)
        assert p.log[1:] == [(LOCK, VH, START, VERTICES, 0), (UNLOCK, VH), expected], p.log
        assert p.physical[VH] == 0
    # Nesting with two real locks must not collapse their unlock calls.
    p = pair()
    p.lock()
    p.lock(0, 32)
    assert p.physical[VH] == p.get(VB + 460) == 2
    p.unlock()
    p.unlock()
    assert p.raw() == [(LOCK, VH, START, VERTICES, 0), (LOCK, VH, 0, 32, 0),
                       (UNLOCK, VH), (UNLOCK, VH)], p.log
    assert p.get(VB + 460) == p.physical[VH] == 0
    p.flush()


def exclusions(pair):
    first = (LOCK, VH, START, VERTICES, 0)
    last = (UNLOCK, VH)
    for address, value in ((DEV + 404, 1), (STREAM + 4, 1), (CACHE + 0x34, 1),
                           (VB + 440, SIZE - 4), (VB + 444, ALT), (0x18, 0x71000)):
        p = pair()
        p.put(address, value)
        p.lock()
        p.unlock()
        assert p.raw() == [first, last], (hex(address), p.log)
        assert p.physical[VH] == 0
    p = pair()
    p.lock()
    p.unlock()
    p.put(0x18, 0x71000)  # thread changed with an unlock still pending
    p.lock()
    p.unlock()
    assert p.raw() == [first, last, first, last], p.log
    for flags in (0x10, 0x800, 0x3000, 0x4000, 0x8000, 0x80000000):
        p = pair()
        p.lock()
        p.unlock()
        p.lock(flags=flags)
        p.unlock()
        assert p.raw() == [first, last, (LOCK, VH, START, VERTICES, flags), last], p.log
    for offset, length in ((SIZE, 4), (SIZE - 1, 2), (1, 0xffffffff), (0xfffffffe, 8)):
        p = pair()
        p.lock()
        p.unlock()
        p.fail_next[LOCK] = (INVALID, 0)
        p.lock(offset, length, hr=INVALID)
        assert p.raw() == [first, last, (LOCK, VH, offset, length, 0)], p.log
        assert not p.fail_next and not p.physical[VH]
    # A fresh physical failure cannot establish a reusable pointer.
    for hr, rc, returned in ((LOST, 0, LOST), (0, 1, 0x80004005)):
        p = pair()
        p.fail_next[LOCK] = (hr, rc)
        p.lock(hr=returned)
        assert not p.get(VB + 444) and not p.get(VB + 460)
        p.lock()
        p.unlock()
        p.flush()
        assert p.raw() == [first, first, last], p.log
    p = pair()
    assert p.run(LOCK_THUNK, (VB, START, VERTICES, 0, 0)) == INVALID
    assert not p.raw()


def closing_and_errors(pair):
    first = (LOCK, VH, START, VERTICES, 0)
    last = (UNLOCK, VH)
    p = pair()
    p.lock()
    p.unlock()
    p.run('_nf6_close', (DEV,), caller_cleanup=True)
    p.flush()
    assert p.raw() == [first, last]
    for failure in [(LOST, 0), (0, 1)]:
        p = pair()
        p.lock()
        p.unlock()
        p.fail_next[UNLOCK] = failure
        assert p.run('_nf11_flush', (), caller_cleanup=True) == 1
        assert p.run('_nf11_flush', (), caller_cleanup=True) == 0
        assert p.raw() == [first, last] and not p.fail_next
        p.lock()
        p.unlock()
        assert p.raw() == [first, last, first, last], p.log
    for step in (1, 2, 3):
        p = pair()
        p.lock()
        p.unlock()
        p.failures = {step: (LOST, 0)}
        args = (4, FIRST, 2)
        assert p.call('DrawPrimitive', *args) == (0 if step == 1 else LOST)
        p.flush()
        assert p.raw() == [first, last]
        if step == 1:
            assert p.log[-2:] == [last, ('direct', 104, args)], p.log
        else:
            assert p.log[-1] == last and len(p.magics) == 1, p.log
    print('PASS VB11 close, native Unlock transport and HRESULT errors, no replay, '
          'failed Stream8 detach/draw/restore with pending physical Unlock')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('linked', type=Path)
    parser.add_argument('build', type=Path)
    parser.add_argument('--baseline-only', action='store_true')
    args = parser.parse_args()
    base = Path(os.environ.get('MADEIRA_BASE', '/tmp/Madeira.base'))
    with base.open('rb') as old, args.linked.open('rb') as new, \
            mmap.mmap(old.fileno(), 0, access=mmap.ACCESS_READ) as a, \
            mmap.mmap(new.fileno(), 0, access=mmap.ACCESS_READ) as b:
        def make(enabled=True):
            return VertexPair(args.build, Machine(a, b)).start(enabled, baseline=args.baseline_only)
        original, direct = replay(make(False), False)
        if args.baseline_only:
            print('PASS control:', len(original), 'Stream8 packets,', direct, 'native VB calls')
            return
        optimized, merged = replay(make(), True)
        assert original == optimized
        print('PASS i386/ARM64: %d equal Stream8 UP packets, native VB calls %d -> %d '
              '(synthetic dispatcher counts only)' % (len(original), direct, merged))
        barriers(make)
        exclusions(make)
        closing_and_errors(make)
        print('PASS VB11: explicit and direct barriers, flags, offset boundaries, changed VB, '
              'nesting, owner, recording, multithreading, wrong size and failed locks')


if __name__ == '__main__':
    main()
