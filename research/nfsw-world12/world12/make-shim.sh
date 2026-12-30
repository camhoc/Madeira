#!/usr/bin/env bash
# Build the Nightly 225 i386 D3D9 shim only, on Linux.
# The Metal build adapter below is unused by this target.
set -euo pipefail
cd "$(dirname "$0")"
if [[ -f build-env ]]; then . ./build-env; fi
export W="$PWD"
T="$PWD/dx-tools"
X="$PWD/dx-build"
B="$PWD/wine-build"
TC="$PWD/llvm/bin"
D="$PWD/src/dxmt"
mkdir -p "$T/bin" "$X"
if [[ ! -x "$T/bin/meson" || ! -x "$T/bin/ninja" || ! -f "$T/pefile.py" ]]; then
    python3 -m pip install --no-cache-dir --target "$T" --upgrade meson==1.10.1 ninja==1.13.0 pefile==2024.8.26
fi
export PATH="$T/bin:$TC:$PATH" PYTHONPATH="$T${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONDONTWRITEBYTECODE=1
if [[ ! -f "$B/Makefile" ]]; then echo "Configure i386 Wine in $B first"; exit 1; fi
make -C "$B" -j"${JOBS:-4}" tools/winebuild/winebuild libs/winecrt0/i386-windows/libwinecrt0.a dlls/ntdll/i386-windows/libntdll.a dlls/dbghelp/i386-windows/libdbghelp.a
# On Linux this adapter can only supply the unchanged upstream dxmt_command shader.
# It will stop instead of substituting a shader when the input differs.
cat > "$T/bin/xcrun" <<'PY'
#!/usr/bin/env python3
from pathlib import Path
import hashlib,sys,os,zipfile,struct
a=sys.argv
def sha(x): return hashlib.sha256(x).hexdigest()
dest=Path(a[a.index('-o')+1])
if a[1:4] == ['-sdk','macosx','metal'] and dest.name=='dxmt_command.air':
    src=Path(a[a.index('-c')+1])
    header=src.with_name('dxmt_command_constants.hpp')
    if sha(src.read_bytes())!='61d19bd1da3b5c9f804d4784264a02783732aa122d31290d3f75a1050b007608' or sha(header.read_bytes())!='6145cddd7ea3885c1885f1920768c6843655ca178647924a527f91f717ac57d9':
        raise SystemExit('Changed Metal source: build using Xcode instead')
    # This file is a build marker, never used as AIR by any compiler.
    dest.write_text('Unmodified Madeira 225 shader: reuse compiled library\n')
elif a[1:4] == ['-sdk','macosx','metallib'] and dest.name=='dxmt_command.metallib':
    with zipfile.ZipFile(Path(os.environ['W'])/'original.ipa') as z:
        d=z.read('Payload/Madeira.app/i386-windows/d3d9-emulated.dll')
    if sha(d)!='683ce5de93137740b8dda9e35b04fad9edd660a9479c05b517750bf5e66bf7b0':
        raise SystemExit('Not the expected Nightly 225 DXMT')
    pos=d.index(b'MTLB\x01\x80')
    n=struct.unpack_from('<Q',d,pos+16)[0]
    lib=d[pos:pos+n]
    if sha(lib)!='3f6c205c0ede6060646e4a1a4f6bee41c9c0cfadd3688f6144a453acac4210b3':
        raise SystemExit('Unexpected Metal library')
    dest.write_bytes(lib)
else:
    raise SystemExit(f'Cannot compile {a} on Linux')
PY
cat > "$T/bin/xxd" <<'PY'
#!/usr/bin/env python3
from pathlib import Path
import sys
a=sys.argv
if len(a)!=6 or a[1:4]!=['-n','dxmt_command','-i']: raise SystemExit(a)
d=Path(a[4]).read_bytes()
with Path(a[5]).open('w') as f:
    f.write('unsigned char dxmt_command[] = {\n')
    for i in range(0,len(d),16):
        f.write('  '+','.join('0x%02x'%x for x in d[i:i+16])+',\n')
    f.write('};\nunsigned int dxmt_command_len = %d;\n'%len(d))
PY
chmod +x "$T/bin/xcrun" "$T/bin/xxd"
cat > "$T/i386.ini" <<EOF
[binaries]
c = '$TC/i686-w64-mingw32-clang'
cpp = '$TC/i686-w64-mingw32-clang++'
ar = '$TC/i686-w64-mingw32-ar'
strip = '$TC/i686-w64-mingw32-strip'
windres = '$TC/i686-w64-mingw32-windres'
dlltool = '$TC/i686-w64-mingw32-dlltool'
[properties]
needs_exe_wrapper = true
[host_machine]
system = 'windows'
cpu_family = 'x86'
cpu = 'i686'
endian = 'little'
EOF
# Meson uses git describe for DXMT_VERSION. The source bundle supplies that exact
# revision in SOURCE-INFO.txt instead of including Git objects.
cat > "$T/bin/git" <<'GIT'
#!/usr/bin/env bash
if [[ "$*" == "describe --always" && -f "$W/src/../SOURCE-INFO.txt" ]]; then
    awk '$2=="dxmt" {print substr($1,1,7)}' "$W/src/../SOURCE-INFO.txt"
    exit
fi
exec /usr/bin/git "$@"
GIT
chmod +x "$T/bin/git"
if [[ ! -f "$X/build.ninja" ]]; then
    meson setup --cross-file "$T/i386.ini" --buildtype release -Dwine_build_path="$B" -Dwine_builtin_dll=true -Dbuild_macos_bridge=false "$X" "$D"
fi
ninja -C "$X" -j"${JOBS:-4}" src/d3d9shim/d3d9shim.dll.postproc
"$TC/i686-w64-mingw32-strip" -o "$X/d3d9shim.dll" "$X/src/d3d9shim/d3d9shim.dll"
cp "$X/d3d9shim.dll" "$X/d3d9.dll"
python3 - "$@" <<'CHECK_DXMT'
# Check the PE build in memory, never edit timestamps or build IDs in the DLLs.
import hashlib, sys, zipfile
from pathlib import Path
import pefile
modified = sys.argv[1:] == ['--modified']
if not modified and sys.argv[1:]:
    raise SystemExit('usage: dx-build-repro.sh [--modified]')
prefix = 'Payload/Madeira.app/i386-windows/'
def sha(data):
    return hashlib.sha256(data).hexdigest()
def inspect(data):
    pe = pefile.PE(data=data, fast_load=True)
    pe.parse_data_directories(directories=[0, 1, 6])
    opt = pe.OPTIONAL_HEADER
    hdr = (pe.FILE_HEADER.Machine, opt.Magic, opt.Subsystem,
           opt.SectionAlignment, opt.FileAlignment, opt.DllCharacteristics,
           pe.DIRECTORY_ENTRY_EXPORT.name, data[64:80])
    imports = {(lib.dll.lower(), item.name, item.ordinal)
               for lib in pe.DIRECTORY_ENTRY_IMPORT for item in lib.imports}
    exports = {(x.name, x.ordinal, x.forwarder) for x in pe.DIRECTORY_ENTRY_EXPORT.symbols}
    norm = bytearray(data)
    for record in [pe.FILE_HEADER] + [e.struct for e in pe.DIRECTORY_ENTRY_DEBUG]:
        pos = record.get_field_absolute_offset('TimeDateStamp')
        norm[pos:pos+4] = bytes(4)
    for entry in pe.DIRECTORY_ENTRY_DEBUG:
        pos = entry.struct.PointerToRawData
        if entry.struct.Type == 2 and data[pos:pos+4] == b'RSDS':
            norm[pos+4:pos+20] = bytes(16)
    code = next(s.get_data() for s in pe.sections if s.Name.rstrip(b'\0') == b'.text')
    return hdr, imports, exports, norm, code

with zipfile.ZipFile('original.ipa') as z:
    names = {path[len(prefix):].lower().encode('ascii'):path for path in z.namelist()
             if path.startswith(prefix)}
    for name in ['d3d9shim.dll', 'd3d9.dll']:
        old = z.read(prefix + name)
        new = (Path('dx-build') / name).read_bytes()
        oh, oi, oe, on, oc = inspect(old)
        nh, ni, ne, nn, nc = inspect(new)
        if oh != nh or oe != ne:
            raise SystemExit(f'{name}: changed PE header or export table')
        if not modified and (oi != ni or on != nn):
            raise SystemExit(f'{name}: unexpected differences against official Nightly 225')
        if modified:
            assert b'[nfsw-native6]' in new and nc!=oc
            assert all(dll in (b'ntdll.dll',b'kernel32.dll') and sym in (b'__wine_dbg_output',b'GetModuleFileNameW',b'QueryPerformanceCounter',b'QueryPerformanceFrequency') or (dll,sym)==(b'ntdll.dll',b'memcmp') for dll,sym,_ in ni - oi), ni - oi
        for dll, sym, ordinal in ni - oi:
            if dll.startswith((b'api-ms-win-', b'ext-ms-win-')):
                print(f'{name}: additional Windows API set import {dll!r} {sym!r}')
                continue
            if dll not in names:
                raise SystemExit(f'{name}: new DLL not present in the IPA: {dll!r}')
            lib = pefile.PE(data=z.read(names[dll]), fast_load=True)
            lib.parse_data_directories(directories=[0])
            if not any((sym is not None and sym == x.name) or (ordinal is not None and ordinal == x.ordinal)
                       for x in lib.DIRECTORY_ENTRY_EXPORT.symbols):
                raise SystemExit(f'{name}: missing import {dll!r} {sym!r} {ordinal}')
        print(f'{name}: imports={len(ni)}, exports={len(ne)}, .text identical={oc == nc}, '
              f'same except timestamps and debug GUID={on == nn}, SHA-256={sha(new)}')
    if Path('dx-build/d3d9shim.dll').read_bytes() != Path('dx-build/d3d9.dll').read_bytes():
        raise SystemExit('The two shim copies differ')
CHECK_DXMT
