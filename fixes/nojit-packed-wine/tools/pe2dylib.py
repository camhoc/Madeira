#!/usr/bin/env python3
# SPDX-License-Identifier: LGPL-2.1-or-later
# Madeira no-JIT feasibility tool: turn one ARM64EC / aarch64 Windows PE DLL into an iOS Mach-O dylib that holds
# the PE image at its exact layout (every section at its RVA), so the app's code signature covers the code and
# iOS runs it without JIT. x18 (the Windows TEB register, zeroed by iOS) is rewritten at BUILD time with the same
# trampoline forms Madeira's Wine uses at load time today (ios_jit_patch_x18 in ntdll-unix virtual_ios.c, Madeira
# Wine, LGPL), with a FIXED TSD slot: Apple leaves pthread TSD slot 6 (offset 0x30) unused "for Windows 64-bit ABI
# interoperability" (libpthread tsd_private.h, _PTHREAD_TSD_SLOT_RESERVED_WIN64).
# Written for Madeira by camhawk's project, Dec 2026.
import argparse, os, shutil, struct, subprocess, sys
import pefile

X18_NONE, X18_RN, X18_RM, X18_RT2, X18_RT = 0, 1, 2, 3, 4

def _tool(*names):
    """First of names on PATH (unversioned first, then versioned LLVM 16-25)."""
    for n in names:
        for c in [n] + [f'{n}-{v}' for v in range(25, 15, -1)]:
            if shutil.which(c): return c
    sys.exit(f'none of {names} (or a -NN versioned name) found on PATH')


def x18_role(insn, stores):
    rn = (insn >> 5) & 31; rm = (insn >> 16) & 31; rt2 = (insn >> 10) & 31; rt = insn & 31
    if rn != 18 and rm != 18 and rt2 != 18 and not (stores and rt == 18): return X18_NONE
    top8 = insn >> 24; top11 = insn >> 21
    if (top8 & 0x3F) in (0x39, 0x3D, 0xB9 & 0x3F, 0xBD & 0x3F, 0xF9 & 0x3F, 0xFD & 0x3F, 0x79 & 0x3F, 0x7D & 0x3F):
        if rn == 18: return X18_RN
    if (top11 & 0x1F9) == 0x1C1 and ((insn >> 10) & 3) == 2:
        if rn == 18: return X18_RN
        if rm == 18: return X18_RM
    if (top11 & 0x3E7) == 0x1C0:
        if rn == 18: return X18_RN
    if (top8 & 0x3E) in (0x28, 0x2C, 0xA8 & 0x3E, 0xAC & 0x3E, 0x68, 0x6C):
        if rn == 18: return X18_RN
        if rt2 == 18: return X18_RT2
    if (top11 & 0x7FF) in (0x150, 0x550):
        if rm == 18: return X18_RM
    if (top8 & 0x1F) == 0x11:
        if rn == 18: return X18_RN
    if (top8 & 0x1F) == 0x0B:
        if rn == 18: return X18_RN
        if rm == 18: return X18_RM
    if stores and rt == 18 and rn != 18:
        if (insn & 0xFFC00000) == 0xF9000000: return X18_RT
        if (insn & 0xFFE00C00) == 0xF8000000: return X18_RT
        if (insn & 0xFFC00000) == 0xA9000000 and rt2 != 18: return X18_RT
    return X18_NONE

def arith_dest(insn, role):
    top8 = insn >> 24; rd = insn & 31; rn = (insn >> 5) & 31; rm = (insn >> 16) & 31
    if rd in (18, 31): return -1
    if (top8 & 0x1F) == 0x11: return rd if role == X18_RN and rn == 18 else -1
    if (top8 & 0x1F) == 0x0B:
        if rn == 18 and rm == 18: return -1
        if role == X18_RN and rn == 18 and rm != rd: return rd
        if role == X18_RM and rm == 18 and rn != rd: return rd
    return -1

def replace_x18(insn, role, s):
    if role == X18_RN: return (insn & ~(31 << 5)) | (s << 5)
    if role == X18_RM: return (insn & ~(31 << 16)) | (s << 16)
    if role == X18_RT2: return (insn & ~(31 << 10)) | (s << 10)
    if role == X18_RT: return (insn & ~31) | s
    return insn

def data_map(words):
    dm = bytearray(len(words))
    for i, insn in enumerate(words):
        t = insn >> 24
        lb = {0x18: 4, 0x1C: 4, 0x98: 4, 0x58: 8, 0x5C: 8, 0xD8: 8, 0x9C: 16}.get(t)
        if not lb: continue
        imm19 = ((insn << 8) & 0xFFFFFFFF)
        imm19 = (imm19 - (1 << 32) if imm19 & 0x80000000 else imm19) >> 13
        tgt = i + imm19
        if tgt < 0 or tgt >= len(words): continue
        for w in range(tgt, min(tgt + lb // 4, len(words))): dm[w] = 1
    return dm

def teb_load(r, slot_off):
    return [0xD53BD060 | r, 0x927DF000 | (r << 5) | r, 0xF9400000 | ((slot_off // 8) << 10) | (r << 5) | r]

def tramp_for(insn, role, slot_off):
    rt = insn & 31
    if role == X18_RM and (insn & 0xFFE0FFE0) == 0xAA0003E0:          # mov xd, x18
        return teb_load(rt, slot_off), 'mov'
    if role == X18_RN and ((insn & 0xFFC00000) in (0xF9400000, 0xB9400000)) and rt not in (31, 18):
        return teb_load(rt, slot_off) + [replace_x18(insn, role, rt)], 'dest'
    rd = arith_dest(insn, role)
    if rd >= 0:
        return teb_load(rd, slot_off) + [replace_x18(insn, role, rd)], 'dest'
    return teb_load(18, slot_off) + [insn], 'x18'

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('dll'); ap.add_argument('out_dylib')
    ap.add_argument('--slot', type=int, default=6, help='pthread TSD slot holding the TEB (default 6, offset 0x30)')
    ap.add_argument('--stores', action='store_true', help='also rewrite stores OF x18 (opengl32)')
    ap.add_argument('--symbol', default='madeira_pe_image')
    ap.add_argument('--work', default=None)
    ap.add_argument('--install-name', default=None, help='default @rpath/<output file name>')
    a = ap.parse_args()
    if os.path.basename(a.dll).lower() == 'opengl32.dll': a.stores = True   # same rule as ios_x18_patch_stores
    pe = pefile.PE(a.dll)
    oh = pe.OPTIONAL_HEADER
    if pe.FILE_HEADER.Machine not in (0x8664, 0xAA64):
        sys.exit('not an arm64ec/aarch64 DLL')
    PAGE = 0x4000
    secs = sorted(pe.sections, key=lambda s: s.VirtualAddress)
    for s in secs:
        if s.VirtualAddress % PAGE: sys.exit(f'section {s.Name} at {s.VirtualAddress:#x} is not 16K aligned: relink with --section-alignment 0x10000')
    image = bytearray(oh.SizeOfImage)
    image[:oh.SizeOfHeaders] = pe.__data__[:oh.SizeOfHeaders]
    for s in secs:
        raw = s.get_data()[:min(s.SizeOfRawData, s.Misc_VirtualSize or s.SizeOfRawData)]
        image[s.VirtualAddress:s.VirtualAddress + len(raw)] = raw
    # Code relocations can't be applied to signed code. The only kind found (aarch64 ntdll 265, win32u 1540:
    # syscall stubs) is a DIR64 literal read by `ldr xN, <lit>` = the address of a variable in the image.
    # Each such ldr becomes `adr xN, <variable>` (PC-relative, so right for any load address; the literal word stays,
    # unused). Any other code relocation is refused.
    exec_ranges = [(s.VirtualAddress, s.VirtualAddress + s.Misc_VirtualSize) for s in secs if s.Characteristics & 0x20000000]
    pe.parse_data_directories(directories=[5])
    code_relocs = set()
    for b in getattr(pe, 'DIRECTORY_ENTRY_BASERELOC', []):
        for e in b.entries:
            if e.type and any(lo <= e.rva < hi for lo, hi in exec_ranges):
                if e.type != 10: sys.exit(f'base relocation type {e.type} inside code at rva {e.rva:#x}: not supported')
                code_relocs.add(e.rva)
    lit_fix = {}   # rva of an ldr-literal -> replacement adr word
    if code_relocs:
        done = set()
        for lo, hi in exec_ranges:
            for pc in range(lo, hi - 3, 4):
                w = struct.unpack_from('<I', image, pc)[0]
                if (w & 0xFF000000) != 0x58000000: continue          # LDR Xt, literal (64-bit)
                imm = (w >> 5) & 0x7ffff
                if imm & 0x40000: imm -= 0x80000
                lit = pc + imm * 4
                if lit not in code_relocs: continue
                tgt = struct.unpack_from('<Q', image, lit)[0] - oh.ImageBase
                d = tgt - pc
                if not (0 <= tgt < oh.SizeOfImage) or not (-(1 << 20) <= d < (1 << 20)):
                    sys.exit(f'code reloc literal at {lit:#x} (ldr at {pc:#x}) -> {tgt:#x}: out of adr range')
                d &= (1 << 21) - 1
                lit_fix[pc] = 0x10000000 | ((d & 3) << 29) | ((d >> 2) << 5) | (w & 0x1f)
                done.add(lit)
        left = code_relocs - done
        if left: sys.exit(f'{len(left)} code relocations not read by an ldr literal (first {min(left):#x}): not supported')
        print(f'{a.dll}: {len(code_relocs)} code relocations, {len(lit_fix)} ldr-literal -> adr')
    work = a.work or (a.out_dylib + '.work'); os.makedirs(work, exist_ok=True)
    slot_off = a.slot * 8
    # Segments: PE headers, then one per section; each extends to the next section's RVA (or SizeOfImage).
    bounds = [0] + [s.VirtualAddress for s in secs] + [oh.SizeOfImage]
    asm = ['.section __TEXT,__text,regular,pure_instructions', '.p2align 2', '.globl _madeira_pe2dylib_marker', '_madeira_pe2dylib_marker: ret']
    tramps = []; stats = {'mov': 0, 'dest': 0, 'x18': 0, 'lit': 0, 'adr': 0}
    segargs = []
    for idx in range(len(bounds) - 1):
        lo, hi = bounds[idx], bounds[idx + 1]
        if hi <= lo: continue
        sec = None if idx == 0 else secs[idx - 1]
        name = sec.Name.rstrip(b'\0').decode(errors='replace') if sec else '.headers'
        is_code = bool(sec and sec.Characteristics & 0x20000000 and name != '.hexpthk')
        seg = f'__PE{idx:02d}'
        # headers are rw too (NoJIT 5: Wine's protect-time sync copies the view's header page into the copy)
        prot = 'rx' if is_code else 'rw'  # .hexpthk is x64 code: interpreted, so plain data
        segargs += ['-segprot', seg, prot, prot]
        attrs = ',regular,pure_instructions' if is_code else ''
        asm.append(f'.section {seg},__s{attrs}')
        if idx == 0:
            asm += [f'.p2align {max(16, (oh.SectionAlignment - 1).bit_length())}', f'.globl _{a.symbol}', f'_{a.symbol}:']
        asm.append(f'// {name} rva {lo:#x}-{hi:#x}')
        blob = bytes(image[lo:hi])
        if is_code:
            n = (sec.Misc_VirtualSize + 3) // 4
            words = list(struct.unpack_from(f'<{n}I', blob.ljust(n * 4, b'\0')))
            dm = data_map(words)
            # FEX's hand-written TEB read (Module.S): mrs xN, TPIDRRO_EL0; and xN, xN, #~7; ldr xN, [xN, #<placeholder>].
            # Wine retargets the immediate at load time today (virtual_ios.c "Pass 0"); a signed copy can't be patched
            # then, so point it at TSD slot a.slot here, where Wine mirrors the TEB (ios_nojit_teb_mirror).
            for i in range(len(words) - 2):
                w0 = words[i]
                if (w0 & 0xffffffe0) != 0xd53bd060 or dm[i] or dm[i + 1] or dm[i + 2]: continue
                r = w0 & 0x1f
                if words[i + 1] != (0x927df000 | (r << 5) | r): continue
                if (words[i + 2] & 0xffc003ff) != (0xf9400000 | (r << 5) | r): continue
                words[i + 2] = 0xf9400000 | (a.slot << 10) | (r << 5) | r
                stats['tsd'] = stats.get('tsd', 0) + 1
            out = []
            for i, w in enumerate(words):
                if lo + i * 4 in lit_fix:
                    out.append(f'.long {lit_fix[lo + i * 4]:#010x}'); stats['adr'] += 1; continue
                role = X18_NONE if dm[i] else x18_role(w, a.stores)
                if dm[i] and x18_role(w, a.stores): stats['lit'] += 1
                if role == X18_NONE:
                    out.append(f'.long {w:#010x}'); continue
                t, kind = tramp_for(w, role, slot_off); stats[kind] += 1
                k = len(tramps)
                out.append(f'Lx18_{idx}_{i}: b Lt_{k}')
                tramps.append((k, t, f'Lx18_{idx}_{i}'))
            asm += out
            rest = blob[n * 4:]
            if rest: asm.append(f'.space {len(rest)}' if not any(rest) else '.incbin "%s"' % _blob(work, f'{seg}_tail', rest))
        else:
            asm.append('.incbin "%s"' % _blob(work, seg, blob))
    asm += ['.section __TEXT,__text,regular,pure_instructions', '.p2align 2']
    for k, t, back in tramps:
        asm.append(f'Lt_{k}:'); asm += [f'.long {w:#010x}' for w in t]; asm.append(f'b {back}+4')
    s_path = os.path.join(work, 'image.s'); o_path = os.path.join(work, 'image.o')
    open(s_path, 'w').write('\n'.join(asm) + '\n')
    subprocess.check_call([_tool('clang'), '-target', 'arm64-apple-ios16.0', '-c', s_path, '-o', o_path])
    name = os.path.basename(a.out_dylib)
    subprocess.check_call([os.environ.get('PE2DYLIB_LD') or ('/usr/bin/ld64.lld' if os.path.exists('/usr/bin/ld64.lld') else _tool('ld64.lld')), '-arch', 'arm64', '-platform_version', 'ios', '16.0', '16.0', '-dylib',
                           '-install_name', a.install_name or f'@rpath/{name}', '-adhoc_codesign', o_path, '-o', a.out_dylib] + segargs)
    print(f'{a.dll}: x18 sites rewritten {sum(stats[k] for k in ("mov","dest","x18"))} '
          f'(mov {stats["mov"]}, dest-reg {stats["dest"]}, via-x18 {stats["x18"]}; literal words skipped {stats["lit"]}; '
          f'TEB-from-TSD reads retargeted {stats.get("tsd", 0)})')
    verify(a.out_dylib, a.symbol, oh.SizeOfImage, bounds, image, [i for i in range(len(bounds) - 1)])

def _blob(work, nm, data):
    p = os.path.join(work, nm + '.bin'); open(p, 'wb').write(data); return p

def verify(dylib, sym, size, bounds, image, idxs):
    nm = subprocess.check_output([_tool('llvm-nm'), dylib], text=True)
    base = next(int(l.split()[0], 16) for l in nm.splitlines() if l.endswith('_' + sym))
    hdr = subprocess.check_output([_tool('llvm-objdump'), '--macho', '--private-headers', dylib], text=True)
    segs = {}
    cur = None
    prev = ''
    for l in hdr.splitlines():
        l = l.strip()
        if l.startswith('sectname'): cur = None
        if l.startswith('segname') and prev.startswith('cmdsize'): cur = l.split()[1]; segs[cur] = {}
        prev = l
        if l.startswith('segname'): continue
        elif cur and l.split()[:1] and l.split()[0] in ('vmaddr', 'vmsize', 'initprot'):
            segs[cur][l.split()[0]] = l.split()[1]
    ok = True
    for idx in idxs:
        lo, hi = bounds[idx], bounds[idx + 1]
        seg = f'__PE{idx:02d}'
        if seg not in segs: continue
        va = int(segs[seg]['vmaddr'], 16)
        want = base + lo if idx else None
        if idx and va != want:
            print(f'LAYOUT ERROR {seg}: vmaddr {va:#x}, want image+{lo:#x} = {want:#x}'); ok = False
    print(f'layout {"OK" if ok else "BROKEN"}: image at {base:#x} size {size:#x}; segments',
          ', '.join(f'{k} {v.get("vmaddr")} {v.get("initprot")}' for k, v in segs.items()))
    if not ok: sys.exit(1)

if __name__ == '__main__':
    main()
