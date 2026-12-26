#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Replay World 12 in a separate scratch tree. No downloads or IPA creation."""
from argparse import ArgumentParser
from hashlib import file_digest
from pathlib import Path
import os
import shutil
from hashlib import sha256
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
W = HERE / 'world12'
INTEGRATION = HERE / 'integration'
BASE = 'Madeira 0.2.225 source/Madeira/'
EXPECTED = 'e2f90c1e93ef846b7b145290fc77f1b9b2d27ec789d8cf38822a3777116c6935'


def run(args, cwd):
    env = os.environ.copy()
    env['GIT_CEILING_DIRECTORIES'] = str(cwd.parent)
    for k in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'PYTHONOPTIMIZE'):
        env.pop(k, None)
    subprocess.run(args, cwd=cwd, env=env, check=True)


def apply(tree, patches):
    for p in patches:
        cmd = ['git','apply','--whitespace=nowarn']
        run([*cmd,'--check',p],tree)
        run([*cmd,p],tree)


def files(folder):
    return {f.relative_to(folder):f.read_bytes() for f in folder.rglob('*') if f.is_file()}


def hashes(group):
    expected = {}
    for entry in (HERE/(group+'.sha256')).read_text().splitlines():
        digest, name = entry.split('  ', 1)
        rel = Path(name)
        if rel.is_absolute() or '..' in rel.parts or rel in expected:
            raise ValueError('Unexpected path in manifest')
        expected[rel] = digest
    return expected


def same(actual, group):
    a = {k:sha256(v).hexdigest() for k,v in files(actual).items()}
    b = hashes(group)
    if a != b:
        raise ValueError('Tree mismatch: '+str([str(k) for k in a.keys()|b.keys() if a.get(k)!=b.get(k)]))


def snapshot(out, dx, fex):
    if out.exists() or out.is_relative_to(HERE):
        raise ValueError('Choose a new directory outside the experiment')
    # Copy only the tracked kit files. Never copy logs or build products.
    with tempfile.TemporaryDirectory() as work:
        kit = Path(work)/'kit'
        for row in (HERE/'SHA256SUMS').read_text().splitlines():
            digest, name = row.split('  ', 1)
            p = HERE/name
            if (not p.resolve().is_relative_to(HERE) or '..' in Path(name).parts or
                    Path(name).is_absolute() or sha256(p.read_bytes()).hexdigest() != digest):
                raise ValueError('Kit content mismatch')
            (kit/name).parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(p, kit/name)
        w = kit/'world12'
        shutil.copytree(dx/'src/d3d9shim', w/'d3d9shim')
        shutil.copytree(fex, w/'changes-fex')
        (w/'changes').mkdir()
        for name in hashes('changes'):
            shutil.copyfile(w/'d3d9shim'/name, w/'changes'/name)
        same(w/'changes', 'changes')
        shutil.copyfile(HERE/'SHA256SUMS',kit/'SHA256SUMS')
        shutil.copytree(kit, out)
    print('Exported the 225 source kit with all three reference trees',flush=True)


def verify(source, out, export):
    with source.open('rb') as f:
        if file_digest(f,'sha256').hexdigest()!=EXPECTED:
            raise ValueError('Use the exact original 225 OG source ZIP')
    dx = out/'dxmt'
    fex = out/'FEX'
    paths = {('FEX/'+p.as_posix()) for p in hashes('changes-fex')}
    with zipfile.ZipFile(source) as z:
        for entry in z.infolist():
            if entry.is_dir() or not entry.filename.startswith(BASE):
                continue
            name = entry.filename[len(BASE):]
            if not name.startswith(('dxmt/src/d3d9/','dxmt/src/d3d9shim/','dxmt/include/native/')) and name not in paths:
                continue
            dest = out/name
            if not dest.resolve().is_relative_to(out):
                raise ValueError('Unexpected source path')
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(z.read(entry))
    guest = sorted((HERE/'dxmt').glob('*.patch'))
    extra = sorted(INTEGRATION.glob('*.patch'))
    if [int(p.name[:4]) for p in guest+extra] != list(range(1,17)):
        raise ValueError('Missing or unexpected patch')
    apply(dx,guest)
    same(dx/'src/d3d9shim','d3d9shim')
    print('PASS 14 changes reproduce all 32 archived guest files',flush=True)
    apply(fex,[W/f'fex{i}.patch' for i in [7,11,12]])
    same(fex,'changes-fex')
    print('PASS three FEX patches reproduce the 11 archived changed files',flush=True)
    if export:
        snapshot(export, dx, fex)
    apply(dx,extra)
    gen = dx/'src/d3d9shim/gen_d3d9_thunks.py'
    command = [sys.executable,'-B',gen,'--root']
    run([*command,out,'--check'],dx)
    with tempfile.TemporaryDirectory() as fresh:
        run([*command,fresh],dx)
        run([*command,fresh,'--check'],dx)
        outputs=files(Path(fresh))
        if len(outputs)!=7 or any((out/p).read_bytes()!=body for p,body in outputs.items()):
            raise ValueError('Regeneration mismatch')
    cc = os.environ.get('CC','gcc')
    flags=[cc,'-std=c11','-O2','-fPIE','-Wno-attributes','-DNOMINMAX',
           '-Iinclude/native/windows','-Iinclude/native/directx','-Isrc/d3d9shim','-Isrc/d3d9/unix']
    ios=['-DDXMT_IOS=1','-DDXMT_NATIVE=1','-DDXMT_MADEIRA=1','-DDXMT_PAGE_SIZE=4096']
    with tempfile.TemporaryDirectory() as binaries:
        tmp=Path(binaries)
        for target in [[],ios]:
            run([*flags,*target,'-c','src/d3d9/unix/d3d9_unix_table.c','-o',tmp/'table.o'],dx)
        run([*flags,*ios,'-pie',INTEGRATION/'test-native.c','-o',tmp/'check'],dx)
        run([tmp/'check'],dx)
    test = INTEGRATION/'test-texture.py'
    if not test.is_file():
        raise ValueError("Missing texture test")
    run([sys.executable,'-B',test,dx],dx)
    print('PASS patch application, source fidelity, regeneration and native host checks',flush=True)


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('--keep',type=Path,help='New directory for the patched source subset')
    parser.add_argument('--export',type=Path,help='New external directory with the original 225 source snapshots')
    args=parser.parse_args()
    export=args.export.resolve() if args.export else None
    if export and args.keep and (export.is_relative_to(args.keep.resolve()) or
                                 args.keep.resolve().is_relative_to(export)):
        parser.error('Choose separate --keep and --export directories')
    if args.keep:
        args.keep.mkdir()
        verify(args.source,args.keep.resolve(),export)
    else:
        with tempfile.TemporaryDirectory() as work:
            verify(args.source,Path(work).resolve(),export)


if __name__=='__main__':
    main()
