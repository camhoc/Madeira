#!/usr/bin/env python3
"""Compare unsigned Madeira World 11 and World 12 packages before personal signing."""
import json
import plistlib
import sys
import zipfile
from hashlib import sha256
from pathlib import Path

WORLD11_SHA = '6236598de03a1c68850098502301aff6dce2c65860a36b5ab14e0cf2247a857e'
HOST_SHA = '36e220f30100b6daf3d1c26789778ba83f7416125bed4146e109c1015df78f78'
FEX11_SHA = '8ada7b959705037cb695eceb5f2bd4356178a9a940f24da8723b82061e7a523d'
prefix = 'Payload/Madeira.app/'
host = prefix + 'Madeira'
dll = prefix + 'aarch64-windows/xtajit.dll'
db = prefix + 'runtime-build.json'
shim = prefix + 'i386-windows/d3d9.dll'
twin = prefix + 'i386-windows/d3d9shim.dll'
plists = {prefix + s + 'Info.plist' for s in ('', 'PlugIns/MadeiraJITHelper.appex/', 'PlugIns/MadeiraMemoryHost.appex/')}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(f):
    m = sha256()
    for block in iter(lambda: f.read(2**20), b''):
        m.update(block)
    return m.hexdigest()


def hashes(archive):
    result = {}
    for member in archive.infolist():
        with archive.open(member) as f:
            result[member.filename] = digest(f)
    return result


def verify(old, new):
    require(old.namelist() == new.namelist() and len(set(new.namelist())) == len(new.namelist()) == 2841,
            'unexpected archive inventory')
    before, after = hashes(old), hashes(new)
    diff = {name for name in before if before[name] != after[name]}
    expected = {host, shim, twin, dll, db} | plists
    require(diff == expected, f'unexpected or missing changes {sorted(diff ^ expected)}')
    require(before[host] == HOST_SHA and after[host] == '9130593cfd274814b7d6ffaa6b35eed02c8a3c7ccc969484921d529644c1ffde', 'unexpected ARM64 host')
    require(before[dll] == FEX11_SHA, 'wrong World 11 FEX binary')
    require(after[shim] == after[twin], 'D3D9 DLLs differ')
    d3d9, fex = new.read(shim), new.read(dll)
    for marker in (b'[nfsw-stream8]', b'[nfsw-draw9]', b'[nfsw-10]', b'MADEIRA_NFSW_CPU10',
                   b'MADEIRA_NFSW_TEX10', b'[nfsw-timing10]', b'[nfsw-vb11]', b'MADEIRA_NFSW_VB11',
               b'MADEIRA_NFSW_ARM12', b'MADEIRA_NFSW_MEASURE12', b'[nfsw-dispatch12]', b'[nfsw-arm12]'):
        require(marker in d3d9, f'missing D3D9 marker {marker!r}')
    for marker in (b'[nfsw-fex7]', b'MADEIRA_NFSW_FEX\0', b'fixed_l1=', b'dynamic_l1=', b'prev_used_bytes=',
                   b'host_bytes_total=', b'MADEIRA_NFSW_FEX11\0', b'[nfsw-fex11] app=nfsw.exe hot={} telemetry_off={} disk={}',
                   b'MADEIRA_NFSW_FEX12\0', b'[nfsw-fex12] app=nfsw.exe cached_l1={}'):
        require(marker in fex, f'missing FEX marker {marker!r}')
    for name in plists:
        p = plistlib.loads(old.read(name))
        p['CFBundleVersion'] = '225.12'
        if name == prefix + 'Info.plist':
            p['MadeiraBuild'] = 'Madeira World 0.2.225 Rev 12'
        require(p == plistlib.loads(new.read(name)), 'unexpected plist changes ' + name)
    manifest = json.loads(old.read(db))
    files = manifest['components']['windows']['files']
    rel = dll[len(prefix):]
    require(files[rel] == before[dll], 'wrong World 11 FEX manifest hash')
    files[rel] = after[dll]
    require(manifest == json.loads(new.read(db)), 'unexpected runtime manifest or FEX hash')
    print('PASS CRC and SHA of all 2841 members vs released World 11. Verified both ARM64 hosts.')
    print('Only the ARM64 host, D3D9 pair, FEX, its runtime manifest and three version records changed.')
    print('D3D9 SHA256', after[shim])
    print('FEX SHA256', after[dll])


if __name__ == '__main__':
    src, dst = map(Path, sys.argv[1:])
    with src.open('rb') as f:
        require(digest(f) == WORLD11_SHA, 'expected unsigned Madeira World 11 as baseline')
    with zipfile.ZipFile(src) as old, zipfile.ZipFile(dst) as new:
        verify(old, new)
