#!/usr/bin/env bash
# Build and test the i386 and ARM64 halves of Madeira World 12.
set -euo pipefail
cd "$(dirname "$0")"
[[ -d changes-fex ]] || { echo "Use a clean kit exported with check.py --export" >&2; exit 1; }
[[ "$PWD" != *" "* ]] || { echo "Use a directory without spaces."; exit 1; }
for entry in src nightly225 wine-build dx-build control modified d3d9.dll Madeira.base Madeira.linked Madeira.tuned Madeira-World-12.ipa; do
  if [[ -e "$entry" || -L "$entry" ]]; then echo "Use a fresh extraction. Found $entry"; exit 1; fi
done
get_checked(){
  local path="$1" digest="$2" url="$3"
  if [[ ! -s "$path" ]]; then
    curl -fsSL --retry 3 "$url" -o "$path.partial"
    mv "$path.partial" "$path"
  fi
  printf '%s  %s\n' "$digest" "$path" | sha256sum -c
}
up=https://github.com/camhoc/Madeira/releases/download/0.2.225-og
get_checked nightly.zip e2f90c1e93ef846b7b145290fc77f1b9b2d27ec789d8cf38822a3777116c6935 "$up/Madeira.Nightly.0.2.225.og.source.zip"
get_checked original.ipa d387d2f352ae518812546bea36a9ef864d3481102fbd3b23db2648fc40241ec6 "$up/Madeira.Nightly.225.og.ipa"
get_checked llvm.tar.xz f8b8cce779affeab47bcaec6ce6e9e768b166094a366123ef64b2d0b389cc121 https://github.com/mstorsjo/llvm-mingw/releases/download/20260421/llvm-mingw-20260421-ucrt-ubuntu-22.04-x86_64.tar.xz
mkdir -p llvm deps
tar -xJf llvm.tar.xz --strip-components=1 -C llvm
pool=https://deb.debian.org/debian/pool/main
get_checked deps/bison.deb ce6eb1f7aad18850e32d223a68f54bcbe756d74f138c8ec5460ad9d220f4d335 "$pool/b/bison/bison_3.8.2+dfsg-1+b2_amd64.deb"
get_checked deps/flex.deb 75f963765232c356d0a2fb70e780dfa9de2425aca036ec60eefb7fc98a2c905b "$pool/f/flex/flex_2.6.4-8.2+b4_amd64.deb"
get_checked deps/m4.deb 221b3e224708c1da2a1a88b6824380593579b2254ae7d914afa14cbd5d343334 "$pool/m/m4/m4_1.4.19-8_amd64.deb"
for deb in deps/{bison,flex,m4}.deb; do dpkg-deb -x "$deb" deps; done
unzip -qo nightly.zip
mv "Madeira 0.2.225 source" nightly225
ln -s nightly225/Madeira src
. ./build-env
mkdir -p wine-build control modified
(cd wine-build; "$W/src/wine/configure" --enable-archs=i386 --without-x --without-vulkan --without-freetype --without-gnutls --disable-tests --enable-winegstreamer)
bash make-shim.sh
cp dx-build/d3d9.dll control/
cp src/dxmt/src/d3d9shim/d3d9shim_{object,custom}.c control/
python3 patch.py
python3 patch2.py
python3 patch_fast.py
python3 patch3.py
python3 patch4.py
python3 patch5.py
python3 patch5hot.py
python3 patch5build.py
python3 patch6.py
python3 patch8.py
python3 patch9.py
python3 patch10.py
python3 patch_const10.py
python3 patch_vb11.py
python3 patch_arm12.py
python3 patch_scalar12.py
diff -ur d3d9shim src/dxmt/src/d3d9shim
bash make-shim.sh --modified
cp dx-build/d3d9.dll d3d9.dll
python3 test_refs.py
python3 test_native2.py
python3 test_fast.py
python3 test_hot.py
python3 test_mirror.py
python3 test_link.py
python3 test_codegen.py
python3 test_stream.py
python3 test_calls.py
gcc -O2 -Wall -Wextra -Werror -std=c11 test_state.c -o test_state
./test_state
gcc -std=c11 -O2 -Wall -Wextra -Werror test_span.c -o test_span
./test_span
for t in test test_output test_timing10 test_timing12; do gcc -O2 -Wall -Wextra -Werror "$t.c" -o "$t"; "./$t"; done
export PYTHONDONTWRITEBYTECODE=1
export LLVM_BIN="$PWD/llvm/bin"
export MADEIRA_BASE="$PWD/Madeira.base"
export PYTHONPATH="$PWD/dx-tools${PYTHONPATH:+:$PYTHONPATH}"
python3 test_queue.py
unzip -p original.ipa Payload/Madeira.app/Madeira > Madeira.base
python3 link_native.py Madeira.base Madeira.linked
python3 test_link_native.py Madeira.base Madeira.linked
if ! python3 -c 'import unicorn; assert unicorn.__version__=="2.1.4"' >/dev/null 2>&1; then
    python3 -m pip install --target "$PWD/dx-tools" --no-cache-dir --upgrade unicorn==2.1.4
fi
python3 test_arm.py Madeira.linked
python3 tex10.py Madeira.linked Madeira.tuned
python3 test_tex10.py Madeira.linked Madeira.tuned
python3 test_pair.py Madeira.tuned dx-build
python3 test_const10.py Madeira.tuned dx-build
python3 test_world10.py Madeira.tuned dx-build
python3 test_vb11.py Madeira.tuned dx-build
python3 test_arm12.py Madeira.tuned dx-build
python3 test_scalar12.py Madeira.tuned dx-build
bash build_fex7.sh
python3 pack12.py original.ipa Madeira.tuned d3d9.dll control/xtajit.dll modified/xtajit.dll Madeira-World-12.ipa
