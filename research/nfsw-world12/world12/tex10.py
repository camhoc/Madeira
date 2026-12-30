#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Link the texture budget for the exact Madeira 225 World12 host, before signing.
Input is produced by link_native.py. The regular DXMT budget gate remains
intact for all resources except already re-downloaded small managed mirrors
belonging to the explicitly negotiated WOW64 process. No load commands,
protection flags, ABI layouts or writable sections are edited.
"""
import argparse
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import link_native as ln

ROOT = Path(__file__).resolve().parent
HOST_HASH = '0931e36c12398f6a20b7da3b291ca6392844848a77d60d8ee5363cf3eb80baf6'
ASM_HASH = 'cfbe02286f76dc6dc275fb4b838bb17beda8ecbe33852f7bc572432dc8537c43'
BASE=0x100000000
ENTRY=0x103b2fec0
BUDGET=ENTRY+0x100
RECEIVER=0x103b2e250
TAG=0x106e1b850
SLOT=0x3cef5c0
NOTE=0x10251f9c8
DROP=0x10251f80c
SITE=NOTE+0xd0
NEW_BYTES=304
SYM=b'__ZN4dxmt14MTLD3D9Texture17noteLevelUploadedEj'
DROPSYM=b'__ZN4dxmt14MTLD3D9Texture10dropMirrorEv'
require=ln.require


def assemble():
    clang=Path(shutil.which(ln.compiler()) or ln.compiler()).resolve()
    linker=clang.with_name('ld.lld')
    with tempfile.TemporaryDirectory() as tmp:
        obj=Path(tmp)/'tex10.o'
        txt=Path(tmp)/'raw.bin'
        subprocess.run([clang,'-target','aarch64-none-elf','-c',ROOT/'tex10.S','-o',obj], check=True)
        subprocess.run([linker,'-m','aarch64elf','--no-relax',f'-Ttext={ENTRY:#x}',
                        f'--defsym=receiver={RECEIVER:#x}',f'--defsym=tag={TAG:#x}',
                        f'--defsym=resume={SITE+4:#x}','-e','tex10_init','--oformat=binary',
                        '-o',txt,obj],check=True)
        return txt.read_bytes()


def validate(before):
    require(ln.digest(before)==HOST_HASH, 'requires the exact unmodified linked ARM12 transport')
    cmd,segs,secs=ln.layout(before,2)
    require(segs[1]==(b'__TEXT',BASE,0x3b30000,0,0x3b30000,5),'unexpected code segment')
    require(segs[3]==(b'__DATA',0x103d8c000,0x3090000,0x3d8c000,0xe0000,3),'unexpected data segment')
    _,data,sz,_,fsize,_=segs[3]
    # The identifier is kept in an otherwise unused zero-initialized tail,
    # after __common and inside existing RW vmsize. Access is atomic.
    require(max(s[2]+s[3] for s in secs if s[1]==b'__DATA')==TAG and
            data+fsize<TAG and TAG%8==0 and TAG+8<=data+sz,'no space for window tag')
    require(max(s[2]+s[3] for s in secs if s[1]==b'__TEXT')<=RECEIVER and
            RECEIVER<ENTRY and ENTRY%16==0 and ENTRY+NEW_BYTES<=BASE+segs[1][2]
            and not any(before[ENTRY-BASE:segs[1][2]]),'texture extension overlaps code')
    syms=ln.symbols(before,cmd,{SYM,DROPSYM,ln.TABLE})
    require(syms[SYM]==(NOTE,1) and syms[DROPSYM]==(DROP,1) and
            syms[ln.TABLE][0]==BASE+SLOT,'wrong DXMT functions')
    require(ln.get(before,SITE-BASE,'I')[0]==0x52a04008 and
            ln.digest(before[NOTE-BASE:NOTE-BASE+0x1d4])==
            'f7755608f134572a8c4ac8f6d87b65456a83a2884260142ba1f2e069a3a259e4',
            'unrecognized budget logic')
    old=ln.check_chain(before,cmd,segs,2,SLOT)
    require((old & ln.MASK36)==RECEIVER,'wrong D3D9 startup slot')
    return old


def branch(src,dst):
    delta=dst-src
    require(delta%4==0 and -(1<<27)<=delta<(1<<27),'branch range')
    return 0x14000000 | ((delta>>2)&0x3ffffff)


def verify(before,after):
    old=validate(before)
    require(len(before)==len(after),'image size changed')
    actual=ln.check_chain(after,*ln.layout(after,2)[:2],2,SLOT)
    require(actual==((old & ~ln.MASK36) | ENTRY),'unexpected rebase')
    require(ln.get(after,SITE-BASE,'I')[0]==branch(SITE,BUDGET),'bad budget edge')
    code=after[ENTRY-BASE:ENTRY-BASE+NEW_BYTES]
    require(ln.digest(code)==ASM_HASH,'unexpected extension')
    require(ln.get(code,0x100,'I')[0]==0x52a04008 and
            ln.get(code,NEW_BYTES-4,'I')[0]==branch(ENTRY+NEW_BYTES-4,SITE+4),'bad resume edge')
    cursor=0
    a,b=memoryview(before),memoryview(after)
    for address,length in ((SITE-BASE,4),(ENTRY-BASE,NEW_BYTES),(SLOT,8)):
        require(cursor<=address and a[cursor:address]==b[cursor:address],'unexpected edit')
        cursor=address+length
    require(a[cursor:]==b[cursor:],'unexpected edit after WoW64 dispatch slot')


def link(before,code):
    old=validate(before)
    require(len(code)==NEW_BYTES and ln.digest(code)==ASM_HASH,'unexpected assembly output')
    after=bytearray(before)
    after[ENTRY-BASE:ENTRY-BASE+len(code)]=code
    struct.pack_into('<Q',after,SLOT,(old & ~ln.MASK36) | ENTRY)
    struct.pack_into('<I',after,SITE-BASE,branch(SITE,BUDGET))
    verify(before,after)
    return after


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',type=Path)
    p.add_argument('output',type=Path)
    args=p.parse_args()
    require(not args.output.exists() and not args.output.is_symlink(),'choose a fresh output')
    image=link(args.input.read_bytes(),assemble())
    with args.output.open('xb') as f:
        f.write(image)
    args.output.chmod(args.input.stat().st_mode & 0o777)
    print(f'Texture budget: verified ARM12 receiver + {NEW_BYTES} ARM64 bytes at {ENTRY:#x}, '
          f'one branch at {SITE:#x}, slot 0 rebase at {BASE+SLOT:#x}. No other bytes changed.')
    print('Cold ceiling 32 MiB. Re-downloaded eligible resources in the selected window use an 80 MiB total ceiling.')
    print('Tuned host SHA256',ln.digest(image))


if __name__=='__main__':
    main()
