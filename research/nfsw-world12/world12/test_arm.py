#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Run the linked Nightly 225 receiver in Unicorn 2.1.4, without iOS or a GPU.

Set MADEIRA_BASE to the original executable (default /tmp/Madeira.base).
Run python3 test_arm.py /path/to/linked/Madeira. Only the original external
function calls are mocked. No ARM instructions are compiled by this test.
"""
import argparse
import mmap
import os
from pathlib import Path
import re
import struct
import sys

from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM, UC_HOOK_CODE
from unicorn import UC_PROT_EXEC, UC_PROT_READ, UC_PROT_WRITE
from unicorn import arm64_const as arm

sys.dont_write_bytecode = True
from link_native import layout, symbols

if not __debug__:
    raise RuntimeError('Assertions must be enabled')

# Endpoint and wire constants are checked independently of host.c.
SLOT = 0x3cef5c0
MASK36 = (1 << 36) - 1
API, QUERY = 0xf49329770a2bc97b, 0x36514e4644423031
ACK, PACKET, SEAL = 0x36414e4644423031, 0x36504e4644423031, 0x36444f4e
QUERY8, ACK8, PACKET8, STREAM8 = 0x38514e4644423031, 0x38414e4644423031, 0x38504e4644423031, 0x80000008
QUERY9, ACK9, PACKET9 = 0x39514e4644423031, 0x39414e4644423031, 0x39504e4644423031
BAD, E_FAIL, CAP = 0xc000000d, 0x80004005, 16384
WINDOW, ARG = 0x7200000000, 0x72a0300000
STACK, STOP = 0x6100020000, 0x6100040000
DEVICE = 0x76543210fede0100
OUT = struct.Struct('<6I')
INIT = struct.Struct('<QQ4I')
ROOT = Path(__file__).resolve().parent
X = [getattr(arm, 'UC_ARM64_REG_X%d' % n) for n in range(31)]
RX, RW = UC_PROT_READ | UC_PROT_EXEC, UC_PROT_READ | UC_PROT_WRITE


def operations():
    """Compare every declared packet record with the existing D3D9 ABI."""
    wire = (ROOT / 'wire.h').read_text()
    abi = (ROOT / 'd3d9shim/d3d9shim_ops.h').read_text()
    ops = {}
    for name, op, size, ret, kind in re.findall(
            r'X\((\w+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+)\)', wire):
        tag = 'Device9Ex_' + name
        assert re.search(r'D3D9OP_' + tag + r'\s*=\s*' + op + r'\b', abi)
        assert f'sizeof(struct d3d9_{tag}_params) == {size},' in abi
        assert f'offsetof(struct d3d9_{tag}_params, ret) == {ret},' in abi
        assert int(op) not in ops
        ops[int(op)] = (('__d3d9_' + tag).encode(), int(size), int(ret), int(kind))
    assert set(ops) == {80, 88, 90, 92, 104, 105, 110, 115, 117, 123, 127, 130, 132}
    return ops


OPS = operations()
# UP methods may only be reached through the validated final Stream8 record.
METHODS = {**OPS, 106: (b'__d3d9_Device9Ex_DrawPrimitiveUP',32,24,1),
           107: (b'__d3d9_Device9Ex_DrawIndexedPrimitiveUP',48,40,1)}
for op in (106,107):
    abi = (ROOT / 'd3d9shim/d3d9shim_ops.h').read_text()
    symbol, size, ret, _ = METHODS[op]
    tag = symbol.decode().split('__d3d9_')[1]
    assert re.search(r'D3D9OP_' + tag + r'\s*=\s*' + str(op) + r'\b', abi)
    assert f'sizeof(struct d3d9_{tag}_params) == {size},' in abi
    assert f'offsetof(struct d3d9_{tag}_params, ret) == {ret},' in abi
# Scalar arguments in D3D9 wire order. Object handles are opaque to the mocks.
ARGS = {
    80: ('II', 7, 1),                  # ZENABLE
    88: ('QI', DEVICE + 0x100, 0),
    90: ('III', 0, 1, 4),             # COLOROP, MODULATE
    92: ('III', 0, 5, 2),             # MAGFILTER, LINEAR
    104: ('III', 4, 0, 2),            # TRIANGLELIST
    105: ('6I', 4, 0, 0, 6, 0, 2),
    110: ('Q', DEVICE + 0x200),
    115: ('Q', DEVICE + 0x300),
    123: ('QIII', DEVICE + 0x400, 0, 0, 32),
    127: ('Q', DEVICE + 0x500),
    130: ('Q', DEVICE + 0x600),
}


class Machine:
    def __init__(self, base, linked):
        original = struct.unpack_from('<324Q', base, SLOT)
        final = struct.unpack_from('<324Q', linked, SLOT)
        assert original[1:] == final[1:] and original[0] != final[0]
        assert original[0] >> 36 == final[0] >> 36
        self.entry = final[0] & MASK36
        cmds, segments, _ = layout(base, 2)
        names = {op: v[0] for op, v in METHODS.items()}
        names[0] = b'__d3d9_init'
        syms = symbols(base, cmds, set(names.values()))
        self.targets = {}
        for op, name in names.items():
            address = original[op] & MASK36
            assert address == syms[name][0] and address not in self.targets
            self.targets[address] = op
        self.uc = uc = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
        _, image, _, offset, end, _ = segments[1]
        assert offset == 0 and image + 0x3b2e250 <= self.entry < image + end
        code = 0x3b2e000
        uc.mem_map(image + code, end - code, RX)
        if self.entry==0x103b2fec0:
            uc.mem_map(0x106e1b000,4096,RW)
        uc.mem_write(image + code, linked[code:end])
        # Only exact branch destinations from the stock table contain RET.
        # All other instructions on these mock pages are undefined.
        for page in {a & ~4095 for a in self.targets}:
            uc.mem_map(page, 4096, RX)
        for a in self.targets:
            uc.mem_write(a, bytes.fromhex('c0035fd6'))
        uc.hook_add(UC_HOOK_CODE, self.external,
                    begin=min(self.targets), end=max(self.targets))
        uc.mem_map(STACK - 0x20000, 0x20000, RW)
        uc.mem_map(STOP, 4096, RX)
        uc.mem_map(ARG - 4096, 0x7000, RW)
        uc.mem_map(WINDOW + 0xfffff000, 0x1000, RW)
        self.runs = 0

    def external(self, uc, address, size, _):
        assert address in self.targets and uc.reg_read(arm.UC_ARM64_REG_SP) % 16 == 0
        op = self.targets[address]
        arg = uc.reg_read(X[0])
        self.calls.append((op, arg))
        if not op:
            assert self.init is not None and arg == ARG
            assert uc.mem_read(arg, INIT.size) == self.initial
            answer, status, rc = self.init
            uc.mem_write(arg + 8, struct.pack('<Q', answer))
            uc.mem_write(arg + 28, struct.pack('<I', status))
        else:
            assert self.init is None
            hr, rc = self.results.get(len(self.calls), (0, 0))
            self.blocks.append(bytes(uc.mem_read(arg, METHODS[op][1])))
            uc.mem_write(arg + METHODS[op][2], struct.pack('<I', hr))
        # A real function is free to destroy caller-saved registers.
        for reg in X[1:18]:
            uc.reg_write(reg, 0xf00d0000 + reg)
        uc.reg_write(X[0], rc)

    def invoke(self, data, arg=ARG, init=None, results=None):
        self.initial, self.init, self.results = bytes(data), init, results or {}
        self.calls = []
        self.blocks = []
        self.runs += 1
        uc = self.uc
        if data:
            uc.mem_write(arg, self.initial)
        uc.reg_write(arm.UC_ARM64_REG_SP, STACK)
        uc.reg_write(X[0], arg)
        uc.reg_write(X[30], STOP)
        for reg in X[18:30]:
            uc.reg_write(reg, 0xabcdef0123000000 + reg)
        uc.emu_start(self.entry, STOP, count=100000)
        assert uc.reg_read(arm.UC_ARM64_REG_PC) == STOP
        assert uc.reg_read(arm.UC_ARM64_REG_SP) == STACK
        assert all(uc.reg_read(r) == 0xabcdef0123000000 + r for r in X[18:30])
        return uc.reg_read(X[0]) & 0xffffffff, uc.mem_read(arg, len(data)) if data else b''


def startup(m, query=QUERY, ack=ACK):
    # Existing callers keep the original ABI. Only a successful query gets ACK.
    normal = [API, query, 1, 4, 324, 0]
    for index, value in [(None, None), (1, 0), (0, API + 1), (2, 2), (3, 8), (4, 323)]:
        fields = normal.copy()
        if index is not None:
            fields[index] = value
        rc, data = m.invoke(INIT.pack(*fields), init=(API, 0, 0))
        fields[1] = ack if index is None else API
        assert rc == 0 and m.calls == [(0, ARG)] and data == INIT.pack(*fields)
    for result in [(API, 3, 0), (API, 0, BAD), (API + 1, 0, 0), (API, 1, BAD)]:
        answer, status, expected = result
        rc, data = m.invoke(INIT.pack(*normal), init=result)
        assert rc == expected and m.calls == [(0, ARG)]
        assert data == INIT.pack(API, answer, 1, 4, 324, status)
    assert m.invoke(b'', arg=0)[0] == BAD and not m.calls


def packet(ops, count=2):
    data = bytearray(struct.pack('<QQII', PACKET, DEVICE, 0, len(ops)) + b'\xcc' * 24)
    calls = []
    for op in ops:
        _, size, ret, kind = OPS[op]
        b = len(data) + 8
        params = bytearray(size)
        struct.pack_into('<Q', params, 0, DEVICE)
        if kind > 1:
            struct.pack_into('<III', params, 8, kind - count, (ARG + b + 24) & 0xffffffff, count)
            params += struct.pack('<4f', 1.25, -2.0, 10.0, 0.0) * count
        else:
            fmt, *values = ARGS[op]
            assert 8 + struct.calcsize('<' + fmt) == ret
            struct.pack_into('<' + fmt, params, 8, *values)
        data += struct.pack('<II', op, len(params) + 8) + params
        calls.append((op, ARG + b))
    struct.pack_into('<I', data, 16, len(data) - 48)
    return data, calls


def dispatch(m, ops, count=2, results=None, magic=PACKET):
    data, calls = packet(ops, count)
    struct.pack_into('<Q', data, 0, magic)
    if magic==PACKET9:
        # Distinguish each indexed draw by its base vertex and index offset.
        for i,(op,ptr) in enumerate(calls):
            if op==105:
                struct.pack_into('<i',data,ptr-ARG+12,-i)
                struct.pack_into('<I',data,ptr-ARG+24,6*i)
    rc, actual = m.invoke(data, results=results)
    done, error, failed, hr, status = len(ops), 0, 0, 0, 0
    for i, (op, addr) in enumerate(calls, 1):
        value, code = (results or {}).get(i, (0, 0))
        struct.pack_into('<I', data, addr - ARG + OPS[op][2], value)
        if value >> 31 or code:
            done, error, failed, hr, status = i, i, op, value, code
            break
    OUT.pack_into(data, 24, done, error, failed, hr, status, SEAL)
    assert rc == 0 and m.calls == calls[:done], (ops, m.calls)
    if magic==PACKET9:
        for (op,ptr),blob in zip(m.calls,m.blocks):
            expected=bytearray(data[ptr-ARG:ptr-ARG+OPS[op][1]])
            struct.pack_into('<I',expected,OPS[op][2],0)  # value before the mock call
            assert expected==blob
    assert actual == data, (ops, OUT.unpack_from(actual, 24), OUT.unpack_from(data, 24))


def rejection(m):
    def bad(ops, offset=None, value=0):
        data, _ = packet(ops)
        if offset is not None:
            struct.pack_into('<I', data, offset, value)
        rc, actual = m.invoke(data)
        data[24:48] = bytes(24)
        assert rc == BAD and not m.calls and actual == data, (ops, offset, value)

    bad([])
    bad([80] * 129)
    bad([104, 80])
    bad([105, 104])
    data, _ = packet([80])
    assert m.invoke(data, arg=ARG + 1)[0] == BAD and not m.calls
    assert m.invoke(data[:48], arg=WINDOW + 0xffffffc0)[0] == BAD and not m.calls
    data[8:16] = bytes(8)
    assert m.invoke(data)[0] == BAD and not m.calls
    for length in (0, 24, 31, 33, 40, CAP + 8, 0xffffffff):
        bad([80], 16, length)
    # A bad last command must prevent dispatch of the valid prefix too.
    for offset, value in [(80, 0), (80, 106), (84, 0), (84, 24), (84, 40),
                          (84, 0xffffffff), (88, 1), (92, 1), (20, 1)]:
        bad([80, 80], offset, value)
    for op in [117, 132]:
        for offset, value in [(64, OPS[op][3] - 1), (68, 0), (68, (ARG + 84) & 0xffffffff),
                              (72, 0), (72, 33), (72, 1), (52, 48)]:
            bad([op], offset, value)



# Independent Stream8 fixture. These 32-bit vertex and index addresses are
# intentionally unmapped here. DXMT consumes them via its guest window, so
# no ARM64 transport instruction should dereference them.
STREAM = struct.Struct('<QQQ10I')
VB, IB = DEVICE + 0x810, DEVICE + 0x910
DATA, INDEX = 0x83000000, 0x92000000
assert STREAM.size == 64


def stream_packet(prefix=(), fmt=0, topology=4, primitives=2, vertices=None,
                  offset=96, stride=32, data=DATA, index=INDEX):
    raw, calls = packet(prefix)
    if vertices is None:
        vertices = 4 if fmt else (0, primitives, primitives*2, primitives+1,
                                  primitives*3, primitives+2)[topology]
    record = STREAM.pack(DEVICE, VB, IB if fmt else 0, offset, stride, topology,
                         primitives, data, vertices, index if fmt else 0, fmt, E_FAIL, 0)
    raw += struct.pack('<II', STREAM8, 8 + STREAM.size) + record
    struct.pack_into('<QQII', raw, 0, PACKET8, DEVICE, len(raw)-48, len(prefix)+1)
    return raw, calls


def verify_stream(m, prefix=(), results=None, expected=(0, 0, 1),
                  detach_failed=False, **kwargs):
    # Results are indexed from 1 at the detach call, not at the packet head.
    raw, calls = stream_packet(prefix=prefix, **kwargs)
    n = len(calls)
    changes = {i+n: pair for i, pair in (results or {}).items()}
    rc, returned = m.invoke(raw, results=changes)
    dev, vb, ib, off, stride, top, count, data, vertices, idx, fmt, _, _ = \
        STREAM.unpack_from(raw, len(raw)-STREAM.size)
    expected_calls = [(123, struct.pack('<QQ4I', dev, 0, 0, 0, 0, E_FAIL))]
    if not detach_failed:
        if ib:
            expected_calls.append((107, struct.pack('<Q10I', dev, top, 0, vertices,
                                    count, idx, fmt, data, stride, E_FAIL, 0)))
            expected_calls.append((127, struct.pack('<QQII', dev, ib, E_FAIL, 0)))
        else:
            expected_calls.append((106, struct.pack('<Q6I', dev, top, count,
                                    data, stride, E_FAIL, 0)))
    expected_calls.append((123, struct.pack('<QQ4I', dev, vb, 0, off, stride, E_FAIL)))
    assert rc == 0 and m.calls[:n] == calls
    assert [op for op, _ in m.calls[n:]] == [op for op, _ in expected_calls]
    assert m.blocks[n:] == [blob for _, blob in expected_calls], m.blocks[n:]
    hr, code, status = expected
    struct.pack_into('<II', raw, len(raw)-8, hr, status)
    if hr >> 31 or code:
        OUT.pack_into(raw, 24, n+1, n+1, STREAM8, hr, code, SEAL)
    else:
        OUT.pack_into(raw, 24, n+1, 0, 0, 0, 0, SEAL)
    assert raw == returned, (expected, OUT.unpack_from(returned, 24), returned[-8:])


def reject_stream(m):
    def reject(raw):
        rc, actual = m.invoke(raw)
        raw[24:48] = bytes(24)
        assert rc == BAD and not m.calls and actual == raw, (raw[-72:], m.calls)

    # Last record is mandatory for a Stream8 packet. It must not be a
    # stand-alone UP call, nor can a legacy packet contain a Stream8 record.
    for prefix in ([], [80], [117, 123], [104], [105]):
        legacy, _ = packet(prefix)
        struct.pack_into('<Q', legacy, 0, PACKET8)
        reject(legacy)
    for prefix in ((80,104), (105,), [80]*128):
        reject(stream_packet(prefix)[0])
    raw, _ = stream_packet([80])
    struct.pack_into('<Q', raw, 0, PACKET)
    reject(raw)
    for tail in (packet([80])[0][48:], stream_packet()[0][48:]):
        raw, _ = stream_packet([80])
        raw += tail
        struct.pack_into('<II', raw, 16, len(raw)-48, 3)
        reject(raw)

    # Corrupt each input in a valid packet with a state prefix. Check that
    # no external method, including the valid prefix, was called.
    common = [(-8,'I',[106,107,105]), (-4,'I',[32,64,80,0xffffffff]),
              (0,'Q',[0,DEVICE+1]), (8,'Q',[0]),
              (24,'I',[2,768*1024-4,0xfffffffc]), (28,'I',[0,3,6,260]),
              (32,'I',[0,6]), (36,'I',[0,5462,16385,0xffffffff]),
              (40,'I',[0,65535,0xfffffff0]), (44,'I',[0,2049,16385,0xffffffff])]
    for fmt in (0,101,102):
        cases = common + ([(16,'Q',[0]),(48,'I',[0,65532,0xfffffff8,INDEX+1]),
                           (52,'I',[0,100,103])] if fmt else
                          [(16,'Q',[IB]),(44,'I',[5,7]),(48,'I',[INDEX]),(52,'I',[101])])
        for pos, ty, values in cases:
            for value in values:
                raw, _ = stream_packet([80,117], fmt=fmt)
                struct.pack_into('<'+ty, raw, len(raw)-STREAM.size+pos, value)
                reject(raw)


def stream_suite(m):
    startup(m, QUERY8, ACK8)
    for fmt in (0,101,102):
        for topology in range(1,6):
            verify_stream(m, topology=topology, fmt=fmt)
            verify_stream(m, [80,88,117,123,127], topology=topology, fmt=fmt)
        verify_stream(m, [80]*127, fmt=fmt)
        verify_stream(m, fmt=fmt, topology=1, primitives=16384, stride=4,
                      vertices=16384, data=0xffff0000, index=0xffff0000, offset=704*1024)
        verify_stream(m, fmt=fmt, topology=1, primitives=1, stride=256,
                      vertices=1, data=65536, index=65536, offset=0)

    # Errors in a prior command prevent all draw and temporary bind calls.
    for code, hr in [(0,0x88760868),(BAD,0)]:
        raw, calls = stream_packet([80, 92, 123], fmt=102)
        rc, actual = m.invoke(raw, results={2:(hr,code)})
        assert rc == 0 and m.calls == calls[:2]
        struct.pack_into('<I', raw, calls[1][1]-ARG+20, hr)
        OUT.pack_into(raw, 24, 2, 2, 92, hr, code, SEAL)
        assert actual == raw

    # A failed detach still restores VB, and neither a failed draw nor
    # a failed IB restore suppresses the other cleanup operations.
    lost, invalid, other = 0x88760868, 0x8876086c, 0x8876017c
    for fmt in (0,101,102):
        def run(results, expected, failed=False):
            verify_stream(m, [80], results, expected, failed, fmt=fmt)
        vb_restore = 4 if fmt else 3
        run({2:(1,0)}, (1,0,1))
        run({1:(1,0),vb_restore:(1,0)}, (0,0,1))
        for failure, hr, code in [((lost,0),lost,0), ((0,BAD),E_FAIL,BAD)]:
            run({1:failure}, (hr,code,2), True)
            run({2:failure}, (hr,code,1))
            run({vb_restore:failure}, (hr,code,3))
            run({1:(invalid,0),2:failure}, (hr,code,3), True)
            run({2:(invalid,0),vb_restore:failure}, (hr,code,3))
            if fmt:
                run({3:failure}, (hr,code,3))
                run({2:(invalid,0),3:failure}, (hr,code,3))
                run({2:(invalid,0),3:(other,0),4:failure}, (hr,code,3))
    reject_stream(m)
    verify_stream(m, [80], fmt=101)


def draw_suite(m):
    """Run Draw9 packets on the same host, then verify both old protocols."""
    startup(m, QUERY9, ACK9)
    abi=(ROOT / 'd3d9shim/d3d9shim_ops.h').read_text()
    for key, offset in [('primitive_type', 8), ('vertex_count',20), ('primitive_count',28)]:
        assert f'offsetof(struct d3d9_Device9Ex_DrawIndexedPrimitive_params, {key}) == {offset},' in abi

    def run(ops, count=2, results=None):
        dispatch(m, ops, count=count, results=results, magic=PACKET9)

    def reject(raw, arg=ARG):
        struct.pack_into('<Q',raw,0,PACKET9)
        rc,actual=m.invoke(raw,arg=arg)
        raw[24:48]=bytes(24)
        assert rc==BAD and not m.calls and actual==raw

    states=[op for op in OPS if OPS[op][3]!=1]
    for n in range(1,9):
        run([105]*n)
        run(states + [105,117,127,132]*n + states[::-1])
        run([80]*(128-n) + [105]*n)
    run([117]*29+[105]*8+[80]*7, count=32)  # 16 KiB, exactly
    seq=[80,105,117,105,127,105,105,132,88]
    for i in range(1,len(seq)+1):
        # A nonnegative HRESULT must not abort the current packet. A failed
        # call stops the first time, with its index and error visible.
        for result in ((1,0),(E_FAIL,0),(0,BAD),(0x88760868,BAD)):
            run(seq,results={i:result})
    for ops in ([],states,[105]*9,[80,105]*9,[105]*8+[80]*121,
                [104],[104,105],[105,104],[80,105,104,105]):
        reject(packet(ops)[0])
    for fmt in (0,101,102):
        reject(stream_packet([105],fmt=fmt)[0])
    for where in (1,3,5):
        ops=[80,105,117,105,88,105]
        for offset,values in ((-8,[0,104,106,107,STREAM8]),
                              (-4,[0,8,24,32,40,47,49,56,0xffffffff]),
                              (0,[0,1]),(8,[0,1,2,3,5,6,0xffffffff]),
                              (20,[0]),(28,[0])):
            for value in values:
                raw,calls=packet(ops)
                struct.pack_into('<I',raw,calls[where][1]-ARG+offset,value)
                reject(raw)
    # Put the last byte against an unmapped guest page. A receiver must
    # reject short DIP records before it touches the missing count fields.
    for size in (32,40):
        for declared in (size,48):
            raw,_=packet([105,105])
            del raw[-(48-size):]
            struct.pack_into('<I',raw,16,len(raw)-48)
            struct.pack_into('<I',raw,len(raw)-size+4,declared)
            reject(raw,ARG+0x6000-len(raw))
    run([105,80,105])
    dispatch(m,[117,105])
    verify_stream(m,[88],fmt=102)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('linked', type=Path)
    args = parser.parse_args()
    base = Path(os.environ.get('MADEIRA_BASE', '/tmp/Madeira.base'))
    with base.open('rb') as old, args.linked.open('rb') as new, \
            mmap.mmap(old.fileno(), 0, access=mmap.ACCESS_READ) as a, \
            mmap.mmap(new.fileno(), 0, access=mmap.ACCESS_READ) as b:
        m = Machine(a, b)
    startup(m)
    for op in OPS:
        dispatch(m, [op])
        dispatch(m, [80, op], results={2: (E_FAIL, 0)})
    states = [op for op in OPS if OPS[op][3] != 1]
    dispatch(m, states + [104], count=1)
    dispatch(m, states[::-1] + [105], count=32)
    dispatch(m, [80] * 127 + [105])
    dispatch(m, [117] * 30 + [80] * 2, count=32)  # 16 KiB, exactly
    dispatch(m, [80, 92, 105], results={1: (1, 0), 2: (E_FAIL, 0)})
    dispatch(m, [80, 92, 105], results={2: (0, BAD)})
    dispatch(m, [80, 92, 105], results={1: (E_FAIL, BAD)})
    rejection(m)
    dispatch(m, [88, 104])  # clean success after malformed packets
    legacy_runs = m.runs
    stream_suite(m)
    after_stream=m.runs
    draw_suite(m)
    print(f'PASS linked ARM64 receiver at {m.entry:#x}: {legacy_runs} legacy, {after_stream-legacy_runs} Stream8, '
          f'{m.runs-after_stream} Draw9 suite runs, {len(METHODS)} methods, '
          'init/fallback, order, limits, atomic validation, HRESULT/NTSTATUS and counters')


if __name__ == '__main__':
    main()
