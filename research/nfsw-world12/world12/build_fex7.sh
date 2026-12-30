#!/usr/bin/env bash
# Build the WoW64 CPU frontend twice from the same Madeira source, once unchanged.
set -euo pipefail
[[ -d changes-fex ]] || { echo "Use a clean kit exported with check.py --export" >&2; exit 1; }
export W="$PWD"
if [ ! -x "$W/fex-tools/bin/cmake" ]; then
  python3 -m pip install --target "$W/fex-tools" --disable-pip-version-check cmake==3.31.6 ninja==1.13.0
fi
export PATH="$W/llvm/bin:$W/fex-tools/bin:$PATH"
export PYTHONPATH="$W/fex-tools:$W/dx-tools${PYTHONPATH:+:$PYTHONPATH}"
export CMAKE_BUILD_PARALLEL_LEVEL="${JOBS:-2}"
export PYTHONDONTWRITEBYTECODE=1
mkdir -p control modified
# Restore upstream version strings omitted by a source archive without .git.
sed '/^cp "\$B\/Bin/d;s/-DCMAKE_BUILD_TYPE=Release/-DCMAKE_BUILD_TYPE=Release -DOVERRIDE_VERSION=FEX-2611.1-212-ga43e0b9 -DOVERRIDE_HASH=a43e0b919bf0d44ce4e5e30fee50b436db56da0a/' src/build/fex-wow64/build.sh >src/build/fex-wow64/cross.sh
bash src/build/fex-wow64/cross.sh
cp src/FEX/build-wow64/Bin/libwow64fex.dll control/xtajit.dll
python3 patch_fex7.py
python3 patch_l1.py
python3 patch_emit.py
python3 patch_hot11.py
python3 patch_ret11.py
python3 patch_branch11.py
python3 patch_fex12.py
while IFS= read -r -d "" changed; do cmp "$changed" "src/FEX/${changed#changes-fex/}"; done < <(find changes-fex -type f -print0)
cmake --build src/FEX/build-wow64 --target wow64fex
cp src/FEX/build-wow64/Bin/libwow64fex.dll modified/xtajit.dll
python3 test_fex7.py
python3 test_guard.py
python3 test_emit.py
bash test_fex_asm.sh
python3 test_l1.py src/FEX
python3 test_hot11.py src/FEX
python3 test_branch11.py src/FEX
python3 test_ret11.py src/FEX
python3 test_fex12.py src/FEX
