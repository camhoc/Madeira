#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Build the patched 225 i386 guest with local LLVM-MinGW and Wine dependencies.

No downloads or packaging. The final digest includes all bytes except the
two PE timestamps. Supplying --ipa also checks both archived guest copies.
"""
import argparse
import hashlib
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import zipfile


WORLD12 = "b7384314d30b0278d3c7f537b0a77239a29fe202d95f9ad744add9c164a7100a"
NORMALIZED = "6c03f988ef81dc8554ff11a41d16f264fc78fa5c5572e1450c3a2b073bbd032a"
MODULES = "main object custom window fpu arena lock thunks".split()
COPIES = ("d3d9shim.dll", "d3d9.dll")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def inspect(data):
    """Validate the expected PE32 layout before masking two timestamp fields."""
    def u32(offset):
        return struct.unpack_from("<I", data, offset)[0]

    pe = u32(60)
    if data[:2] != b"MZ" or data[pe:pe+6] != b"PE\0\0L\x01":
        raise SystemExit("Expected an i386 PE image")
    opt = pe + 24
    count, opt_size = struct.unpack_from("<H12xH", data, pe + 6)
    if data[opt:opt+2] != b"\x0b\x01" or u32(opt+92) < 7 or opt_size < 152:
        raise SystemExit("Expected PE32 with a debug data directory")
    debug_rva, debug_size = struct.unpack_from("<II", data, opt + 96 + 6*8)
    if debug_size != 28:
        raise SystemExit("Expected a single debug directory entry")
    debug = code = None
    for i in range(count):
        off = opt + opt_size + 40*i
        name, _, rva, size, raw = struct.unpack_from("<8sIIII", data, off)
        if name.rstrip(b"\0") == b".text":
            code = data[raw:raw+size]
        if rva <= debug_rva and debug_rva + debug_size <= rva + size:
            debug = raw + debug_rva - rva
    if not code or debug is None or u32(debug + 12) != 2:
        raise SystemExit("Expected .text and a CodeView debug directory")
    offsets = (pe + 8, debug + 4)
    if offsets != (0x80, 0x33004):
        raise SystemExit(f"Unexpected World 12 timestamp offsets {offsets}")
    masked = bytearray(data)
    for off in offsets:
        masked[off:off+4] = bytes(4)
    return bytes(masked), sha(code)


def build(dxmt, llvm, wine, out):
    src = dxmt / "src/d3d9shim"
    compiler = llvm / "bin/i686-w64-mingw32-clang"
    strip = llvm / "bin/i686-w64-mingw32-strip"
    winebuild = wine / "tools/winebuild/winebuild"
    libs = [wine / "libs/winecrt0/i386-windows/libwinecrt0.a",
            wine / "dlls/ntdll/i386-windows/libntdll.a"]
    for path in [compiler, strip, winebuild, *libs, src / "d3d9.def"]:
        if not path.is_file():
            raise SystemExit(f"Missing build dependency {path}")
    out.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory(dir=out) as name:
        work = Path(name)
        env = dict(os.environ, TMPDIR=name, PATH=str(llvm / "bin") + os.pathsep + os.environ["PATH"])

        def run(*cmd):
            subprocess.run(cmd, check=True, cwd=work, env=env)

        run(compiler, "--version")
        # Match the release target and object order in the 225 Meson build.
        objects = []
        for module in MODULES:
            source = f"d3d9shim_{module}.c"
            obj = source + ".obj"
            run(compiler, "-I", src, "-DNDEBUG", "-D_FILE_OFFSET_BITS=64",
                "-Wall", "-Wextra", "-O3", "-DDXMT_IOS=1", "-Wimplicit-fallthrough",
                "-Wno-missing-field-initializers", "-Wno-unused-parameter",
                "-Wno-cast-function-type", "-Wno-unused-private-field",
                "-Wno-microsoft-exception-spec", "-Wno-extern-c-compat",
                "-Wno-unused-const-variable", "-Wno-missing-braces", "-fblocks",
                f"-fmacro-prefix-map={dxmt}/=", "-msse", "-msse2", "-msse3",
                "-mfpmath=sse", "-DNOMINMAX", "-D_WIN32_WINNT=0xa00",
                "-flto", "-o", obj, "-c", src / source)
            objects.append(obj)
        run(compiler, "-o", COPIES[0], *objects, "-Wl,-O1", "-shared", src / "d3d9.def",
            "-Wl,--start-group", "-Wl,--out-implib=d3d9shim.dll.a", "-static",
            "-Wl,--file-alignment=4096", "-Wl,--enable-stdcall-fixup", "-Wl,--kill-at",
            "-flto", *libs, "-lkernel32", "-luser32", "-lgdi32", "-lwinspool",
            "-lshell32", "-lole32", "-loleaut32", "-luuid", "-lcomdlg32",
            "-ladvapi32", "-Wl,--end-group")
        run(winebuild, "--builtin", COPIES[0])
        run(strip, "-o", out / COPIES[0], COPIES[0])
    data = (out / COPIES[0]).read_bytes()
    (out / COPIES[1]).write_bytes(data)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dxmt", type=Path, help="DXMT root after patches 0001 through 0014")
    parser.add_argument("llvm", type=Path, help="extracted LLVM-MinGW root containing bin/")
    parser.add_argument("wine", type=Path, help="prepared Wine 225 i386 build tree")
    parser.add_argument("out", type=Path, help="new directory for both guest DLLs")
    parser.add_argument("--ipa", type=Path, help="optional original World 12 IPA, read only")
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Choose a new output directory")
    built = build(args.dxmt.resolve(), args.llvm.resolve(), args.wine.resolve(), args.out.resolve())
    normalized, text_hash = inspect(built)
    print(f"Built {len(built)} bytes, SHA-256 {sha(built)}")
    print(f".text SHA-256 {text_hash}")
    print(f"Timestamp-normalized SHA-256 {sha(normalized)}")
    if sha(normalized) != NORMALIZED:
        raise SystemExit("Drift from the archived World 12 guest outside the two PE timestamps")
    if args.ipa:
        with zipfile.ZipFile(args.ipa) as archive:
            for filename in COPIES:
                path = "Payload/Madeira.app/i386-windows/" + filename
                reference = archive.read(path)
                if sha(reference) != WORLD12 or inspect(reference)[0] != normalized:
                    raise SystemExit(f"World 12 reference mismatch in {path}")
                diff = [hex(i) for i, (a, b) in enumerate(zip(built, reference)) if a != b]
                print(f"{filename} differing byte offsets {diff}")
    print("PASS  All bytes match World 12 outside the two PE timestamps")


if __name__ == "__main__":
    main()
