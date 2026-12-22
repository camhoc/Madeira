# Rebuilding the World 12 i386 guest on Linux

Use the Madeira 0.2.225 OG DXMT source after patches 0001 through 0014. Optional patch 0015 regenerates the same C. This script directly builds the eight translation units of the release target and checks the resulting DLL. It needs Python 3.8 or later, LLVM-MinGW 20260421 UCRT for Linux x86_64 (Clang 22.1.4) and the configured 225 Wine i386 build tree. The original World 12 `rebuild.sh` records the toolchain archive hash and Wine configuration.

If the Wine tree is configured but its libraries are missing, build these three targets first. Set `WINE_BUILD` to the build directory, `LLVM` to the extracted toolchain root and `DXMT` to the patched DXMT root.

```sh
export PATH="$LLVM/bin:$PATH"
make -C "$WINE_BUILD" -j4 tools/winebuild/winebuild \
    libs/winecrt0/i386-windows/libwinecrt0.a \
    dlls/ntdll/i386-windows/libntdll.a
```

Choose a new output directory. The script checks a pinned digest even without an IPA. Add `--ipa /path/to/Madeira-World-12.ipa` to compare both archived i386 copies directly.

```sh
python3 -B rebuild-guest.py "$DXMT" "$LLVM" "$WINE_BUILD" guest-out
```

## Verification on the patched 225 tree

A fresh compile with 0015 applied produced identical copies named `d3d9shim.dll` and `d3d9.dll`, each 241,664 bytes. Against both files in the original World 12 IPA, the only differing bytes in this run were at offsets `0x80`, `0x81`, `0x33004` and `0x33005`. The comparison zeroes the two four-byte PE timestamps in memory and leaves the files intact. It includes the CodeView GUID. Single-bit changes in the code and GUID were each detected in negative tests.

| SHA-256 input | Digest |
| --- | --- |
| Original i386 DLL in World 12 | `b7384314d30b0278d3c7f537b0a77239a29fe202d95f9ad744add9c164a7100a` |
| Either DLL after masking timestamps | `6c03f988ef81dc8554ff11a41d16f264fc78fa5c5572e1450c3a2b073bbd032a` |
| Raw `.text` section including padding | `99f307eaf55a1c57cc136b43037e957d200fdbbf07db9d3682a2fecea957cd84` |

This checks the guest binary only. A different toolchain can produce a different digest. Runtime rendering, the ARM64 receiver and performance require separate tests.

### Reproducing the linker input

The two import libraries in the matching Wine build had these SHA-256 digests.

```text
e86f35530f0d63cad30b1d874ed084d050f8ee692d97c88c35042d196f5cd50c  libs/winecrt0/i386-windows/libwinecrt0.a
cc3552f66fce5a08c3481fb5e437be7123e17ec835f1e2781bada1bb26ce7a64  dlls/ntdll/i386-windows/libntdll.a
```

An alternate local Wine build produced identical executable code with a different CodeView identifier. The strict check correctly reported the difference. Preserve the two timestamp exceptions only. Inspect any other difference before treating a rebuilt binary as a match.
