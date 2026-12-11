#!/usr/bin/env python3
# Madeira no-JIT side build: pack the app's ARM64 Windows modules into signed-ready iOS dylibs.
# Copyright 2026 camhawk (Madeira). LGPL-2.1-or-later (same as tools/pe2dylib.py).
#
# fix nojit-packed-wine. Run on the STAGED app before signing:
#   python3 nojit-pack.py <Madeira.app> [--copies 5] [--arch a64] [--jobs 8]
# Makes <Madeira.app>/nojit/{a64,ec}/<file>.dylib (+ .c1 .. .c<N-1> for the common set) and
# <Madeira.app>/nojit/manifest.txt, which ntdll (ios_nojit_packed.inc) reads. The dylibs are built
# from the SAME files the app ships, so the runtime header check matches them.
# Needs: python3 + pefile, clang (any; assembles for arm64-apple-ios), ld64.lld (lld 16+).
#
# Why copies: Wine runs every Windows process inside the one iOS process, and each process needs its
# own copy of a module (its code reaches its own .data PC-relative). iOS only runs code signed into
# the app, so the copies have to ship. The common set = everything wineboot / services / explorer /
# rpcss / ntoskrnl / conhost / start / winemine import (about 66 files, ~58 MB per copy); the rest
# get one copy.
import argparse, os, shutil, subprocess, sys, concurrent.futures as cf

try:
    import pefile
except ImportError:
    sys.exit('needs pefile (pip install pefile, or apt install python3-pefile)')

HERE = os.path.dirname(os.path.abspath(__file__))
PE2DYLIB = os.path.join(HERE, 'pe2dylib.py')
ROOTS = ['wineboot.exe', 'services.exe', 'explorer.exe', 'rpcss.exe', 'ntoskrnl.exe', 'conhost.exe',
         'start.exe', 'winemine.exe', 'cmd.exe', 'ntdll.dll',
         'plugplay.exe', 'winedevice.exe', 'svchost.exe', 'rundll32.exe']
# NoJIT 7 (Dec 10): cryptbase.dll is loaded with LoadLibrary (by advapi32), so the import closure
# missed it, it got one copy, and the third process found it busy and died. These are the DLLs Wine
# loads at run time during start-up and in simple programs; their imports come along via closure.
DYNAMIC = ['cryptbase.dll', 'uxtheme.dll', 'imm32.dll', 'shell32.dll', 'shcore.dll', 'ole32.dll',
           'oleaut32.dll', 'combase.dll', 'coml2.dll', 'actxprxy.dll', 'setupapi.dll', 'cfgmgr32.dll',
           'userenv.dll', 'shlwapi.dll', 'comctl32.dll', 'dwmapi.dll', 'msctf.dll', 'version.dll',
           'bcrypt.dll', 'bcryptprimitives.dll', 'crypt32.dll', 'wintrust.dll', 'propsys.dll', 'sxs.dll',
           'iphlpapi.dll', 'ws2_32.dll', 'nsi.dll', 'dnsapi.dll', 'winmm.dll', 'mmdevapi.dll', 'dbghelp.dll',
           'comdlg32.dll', 'msacm32.dll', 'netapi32.dll', 'secur32.dll', 'sspicli.dll', 'wtsapi32.dll',
           'powrprof.dll', 'hid.dll', 'dinput8.dll', 'xinput1_4.dll', 'winhttp.dll', 'wininet.dll',
           'urlmon.dll', 'windowscodecs.dll', 'gdiplus.dll', 'msimg32.dll', 'usp10.dll', 'dbgeng.dll',
           'kernelbase.dll', 'apisetschema.dll', 'winemetal.dll', 'opengl32.dll', 'mscoree.dll']
ARCH_DIRS = {'a64': 'aarch64-windows', 'ec': 'arm64ec-windows'}


def imports(path):
    p = pefile.PE(path, fast_load=True)
    p.parse_data_directories(directories=[1, 13])
    out = set()
    for d in getattr(p, 'DIRECTORY_ENTRY_IMPORT', []) + getattr(p, 'DIRECTORY_ENTRY_DELAY_IMPORT', []):
        out.add(d.dll.decode(errors='replace').lower())
    return out


def closure(src, names):
    have = {f.lower(): f for f in os.listdir(src)}
    seen, todo = set(), [n.lower() for n in names]
    while todo:
        n = todo.pop()
        if n in seen or n not in have: continue
        seen.add(n)
        todo += list(imports(os.path.join(src, have[n])))
    return {have[n] for n in seen}


def pack_one(job):
    src, out, work = job
    arch = os.path.basename(os.path.dirname(out))
    r = subprocess.run([sys.executable, '-I', PE2DYLIB, src, out, '--work', work,
                        '--install-name', f'@rpath/nojit-{arch}-{os.path.basename(out)}'], capture_output=True, text=True)
    shutil.rmtree(work, ignore_errors=True)
    return src, out, r.returncode, (r.stdout + r.stderr).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('app')
    ap.add_argument('--copies', type=int, default=8)
    ap.add_argument('--copies-rest', type=int, default=2, help='copies of everything outside the common set (0 = not packed)')
    ap.add_argument('--ec-copies', type=int, default=None, help='ARM64EC common set copies (default: --copies)')
    ap.add_argument('--ec-copies-rest', type=int, default=None, help='ARM64EC rest copies (default: --copies-rest; 0 = not packed)')
    ap.add_argument('--arch', default='a64', help='a64, ec or a64,ec (ec = ARM64EC: only useful with the interpreter)')
    ap.add_argument('--jobs', type=int, default=os.cpu_count() or 4)
    a = ap.parse_args()
    nojit = os.path.join(a.app, 'nojit')
    work = os.path.join(nojit, '.work')
    manifest, jobs, info = [], [], {}
    for arch in a.arch.split(','):
        src_dir = os.path.join(a.app, ARCH_DIRS[arch])
        if not os.path.isdir(src_dir): sys.exit(f'{src_dir} missing')
        # step B (rev 5): ARM64EC gets the same common set plus FEX itself (xtajit64.dll), for x64 programs
        common = closure(src_dir, ROOTS + DYNAMIC + (['xtajit64.dll'] if arch == 'ec' else []))
        os.makedirs(os.path.join(nojit, arch), exist_ok=True)
        for f in sorted(os.listdir(src_dir)):
            if not f.lower().endswith(('.dll', '.exe')): continue
            path = os.path.join(src_dir, f)
            try:
                p = pefile.PE(path, fast_load=True)
            except pefile.PEFormatError:
                continue
            if p.FILE_HEADER.Machine not in (0xAA64, 0x8664): continue
            oh = p.OPTIONAL_HEADER
            if arch == 'ec':
                n = (a.ec_copies if a.ec_copies is not None else a.copies) if f in common else \
                    (a.ec_copies_rest if a.ec_copies_rest is not None else a.copies_rest)
            else:
                n = a.copies if f in common else a.copies_rest
            if n < 1: continue
            info[(arch, f)] = (p.FILE_HEADER.TimeDateStamp, oh.SizeOfImage, oh.CheckSum, oh.AddressOfEntryPoint, n)
            for k in range(n):
                name = f'{f}.dylib' if k == 0 else f'{f}.c{k}.dylib'
                jobs.append((path, os.path.join(nojit, arch, name), os.path.join(work, arch, name)))
    print(f'packing {len(jobs)} dylibs ({a.copies} copies of the common set) with {a.jobs} jobs ...', flush=True)
    failed = set()
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        for src, out, rc, log in ex.map(pack_one, jobs):
            if rc:
                failed.add(os.path.basename(src))
                if out.endswith('.dll.dylib') or out.endswith('.exe.dylib'):
                    print(f'SKIP {os.path.basename(src)}: {log.splitlines()[-1] if log else rc}')
                if os.path.exists(out): os.remove(out)
    shutil.rmtree(work, ignore_errors=True)
    for (arch, f), (ts, size, ck, ep, n) in sorted(info.items()):
        if f in failed: continue
        manifest.append(f'{arch} {ts:x} {size:x} {ck:x} {ep:x} {n} {f}')
    with open(os.path.join(nojit, 'manifest.txt'), 'w') as fh:
        fh.write('# Madeira no-JIT packed modules: arch TimeDateStamp SizeOfImage CheckSum Entry copies stem (hex)\n')
        fh.write('\n'.join(manifest) + '\n')
    total = sum(os.path.getsize(os.path.join(d, x)) for d, _, fs in os.walk(nojit) for x in fs)
    print(f'nojit: {len(manifest)} modules in the manifest, {len(failed)} skipped (not 16K-aligned or unsupported), '
          f'{total >> 20} MB')


if __name__ == '__main__':
    main()
