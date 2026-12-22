#!/usr/bin/env python3
"""Package Madeira World Rev 12 for normal user signing.

python3 pack12.py original.ipa Madeira d3d9.dll control/xtajit.dll modified/xtajit.dll output.ipa

Use the official 0.2.225 OG release for a reproducible build.
The build's make-shim.sh installs pefile==2024.8.26 into ./dx-tools.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import plistlib
import stat
import struct
import sys
import zipfile

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent / 'dx-tools'))
try:
    import pefile
except ModuleNotFoundError:
    raise SystemExit('Install pefile==2024.8.26 or set PYTHONPATH to the dx-tools build directory.')

APP = 'Payload/Madeira.app/'
MAIN = APP + 'Madeira'
WIN = APP + 'i386-windows/'
SHIMS = (WIN + 'd3d9.dll', WIN + 'd3d9shim.dll')
OG = 'com.willfaust.madeora'
WORLD = OG + '.world'
VERSION = '0.2.225'
BUILD = '225.12'
PLISTS = {
    APP + 'Info.plist': '',
    APP + 'PlugIns/MadeiraJITHelper.appex/Info.plist': '.JITHelper',
    APP + 'PlugIns/MadeiraMemoryHost.appex/Info.plist': '.MemoryHost',
}
BASES = {
    'd387d2f352ae518812546bea36a9ef864d3481102fbd3b23db2648fc40241ec6': (OG, '225'),
}
EXE_SHA = '45e90ab9113e3af867d71ee62f6c4eda77e0238e9774f63ea188e393f95834c7'
SHIM_SHA = '754330939fc9efba44fc25e5a8b55e8d5a04f2e7a29957aa178813c917db57ce'
HOST12_SHA = '9130593cfd274814b7d6ffaa6b35eed02c8a3c7ccc969484921d529644c1ffde'
SLOT = 0x3cef5c0
IMAGE = 0x100000000
MASK36 = (1 << 36) - 1
TEXT_END = 0x3b30000
START = (TEXT_END - 7608 + 15) & ~15  # align to 16 as in link_native.py
OPS = (0, 80, 88, 90, 92, 104, 105, 106, 107, 110, 115, 117, 123, 127, 130, 132)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def stream_sha(stream):
    h = hashlib.sha256()
    for block in iter(lambda: stream.read(1024 * 1024), b''):
        h.update(block)
    return h.hexdigest()


def check_draw9_host(old, new):
    require(sha(old) == EXE_SHA and len(old) == len(new), 'unexpected Madeira binary or size')
    a, b = memoryview(old), memoryview(new)
    require(a[:START] == b[:START] and a[TEXT_END:SLOT] == b[TEXT_END:SLOT]
            and a[SLOT+8:] == b[SLOT+8:], 'changes outside __TEXT padding and WoW64 slot 0')
    require(not any(a[TEXT_END-7608:TEXT_END]), 'unexpected original __TEXT padding')
    before = struct.unpack_from('<Q', old, SLOT)[0]
    after = struct.unpack_from('<Q', new, SLOT)[0]
    entry = (after & MASK36) - IMAGE
    require(before == 0x00100001025a8850 and (before ^ after) & ~MASK36 == 0
            and START <= entry < TEXT_END and entry % 4 == 0 and any(b[entry:entry+4]),
            'invalid D3D9 receiver entry or changed dyld rebase metadata')
    # Decode ARM64 direct B and BL instructions independently of the linker.
    # External targets must be the stock init and the supported WoW64 methods.
    expected = {struct.unpack_from('<Q', old, SLOT + 8*i)[0] & MASK36 for i in OPS}
    seen = set()
    for pc in range(START, TEXT_END, 4):
        word = struct.unpack_from('<I', new, pc)[0]
        if word & 0x7c000000 == 0x14000000:
            target = pc + 4*((word & 0x1ffffff) - (word & 0x2000000))
            if not START <= target < TEXT_END:
                seen.add(IMAGE + target)
    require(seen == expected, 'wrong set of native D3D9 calls')
    print(f'Madeira SHA256 {EXE_SHA} -> {sha(new)}, slot 0 -> {IMAGE+entry:#x}, {len(seen)} targets')


def check_host(old, new):
    # Reconstruct the preceding static link, check all external destinations,
    # then compare the verified, position-independent texture extension.
    import tex10 as t
    link = t.ln
    before=link.link(old,link.compile_receiver(link.ROOT/'host.c'),verbose=False)
    check_draw9_host(old,before)
    t.verify(before,new)
    require(new[t.ENTRY-t.BASE:t.ENTRY-t.BASE+t.NEW_BYTES]==t.assemble(),'ARM64 sources disagree')
    require(sha(new) == HOST12_SHA, 'expected World 12 host')
    print('Verified World 12 ARM64 host SHA256', HOST12_SHA)


def inspect_shim(data):
    pe = pefile.PE(data=data, fast_load=True)
    pe.parse_data_directories(directories=[0, 1])
    opt = pe.OPTIONAL_HEADER
    require(pe.FILE_HEADER.Machine == 0x14c and opt.Magic == 0x10b and pe.is_dll()
            and data[64:80] == b'Wine builtin DLL', 'expected a Wine i386 DLL')
    header = (opt.Subsystem, opt.SectionAlignment, opt.FileAlignment, opt.DllCharacteristics,
              pe.DIRECTORY_ENTRY_EXPORT.name)
    exports = {(x.name, x.ordinal, x.forwarder) for x in pe.DIRECTORY_ENTRY_EXPORT.symbols}
    sections = {s.Name.rstrip(b'\0'): s.get_data() for s in pe.sections}
    return header, exports, sections, pe.DIRECTORY_ENTRY_IMPORT


def check_shim(z, data):
    stock = z.read(SHIMS[0])
    require(sha(stock) == SHIM_SHA and z.read(SHIMS[1]) == stock, 'wrong original D3D9 DLLs')
    oh, oe, oc, _ = inspect_shim(stock)
    nh, ne, nc, imports = inspect_shim(data)
    require(oh == nh and oe == ne and len(ne) == 12, 'changed D3D9 PE header or export ABI')
    markers = (b'[nfsw-native6]', b'[nfsw-batch]', b'MADEIRA_NFSW_BATCH', b'[nfsw-stream8]',
               b'MADEIRA_NFSW_STREAM8', b'[nfsw-draw9]', b'MADEIRA_NFSW_DRAW9', b'MADEIRA_NFSW_CPU10',
               b'MADEIRA_NFSW_TEX10', b'[nfsw-timing10]', b'[nfsw-10]', b'[nfsw-vb11]', b'MADEIRA_NFSW_VB11',
               b'MADEIRA_NFSW_ARM12', b'MADEIRA_NFSW_MEASURE12', b'[nfsw-dispatch12]', b'[nfsw-arm12]')
    require(nc[b'.text'] and nc[b'.text'] != oc[b'.text'], 'unchanged D3D9 code')
    for marker in markers:
        require(marker in nc[b'.rdata'], f'missing World 12 D3D9 marker {marker!r}')
    providers = {n[len(WIN):].lower(): n for n in z.namelist() if n.startswith(WIN)}
    checked = 0
    for lib in imports:
        name = lib.dll.decode('ascii').lower()
        if name.startswith('api-ms-win-crt-'):
            name = 'ucrtbase.dll'
        require(name in providers, 'missing import provider ' + name)
        provider = pefile.PE(data=z.read(providers[name]), fast_load=True)
        provider.parse_data_directories(directories=[0])
        symbols = provider.DIRECTORY_ENTRY_EXPORT.symbols
        names = {s.name for s in symbols if s.name}
        ordinals = {s.ordinal for s in symbols}
        for imp in lib.imports:
            require(imp.name in names if imp.name is not None else imp.ordinal in ordinals,
                    f'unresolved {name} import {imp.name or imp.ordinal!r}')
            checked += 1
    print(f'D3D9 SHA256 {SHIM_SHA} -> {sha(data)}, {len(ne)} exports, {checked} imports')


def check_fex12(data):
    # verify_fex checks stock/control equivalence, ABI and all inherited FEX7 markers.
    pe = pefile.PE(data=data, fast_load=True)
    sections = {s.Name.rstrip(b'\0'): s.get_data() for s in pe.sections}
    for marker in (b'MADEIRA_NFSW_FEX11\0', b'[nfsw-fex11] app=nfsw.exe hot={} telemetry_off={} disk={}',
                   b'MADEIRA_NFSW_FEX12\0', b'[nfsw-fex12] app=nfsw.exe cached_l1={}'):
        require(marker in sections[b'.rdata'], f'missing World 12 FEX marker {marker!r}')


def world_plists(z, bundle, build):
    changes = {}
    for name, suffix in PLISTS.items():
        src = z.read(name)
        p = plistlib.loads(src)
        require((p['CFBundleIdentifier'], p['CFBundleVersion'], p['CFBundleShortVersionString'])
                == (bundle+suffix, build, VERSION), 'wrong bundle or version ' + name)
        p['CFBundleIdentifier'] = WORLD + suffix
        p['CFBundleVersion'] = BUILD
        if not suffix:
            p['CFBundleName'] = p['CFBundleDisplayName'] = 'Madeira World'
            p['MadeiraBuild'] = 'Madeira World 0.2.225 Rev 12'
            p['BGTaskSchedulerPermittedIdentifiers'] = [
                WORLD + item[len(bundle):] for item in p['BGTaskSchedulerPermittedIdentifiers']]
            # Same separate app identity as NFSW3. Leave the upstream URL
            # scheme with the original app and omit its developer service keys.
            for key in ('CFBundleURLTypes', 'MadeiraGetHelpKey', 'MadeiraSharedConfigsKey'):
                p.pop(key, None)
            require(p['MadeiraSigningAccountVersion'] == 1, 'missing signing support')
        elif bundle == OG:
            p['CFBundleDisplayName'] = 'World ' + p['CFBundleDisplayName']
        fmt = plistlib.FMT_BINARY if src.startswith(b'bplist') else plistlib.FMT_XML
        changes[name] = plistlib.dumps(p, fmt=fmt, sort_keys=False)
    return changes


def verify(z, out, expected):
    require(out.namelist() == z.namelist() and out.comment == z.comment, 'changed IPA layout')
    attrs = ('external_attr', 'internal_attr', 'compress_type', 'date_time', 'create_system',
             'create_version', 'extract_version', 'flag_bits', 'extra', 'comment')
    for src, dst in zip(z.infolist(), out.infolist()):
        n = dst.filename
        require(all(getattr(src, k) == getattr(dst, k) for k in attrs), 'changed ZIP metadata ' + n)
        with out.open(dst) as stream:
            require(stream_sha(stream) == expected[n], 'output hash mismatch ' + n)
    for name, suffix in PLISTS.items():
        p = plistlib.loads(out.read(name))
        require((p['CFBundleIdentifier'], p['CFBundleVersion'], p['CFBundleShortVersionString'])
                == (WORLD+suffix, BUILD, VERSION), 'output bundle mismatch ' + name)
        exe = name[:-len('Info.plist')] + p['CFBundleExecutable']
        mode = out.getinfo(exe).external_attr >> 16
        require(stat.S_ISREG(mode) and mode & 0o111, 'missing executable ' + exe)
        print(p['CFBundleIdentifier'], VERSION, BUILD)
    manifest = out.read(WIN + '.madeira-files.txt').decode().splitlines()
    require(len(manifest) == 740 and all(WIN+n in expected for n in manifest),
            'incomplete Wine i386 runtime')
    components = json.loads(out.read(APP+'runtime-build.json'))['components']
    total = 0
    for component in components.values():
        for rel, digest in component['files'].items():
            require(expected.get(APP+rel) == digest, 'runtime hash mismatch ' + rel)
            total += 1
    require(total == 910 and len(components) == 7, 'unexpected runtime manifest')
    print(f'Verified {len(expected)} ZIP entries, {len(manifest)} i386 files and {total} runtime hashes')


def pack(base, host, dll, control, fex, output):
    from test_fex7 import verify_fex, MEMBER
    require(not output.exists() and not output.is_symlink(), 'choose a new output file')
    with base.open('rb') as raw:
        digest = stream_sha(raw)
        require(digest in BASES, 'expected unmodified Nightly 225 OG')
        print('Base IPA SHA256', digest)
        with zipfile.ZipFile(raw) as z:
            require(len(z.infolist()) == len(set(z.namelist())) == 2841, 'incorrect ZIP inventory')
            require(APP+'_CodeSignature/CodeResources' not in z.namelist(), 'unexpected app signature')
            app, shim = host.read_bytes(), dll.read_bytes()
            check_host(z.read(MAIN), app)
            check_shim(z, shim)
            changes = world_plists(z, *BASES[digest])
            changes[MAIN] = app
            changes.update(dict.fromkeys(SHIMS, shim))
            replacement = fex.read_bytes()
            verify_fex(z, control.read_bytes(), replacement)
            check_fex12(replacement)
            changes[MEMBER] = replacement
            manifest = APP + 'runtime-build.json'
            data = json.loads(z.read(manifest))
            hashes = data['components']['windows']['files']
            rel = MEMBER[len(APP):]
            require(hashes[rel] == sha(z.read(MEMBER)), 'original WoW64 manifest mismatch')
            hashes[rel] = sha(replacement)
            changes[manifest] = (json.dumps(data, sort_keys=True, indent=2)+'\n').encode()
            changed=set(changes)
            del app,shim,replacement
            import gc
            gc.collect()
            expected = {}
            with output.open('xb') as target:
                try:
                    with zipfile.ZipFile(target, 'w') as out:
                        out.comment = z.comment
                        for info in z.infolist():
                            n = info.filename
                            if n in changes:
                                data=changes.pop(n)
                                expected[n]=sha(data)
                                out.writestr(copy.copy(info),data,compresslevel=5)
                                del data
                            else:
                                meta=copy.copy(info)
                                meta._compresslevel=5
                                digestor=hashlib.sha256()
                                with z.open(info) as inp, out.open(meta,'w') as fout:
                                    for chunk in iter(lambda:inp.read(2**19),b''):
                                        digestor.update(chunk)
                                        fout.write(chunk)
                                expected[n]=digestor.hexdigest()
                    target.flush()
                    require(not changes and len(changed)==8 and changed <= expected.keys(), 'missing replacements')
                    with zipfile.ZipFile(output) as out:
                        verify(z, out, expected)
                except BaseException:
                    target.close()
                    output.unlink()
                    raise
    with output.open('rb') as raw:
        print(output, output.stat().st_size, 'bytes SHA256', stream_sha(raw))
    print('Requires normal user signing before installation.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ('base', 'host', 'dll', 'control', 'fex', 'output'):
        parser.add_argument(arg, type=Path)
    pack(**vars(parser.parse_args()))
