#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Test the compiled 32-bit D3D9 guest and linked ARM64 receiver together.

Run with Unicorn 2.1.4 and pefile installed:
python3 test_pair.py /path/to/linked/Madeira /path/to/dx-build
The Wine dispatcher, CRT, operating system and GPU wrappers are simulated.
This checks the two binaries' ABI and behavior, not device performance.
"""
import argparse
from functools import lru_cache
import mmap
import os
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode = True
import pefile
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn import x86_const as x
from test_arm import Machine, API, QUERY9, ACK9, PACKET9, INIT, PACKET, WINDOW, DEVICE, CAP, SEAL
from test_arm import PACKET8, STREAM8

DEV, EXTRA, FLOATS = 0x300000, 0x310000, 0x330000
CACHE = EXTRA + 0x100b0   # Nightly 225 i386 d3d9shim_device_extra.nf_cache
TOP, STOP, DISPATCH = 0x500000, 0x600000, 0x600100
HANDLE = 0x1234fedc5678abba
DRAW = (4, 0, 0, 6, 0, 2)
VEC = struct.pack('<8f', 1.25, -2.0, 10.0, 0.0, 99.0, -0.5, 0.25, 4.0)
VB, IB, VDATA, IDATA = DEV + 0x2000, DEV + 0x3000, DEV + 0x4000, DEV + 0x5000
DECL = DEV + 0x6000
VH, IH = DEVICE + 0x400, DEVICE + 0x500
STREAM, SCRATCH = EXTRA + 104, EXTRA + 176
OFF, STRIDE, FIRST = 48, 24, 7
SLICE = VDATA + OFF + STRIDE * FIRST
ELEMENTS = (13, 11, 14, 12, 11, 13)
REBASED = tuple(v - min(ELEMENTS) for v in ELEMENTS)
LOST = 0x88760868
QUERY12, ACK12, MAGIC12 = 0x43514e4644423031, 0x43414e4644423031, 0x43434e4644423031
OFFSET12, EXT12, FLAG12 = 16640, 10272, 0x40000000
ARM12 = 'MADEIRA_NFSW_ARM12'

METHODS = {27: '<', 65: '<', 80: '<II', 104: '<3I', 105: '<6I', 106: '<4I', 107: '<8I',
           123: '<QIII', 127: '<Q'}


@lru_cache(maxsize=1)
def load_image(build):
    """Use COFF symbols only after checking that the packaged sections match."""
    guest = pefile.PE(str(build / 'd3d9.dll'))
    raw = (build / 'src/d3d9shim/d3d9shim.dll').read_bytes()
    debug = pefile.PE(data=raw)
    base = guest.OPTIONAL_HEADER.ImageBase
    assert guest.FILE_HEADER.Machine == 0x14c and base == debug.OPTIONAL_HEADER.ImageBase
    for a, b in zip(guest.sections, debug.sections):
        assert a.Name == b.Name and a.VirtualAddress == b.VirtualAddress
        assert a.Misc_VirtualSize == b.Misc_VirtualSize and a.get_data() == b.get_data(), a.Name
    assert len(guest.sections) <= len(debug.sections)
    pos = debug.FILE_HEADER.PointerToSymbolTable
    end = pos + 18 * debug.FILE_HEADER.NumberOfSymbols
    symbols = {}
    while pos < end:
        name, offset, section, _, _, aux = struct.unpack_from('<8sIhHBB', raw, pos)
        pos += 18 * (1 + aux)
        if not (1 <= section <= len(guest.sections)):
            continue
        if name[:4] == bytes(4):
            start = end + struct.unpack_from('<I', name, 4)[0]
            name = raw[start:raw.index(b'\0', start)]
        symbols[name.rstrip(b'\0').decode()] = base + guest.sections[section-1].VirtualAddress + offset
    return guest, symbols


class Pair:
    def __init__(self, build, host):
        image, self.sym = load_image(build)
        self.host = host
        self.exe = r'C:\Games\nfsw.exe'
        self.options = {}
        # Legacy suites have an explicit opt-out. Tests of the default set
        # options[ARM12] to the empty string, as for an absent variable.
        self.options[ARM12] = '0'
        self.arm12 = False
        self.log = []
        self.draw_hr = 0
        self.failures = {}
        self.stream_replies = []
        self.magics = []
        self.multi_results = []
        self.uc = u = Uc(UC_ARCH_X86, UC_MODE_32)
        base = image.OPTIONAL_HEADER.ImageBase
        u.mem_map(base, image.OPTIONAL_HEADER.SizeOfImage)
        u.mem_write(base, image.get_memory_mapped_image())
        u.mem_map(0, 4096)  # FS:[0x18], synthetic single thread
        self.put(0x18, 0x70000)
        u.mem_map(DEV, 0x40000)
        u.mem_map(TOP - 0x10000, 0x10000)
        u.mem_map(STOP, 4096)
        self.put(DEV + 12, 1)
        u.mem_write(DEV + 24, struct.pack('<Q', DEVICE))
        self.put(DEV + 0x1ac, EXTRA)
        self.put(CACHE + 0x30, 1)  # enabled
        self.put(CACHE + 0x38, 1)  # epoch
        self.put(self.sym['___wine_unix_call_dispatcher'], DISPATCH)
        u.mem_write(self.sym['___wine_unixlib_handle'], struct.pack('<Q', HANDLE))
        self.put(self.sym['_arena_chunks'], 1)  # already initialized
        for offset, name in enumerate(('Initialize', 'Enter', 'Leave'), start=1):
            self.put(self.sym['__imp__' + name + 'CriticalSection@4'], STOP + offset*16)
            u.mem_write(STOP + offset*16, b'\xc2\x04\x00')
        self.put(self.sym['__imp____wine_dbg_output'], STOP + 64)
        u.mem_write(STOP + 64, b'\xc3')
        # Skip optional per-thread profiling on direct device calls.
        self.put(self.sym['__imp__TlsAlloc@0'], STOP + 80)
        u.mem_write(STOP + 80, b'\xb8\xff\xff\xff\xff\xc3')
        self.put(self.sym['__imp__GetCurrentThreadId@0'], STOP + 96)
        u.mem_write(STOP + 96, b'\xb8\x01\x00\x00\x00\xc3')
        for where, method in ((STOP+112, 'GetModuleFileNameW'), (STOP+128, 'GetEnvironmentVariableA')):
            self.put(self.sym['__imp__'+method+'@12'], where)
            u.mem_write(where, b'\xc2\x0c\x00')
            u.hook_add(UC_HOOK_CODE,self.environment,begin=where,end=where)
        u.mem_write(DISPATCH, b'\xc2\x10\x00')
        u.hook_add(UC_HOOK_CODE, self.dispatch, begin=DISPATCH, end=DISPATCH)
        for name in ('___wine_init_unix_call@0', '_snprintf', '_memset', '_memcpy',
                     '_d3d9shim_log_once'):
            addr = self.sym[name]
            u.hook_add(UC_HOOK_CODE, self.crt, begin=addr, end=addr)
        q = self.sym['_q6'] & ~4095
        host.uc.mem_map(WINDOW + q, CAP + 16384)

    def put(self, address, value):
        self.uc.mem_write(address, struct.pack('<I', value))

    def environment(self,u,address,size,_):
        a,b,c=struct.unpack('<3I',u.mem_read(u.reg_read(x.UC_X86_REG_ESP)+4,12))
        if address==STOP+112:
            assert not a and c>len(self.exe)
            u.mem_write(b,(self.exe+'\0').encode('utf-16le'))
            u.reg_write(x.UC_X86_REG_EAX,len(self.exe))
        else:
            key=bytes(u.mem_read(a,64)).split(b'\0')[0].decode()
            val=self.options.get(key,'0' if key==ARM12 else '')
            assert len(val)<c
            u.mem_write(b,(val+'\0').encode())
            u.reg_write(x.UC_X86_REG_EAX,len(val))

    def crt(self, u, address, size, _):
        sp = u.reg_read(x.UC_X86_REG_ESP)
        result = 0
        if address == self.sym['_memset']:
            result, value, count = struct.unpack('<3I', u.mem_read(sp + 4, 12))
            u.mem_write(result, bytes([value & 255]) * count)
        if address == self.sym['_memcpy']:
            result, src, count = struct.unpack('<3I', u.mem_read(sp + 4, 12))
            u.mem_write(result, bytes(u.mem_read(src, count)))
        u.reg_write(x.UC_X86_REG_EAX, result)
        u.reg_write(x.UC_X86_REG_ESP, sp + 4)
        u.reg_write(x.UC_X86_REG_EIP, struct.unpack('<I', u.mem_read(sp, 4))[0])

    def dispatch(self, u, address, size, _):
        sp = u.reg_read(x.UC_X86_REG_ESP)
        handle, op, ptr = struct.unpack('<QII', u.mem_read(sp + 4, 16))
        assert handle == HANDLE
        if op:
            # Independent direct calls on opt-out or after a failure.
            length = 8 + struct.calcsize(METHODS[op])
            assert struct.unpack('<Q', u.mem_read(ptr, 8))[0] == DEVICE
            args = struct.unpack(METHODS[op], u.mem_read(ptr + 8, length - 8))
            self.log.append(('direct', op, args))
            self.put(ptr + length, 0)
            u.reg_write(x.UC_X86_REG_EAX, 0)
            return
        if not self.log:
            data = u.mem_read(ptr, INIT.size)
            request10=('_nf10_cpu' in self.sym and self.exe.split('\\')[-1].lower()=='nfsw.exe'
                      and self.options.get('MADEIRA_NFSW_TEX10')!='0')
            self.arm12 = (request10 and '_nf12_arm' in self.sym and
                          self.options.get(ARM12,'0')!='0' and self.options.get('MADEIRA_NFSW_CPU10')!='0')
            query=QUERY12 if self.arm12 else 0x41514e4644423031 if request10 else QUERY9
            assert INIT.unpack(data)==(API,query,1,4,324,0),INIT.unpack(data)
            rc, reply = self.host.invoke(data, init=(API, 0, 0))
            assert INIT.unpack(reply)[1] == (ACK12 if self.arm12 else 0x41414e4644423031 if request10 else ACK9)
            self.log.append([0])
        else:
            assert ptr == self.sym['_q6']
            magic, dev, length, count = struct.unpack('<QQII', u.mem_read(ptr, 24))
            assert magic in (PACKET, PACKET8, PACKET9) and dev == DEVICE and 0 < length <= CAP
            self.magics.append(magic)
            data = u.mem_read(ptr, 48 + length)
            results = self.failures if magic in (PACKET8, PACKET9) else {count: (self.draw_hr, 0)}
            # Model the shared guest window, including the independent ARM12
            # mirror. The length in the packet header covers only active records.
            if self.arm12:
                mirror = ptr + OFFSET12
                self.host.uc.mem_write(WINDOW + mirror, bytes(u.mem_read(mirror,EXT12)))
            if self.arm12 and magic == PACKET and self.draw_hr:
                # A shader hit consumes a record without reaching the mock.
                # Select a synchronous draw by opcode instead of ordinal.
                host, hr = self.host, self.draw_hr
                class ByDraw(dict):
                    def get(self, key, default=None):
                        return (hr,0) if host.calls[-1][0] in (104,105) else default
                results=ByDraw(draw=hr)
            rc, reply = self.host.invoke(data, arg=WINDOW + ptr, results=results)
            if self.arm12:
                u.mem_write(mirror,bytes(self.host.uc.mem_read(WINDOW + mirror,EXT12)))
            assert struct.unpack_from('<I', reply, 44)[0] == SEAL
            if magic == PACKET8:
                assert struct.unpack_from('<II', reply, len(reply)-72) == (STREAM8, 72)
                self.stream_replies.append(struct.unpack_from('<II', reply, len(reply)-8))
            elif magic == PACKET9:
                status = struct.unpack_from('<5I', reply, 24)
                self.multi_results.append(status)
                if not self.arm12:
                    assert status[0] == len(self.host.calls)
                else:
                    assert status[0] >= len(self.host.calls)
                assert (status[1] or count) == status[0]
            else:
                if not self.arm12:
                    assert len(self.host.calls) == count
                else:
                    done, error = struct.unpack_from('<II', reply, 24)
                    assert len(self.host.calls) <= done == (error or count)
            assert len(self.host.calls) == len(self.host.blocks)
            calls = []
            for (code, arg), block in zip(self.host.calls, self.host.blocks):
                # The host may reuse its stack storage for temporary bindings.
                # Inspect each block as it was passed to DXMT.
                assert struct.unpack_from('<Q', block)[0] == DEVICE
                if code in (117, 132):
                    reg, p, n = struct.unpack_from('<III', block, 8)
                    assert p == arg - WINDOW + 24
                    values = (reg, bytes(self.host.uc.mem_read(WINDOW + p, n*16)))
                else:
                    values = struct.unpack_from(METHODS[code], block, 8)
                calls.append((code, values))
            self.log.append(calls)
        assert rc == 0
        u.mem_write(ptr, bytes(reply))
        u.reg_write(x.UC_X86_REG_EAX, rc)

    def run(self, symbol, args=(), caller_cleanup=False):
        u = self.uc
        stack = struct.pack('<%dI' % (1 + len(args)), STOP, *args)
        u.mem_write(TOP - len(stack), stack)
        u.reg_write(x.UC_X86_REG_ESP, TOP - len(stack))
        u.emu_start(self.sym[symbol], STOP, count=100000)
        assert u.reg_read(x.UC_X86_REG_EIP) == STOP
        assert u.reg_read(x.UC_X86_REG_ESP) == TOP - (4*len(args) if caller_cleanup else 0)
        return u.reg_read(x.UC_X86_REG_EAX)

    def call(self, name, *args):
        return self.run('_d3d9shim_Device9Ex_%s@%d' % (name, 4*(1+len(args))), (DEV,) + args)

    def open(self):
        assert self.run('_d3d9shim_transport_init') == 1
        self.uc.reg_write(x.UC_X86_REG_ECX, DEV)
        self.uc.reg_write(x.UC_X86_REG_EDX, CACHE)
        self.run('_nf6_open', (1,), caller_cleanup=True)
        assert self.log == [[0]]

    def geometry(self, enable=True, width=2):
        """A hardware device and populated, unlocked, non-transient buffers."""
        self.put(DEV + 180, DECL)
        self.put(DEV + 192, VB)
        self.put(DEV + 256, OFF)
        self.put(DEV + 320, STRIDE)
        self.put(DEV + 384, IB)
        self.put(DEV + 388, 256)
        self.put(DEV + 392, 1)     # in scene
        self.put(DEV + 400, 1)     # hardware vertex processing
        self.put(DEV + 408, 0x40)
        self.put(EXTRA + 100, 1)   # NFS World
        self.put(STREAM, 2)
        self.put(STREAM + 16, 7)   # known declaration, vertex/index bindings
        for obj, kind, handle, size, base, fmt in (
                (VB, 8, VH, 4096, VDATA, 0),
                (IB, 9, IH, 4096, IDATA, 101 if width == 2 else 102),
                (DECL, 10, DEVICE + 0x600, 0, 0, 0)):
            self.put(obj + 4, 1)
            self.put(obj + 8, 1)
            self.put(obj + 12, kind)
            self.uc.mem_write(obj + 24, struct.pack('<Q', handle))
            self.put(obj + 32, DEV)
            self.put(obj + 40, DEV)
            self.uc.mem_write(obj + 440, struct.pack('<6I', size, base, fmt,
                              STRIDE if obj == DECL else 0, 0, 0))
        self.uc.mem_write(IDATA, struct.pack('<48' + ('H' if width == 2 else 'I'), *([0,1,2,2,3,0]*8)))
        self.open()
        self.run('_nf8_open', (1,), caller_cleanup=True)
        self.run('_nf9_open', (int(enable),), caller_cleanup=True)
        return self

    def test(self):
        self.open()
        for op, shader, state, hr in [(117, 'Vertex', 1, 0), (132, 'Pixel', 0, 1)]:
            before = len(self.log)
            assert self.call('SetRenderState', 7, state) == 0
            assert self.call('SetRenderState', 7, state) == 0
            self.uc.mem_write(FLOATS, VEC)
            assert self.call('Set' + shader + 'ShaderConstantF', 3, FLOATS, 2) == 0
            self.uc.mem_write(FLOATS, bytes(len(VEC)))
            assert len(self.log) == before
            self.draw_hr = hr
            assert self.call('DrawIndexedPrimitive', *DRAW) == hr
            assert len(self.log) == before+1
            assert self.log[-1] == [(80, (7, state)), (op, (3, VEC)), (105, DRAW)], self.log
        self.draw_hr = 0x88760868  # D3DERR_DEVICELOST
        assert self.call('SetRenderState', 7, 1) == 0
        assert self.call('DrawIndexedPrimitive', *DRAW) == self.draw_hr
        assert self.call('SetRenderState', 7, 0) == 0
        assert self.call('DrawIndexedPrimitive', *DRAW) == 0
        assert len(self.log) == 6 and self.log[3:] == [
            [(80, (7, 1)), (105, DRAW)], ('direct', 80, (7, 0)), ('direct', 105, DRAW)]

    def stream(self, width, enable=True, state=True, failures=None):
        """Call actual D3D9 thunks against eligible vertex and index mirrors."""
        self.open()
        self.run('_nf8_open', (int(enable),), caller_cleanup=True)
        self.failures = failures or {}
        # Layout offsets for the pinned i386 guest, including private shadows.
        self.put(DEV + 192, VB)
        self.put(DEV + 256, OFF)
        self.put(DEV + 320, STRIDE)
        self.put(DEV + 384, IB)
        self.put(STREAM, 2)
        self.put(STREAM + 16, 7)
        self.put(STREAM + 20, STRIDE)
        fmt = 102 if width == 4 else 101
        for obj, kind, handle, size, base, typ in (
                (VB, 8, VH, 768 * 1024, VDATA, 0), (IB, 9, IH, 64, IDATA, fmt)):
            self.put(obj + 12, kind)
            self.uc.mem_write(obj + 24, struct.pack('<Q', handle))
            self.uc.mem_write(obj + 440, struct.pack('<5I', size, base, typ, 0, 1))
        if width:
            index_fmt = '<6H' if width == 2 else '<6I'
            self.uc.mem_write(IDATA + width, struct.pack(index_fmt, *ELEMENTS))
        if state:
            assert self.call('SetRenderState', 7, 1) == 0
            self.uc.mem_write(FLOATS, VEC)
            assert self.call('SetVertexShaderConstantF', 3, FLOATS, 2) == 0
            self.uc.mem_write(FLOATS, bytes(len(VEC)))
        assert self.log == [[0]]
        if width:
            hr = self.call('DrawIndexedPrimitive', 4, (-4) & 0xffffffff, 11, 4, 1, 2)
            assert struct.unpack(index_fmt, self.uc.mem_read(SCRATCH, 6 * width)) == REBASED
            assert struct.unpack(index_fmt, self.uc.mem_read(IDATA + width, 6 * width)) == ELEMENTS
        else:
            hr = self.call('DrawPrimitive', 4, FIRST, 2)
        assert self.uc.mem_read(STREAM + 8, 4) == bytes(4)  # busy cleared
        assert struct.unpack('<I', self.uc.mem_read(DEV + 192, 4))[0] == VB
        assert struct.unpack('<I', self.uc.mem_read(DEV + 384, 4))[0] == IB
        return hr


def stream_tests(pair):
    prefix = [(80, (7, 1)), (117, (3, VEC))]
    detach = (123, (0, 0, 0, 0))
    restore = (123, (VH, 0, OFF, STRIDE))
    for width in (0, 2, 4):
        middle = [(106, (4, 2, SLICE, STRIDE))]
        if width:
            fmt = 102 if width == 4 else 101
            middle = [(107, (4, 0, 4, 2, SCRATCH, fmt, SLICE, STRIDE)), (127, (IH,))]
        expected = [detach] + middle + [restore]
        for state in (True, False):
            p = pair()
            draw = 4 if state else 2
            assert p.stream(width, state=state, failures={draw: (1, 0)}) == 1
            assert p.log[1:] == [(prefix if state else []) + expected], p.log
            assert p.stream_replies == [(1, 1)]
            assert struct.unpack('<II', p.uc.mem_read(STREAM + 44, 8)) == (
                    (0, 1) if width else (1, 0))
            queue = p.sym['_q6']
            assert struct.unpack('<QQII', p.uc.mem_read(queue, 24)) == (PACKET, DEVICE, 0, 0)
            stats = struct.unpack('<10I', p.uc.mem_read(queue + CAP + 48, 40))
            assert stats[:5] == (0, 1, len(expected) + 2 * state, 1 + 2 * state, 1)
            assert stats[7:] == (1, int(state), len(expected) - 1 + state)
            # Reuse the same queue first for a normal draw with no compatible
            # mirror, then immediately for a fresh transient draw.
            p.failures.clear()
            p.put(VB + 456, 0)
            assert p.call('SetRenderState', 7, 0) == 0
            assert p.call('DrawIndexedPrimitive', *DRAW) == 0
            p.put(VB + 456, 1)
            assert p.call('DrawPrimitive', 4, FIRST, 2) == 0
            assert p.log[2:] == [[(80, (7, 0)), (105, DRAW)],
                                [detach, (106, (4, 2, SLICE, STRIDE)), restore]]
            assert p.stream_replies == [(1, 1), (0, 1)]
        # Opt-out retains the previous explicit detach/draw/restore sequence.
        p = pair()
        assert p.stream(width, enable=False) == 0
        assert p.log[1:] == [prefix] + [('direct', op, args) for op, args in expected]
        assert not p.stream_replies
        # Draw failure still restores objects. It never submits a second draw.
        p = pair()
        assert p.stream(width, failures={4: (LOST, 0)}) == LOST
        assert p.log[1:] == [prefix + expected]
        assert p.stream_replies == [(LOST, 1)]
        assert p.call('SetRenderState', 7, 0) == 0
        assert p.log[2:] == [('direct', 80, (7, 0))]
        # No draw has taken place if detach fails. Restore first, then allow
        # one regular draw through the original thunk.
        p = pair()
        assert p.stream(width, failures={3: (LOST, 0)}) == 0
        args = (4, 0xfffffffc, 11, 4, 1, 2) if width else (4, FIRST, 2)
        assert p.log[1:] == [prefix + [detach, restore], ('direct', 105 if width else 104, args)]
        assert p.stream_replies == [(LOST, 2)]
        # Every failed restore is terminal, even when the draw succeeded.
        for step in range(5, 3 + len(expected)):
            p = pair()
            assert p.stream(width, failures={step: (LOST, 0)}) == LOST
            assert p.log[1:] == [prefix + expected]
            assert p.stream_replies == [(LOST, 3)]
        # A failed state in the prefix prevents the transient draw entirely.
        p = pair()
        assert p.stream(width, failures={1: (LOST, 0)}) >> 31
        assert p.log[1:] == [prefix[:1]], p.log
    print('PASS Stream8 i386 to ARM64: actual DrawPrimitive and DrawIndexedPrimitive, '
          'VB/IB mirrors, 16/32-bit rebasing, state prefix, one dispatch, stats, queue reuse, opt-out, '
          'failed state, detach, draw and restoration paths')


def multi_tests(pair):
    """Run real DIP thunks and observe every native dispatch and packet."""
    dip = 'DrawIndexedPrimitive'
    draws = [(4, i, 0, 4, i*6, 2) for i in range(8)]
    calls = [(105, d) for d in draws]
    query = ('direct', 27, ())
    # Full queue, overlapping state changes and a short flush by a synchronous call.
    for width in (2, 4):
        p = pair().geometry(width=width)
        expected = []
        for i, d in enumerate(draws):
            assert p.call('SetRenderState', 7, i & 1) == 0
            assert p.call(dip, *d) == 0
            expected += [(80, (7, i & 1)), (105, d)]
            if i < 7:
                assert p.log == [[0]], p.log
        assert p.magics == [PACKET9] and p.log[1:] == [expected], p.log
        assert p.multi_results == [(16, 0, 0, 0, 0)]
        for d in draws[:3]:
            assert p.call(dip, *d) == 0
        assert p.call('GetAvailableTextureMem') == 0
        assert p.magics == [PACKET9, PACKET9]
        assert p.log[2:] == [calls[:3], query], p.log
        assert struct.unpack_from('<QQII', p.uc.mem_read(p.sym['_q6'], 24)) == (PACKET, DEVICE, 0, 0)
        stats = struct.unpack('<9I', p.uc.mem_read(p.sym['_q6'] + 48 + CAP + 80, 36))
        assert stats == (11, 0, 0, 0, 0, 0, 11, 2, 8), stats
        # A negative base offset is valid when the first vertex is zero.
        # End both index and vertex ranges exactly at their buffer sizes.
        p = pair().geometry(width=width)
        p.put(VB + 440, OFF + 4*STRIDE)
        p.put(IB + 440, 6*width)
        p.uc.mem_write(IDATA, struct.pack('<6H' if width == 2 else '<6I', *ELEMENTS))
        edge = (4, (-11) & 0xffffffff, 11, 4, 0, 2)
        assert p.call(dip, *edge) == 0 and p.log == [[0]]
        assert p.call('GetAvailableTextureMem') == 0
        assert p.log[1:] == [[(105, edge)], query]

    p = pair().geometry(enable=False)
    for d in draws:
        assert p.call(dip, *d) == 0
    assert p.log[1:] == [('direct', 105, d) for d in draws]
    # Guard rejections must not leave the ineligible draw queued.
    guards = [
        (STREAM, 0), (STREAM + 4, 1), (STREAM + 8, 1), (STREAM + 12, 1),
        (STREAM + 16, 6), (STREAM + 16, 5), (STREAM + 16, 3),
        (DEV + 388, 8192), (DEV + 396, 1), (DEV + 180, 0), (DEV + 192, 0),
        (DEV + 196, VB), (DEV + 384, 0), (DEV + 320, 0), (DEV + 320, 257),
        (DEV + 256, 4096), (VB + 440, 768 * 1024), (VB + 440, 0),
        (VB + 460, 1), (IB + 460, 1), (IB + 448, 100), (IB + 440, 11),
        (DECL + 12, 0), (VB + 12, 0), (IB + 12, 0), (CACHE + 0x34, 1),
        (DEV + 404, 1), (CACHE + 0x30, 0), (IB + 440, 0), (DEV + 252, VB)]
    for address, value in guards:
        p = pair().geometry()
        p.put(address, value)
        assert p.call(dip, *DRAW) == 0
        assert p.log[1:] == [('direct', 105, DRAW)], (hex(address), value, p.log)
    handles = (DECL, VB, IB)
    for obj in handles:
        p = pair().geometry()
        p.uc.mem_write(obj + 24, bytes(8))
        assert p.call(dip, *DRAW) == 0
        assert p.log[1:] == [('direct', 105, DRAW)], (hex(obj), p.log)
    bad = [(5, 0, 0, 6, 0, 2), (4, 0, 0, 0, 0, 2), (4, 0, 0, 6, 0, 0),
           (4, 0xffffffff, 0, 6, 0, 2), (4, 0, 0, 6, 2043, 2),
           (4, 0, 0, 6, 0xffffffff, 1), (4, 0, 0, 6, 0, 0xffffffff),
           (4, 0, 0xffffffff, 6, 0, 2), (4, 0, 0, 0xffffffff, 0, 2)]
    for d in bad:
        p = pair().geometry()
        assert p.call(dip, *draws[0]) == 0 and p.log == [[0]]
        assert p.call(dip, *d) == 0
        assert p.log[1:] == [calls[:1], ('direct', 105, d)], (d, p.log)
    p = pair().geometry()
    assert p.call(dip, *DRAW) == 0
    assert p.call('DrawPrimitive', 4, FIRST, 2) == 0
    assert p.log[1:] == [[(105, DRAW)], ('direct', 104, (4, FIRST, 2))]
    # A transient UP draw uses its own distinct protocol and flushes Draw9 first.
    p = pair().geometry()
    assert p.call(dip, *DRAW) == 0
    p.put(VB + 440, 768 * 1024)
    p.put(VB + 456, 1)
    assert p.call('DrawPrimitive', 4, FIRST, 2) == 0
    assert p.magics == [PACKET9, PACKET8], p.log
    assert p.log[1:] == [[(105, DRAW)], [(123, (0, 0, 0, 0)),
                         (106, (4, 2, SLICE, STRIDE)), (123, (VH, 0, OFF, STRIDE))]]
    # A close flushes remaining draws once, even without an intervening Present.
    p = pair().geometry()
    assert p.call(dip, *DRAW) == 0
    for _ in range(2):
        p.run('_nf6_close', (DEV,), caller_cleanup=True)
    assert p.log[1:] == [[(105, DRAW)]]
    # Force the record limit with state setters following one deferred draw.
    p = pair().geometry()
    assert p.call(dip, *DRAW) == 0
    for i in range(128):
        assert p.call('SetRenderState', 7, i & 1) == 0
    assert p.call('GetAvailableTextureMem') == 0
    sequence = [(80, (7, i & 1)) for i in range(128)]
    assert p.log[1:] == [[(105, DRAW)] + sequence[:127], sequence[127:], query]
    assert p.magics == [PACKET9, PACKET]
    # The byte capacity also flushes, retaining the exact owned vector copies.
    p = pair().geometry()
    assert p.call(dip, *DRAW) == 0
    vectors = []
    for i in range(31):
        data = bytes([i + 1]) * 512
        p.uc.mem_write(FLOATS, data)
        assert p.call('SetVertexShaderConstantF', 3, FLOATS, 32) == 0
        vectors.append((117, (3, data)))
    assert p.call('GetAvailableTextureMem') == 0
    assert p.log[1:] == [[(105, DRAW)] + vectors[:30], vectors[30:], query]
    assert p.magics == [PACKET9, PACKET]
    # Both immediate and previously queued device errors must stop replay.
    for i, hr, rc in ((8, LOST, 0), (3, LOST, 0), (2, 0, 0xc000000d)):
        p = pair().geometry()
        p.failures = {i: (hr, rc)}
        for d in draws[:-1]:
            assert p.call(dip, *d) == 0
        result = p.call(dip, *draws[-1])
        assert result == (LOST if i == 8 else 0x80004005), (i, hex(result))
        assert p.multi_results == [(i, i, 105, hr, rc)], p.multi_results
        assert p.log[1:] == [calls[:i]]
        assert p.call(dip, *DRAW) == 0
        assert p.call('GetAvailableTextureMem') == 0
        assert p.log[2:] == [('direct', 105, DRAW), query]
    print(f'PASS Draw9 i386 to ARM64: 8 draws in one dispatch, ordered states, 16/32-bit indices, '
          f'{len(guards)+len(handles)+len(bad)} guards, exact bounds, stats, opt-out, '
          'direct/UP/close barriers, record/byte caps, '
          'HRESULT and NTSTATUS errors without replay')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('linked', type=Path)
    parser.add_argument('build', type=Path)
    args = parser.parse_args()
    base = Path(os.environ.get('MADEIRA_BASE', '/tmp/Madeira.base'))
    with base.open('rb') as old, args.linked.open('rb') as new, \
            mmap.mmap(old.fileno(), 0, access=mmap.ACCESS_READ) as a, \
            mmap.mmap(new.fileno(), 0, access=mmap.ACCESS_READ) as b:
        Pair(args.build, Machine(a, b)).test()
        stream_tests(lambda: Pair(args.build, Machine(a, b)))
        multi_tests(lambda: Pair(args.build, Machine(a, b)))
    print('PASS i386 PE to ARM64 receiver: handshake, 3 packets, duplicate states, '
          'VS/PS copies, indexed draws, synchronous HRESULT and direct fallback after device loss')


if __name__ == '__main__':
    main()
