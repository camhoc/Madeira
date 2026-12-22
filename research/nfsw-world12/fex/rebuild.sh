#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Run in a new directory. No downloads, packaging, signing or IPA writes.
set -euo pipefail
if (( $# < 3 || $# > 4 )); then
    echo "Usage: bash rebuild.sh source.zip original.ipa llvm-mingw-dir [Madeira-World-12.ipa]" >&2
    exit 2
fi
kit=$(cd "$(dirname "$0")" && pwd)
world=$(realpath "$kit/../world12")
[[ -z "$(ls -A)" && "$PWD" != *" "* ]] || { echo "Use an empty directory without spaces" >&2; exit 1; }
export PYTHONDONTWRITEBYTECODE=1 GIT_CEILING_DIRECTORIES="$PWD"
export JOBS="${JOBS:-4}"
python3 -c 'import pefile, unicorn; assert __debug__ and unicorn.__version__ == "2.1.4"'
printf '%s  %s\n' e2f90c1e93ef846b7b145290fc77f1b9b2d27ec789d8cf38822a3777116c6935 "$1" \
                   d387d2f352ae518812546bea36a9ef864d3481102fbd3b23db2648fc40241ec6 "$2" | sha256sum --check
ln -s "$(realpath "$2")" original.ipa
ln -s "$(realpath "$3")" llvm
test -x llvm/bin/aarch64-w64-mingw32-clang
mkdir -p fex-tools/bin
ln -s "$(command -v cmake)" fex-tools/bin/cmake
test -x fex-tools/bin/cmake
command -v ninja >/dev/null
cp "$world"/{build_fex7.sh,patch_fex7.py,patch_l1.py,patch_emit.py,patch_hot11.py,patch_ret11.py,patch_branch11.py,patch_fex12.py,nf7_initial.h} .
cp "$world"/{test_fex7.py,test_guard.py,test_emit.py,test_fex_asm.sh,test_l1.py,test_hot11.py,test_branch11.py,test_ret11.py,test_fex12.py} .
cp -R "$world/changes-fex" .
base="Madeira 0.2.225 source/Madeira"
unzip -q "$1" "$base/FEX/*" "$base/build/fex-patches/*" "$base/build/fex-wow64/*"
mv "$base" src
bash build_fex7.sh
python3 "$kit/verify.py" "$1" "${@:4}"
