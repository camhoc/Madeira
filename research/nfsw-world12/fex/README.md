# World 12 WoW64 review for Madeira 0.2.225 OG

The experiment changes the iOS WoW64 translator for 32-bit x86 apps. The part worth reviewing independently is the last patch. It keeps the thread's fixed L1 dispatch table address in ARM64 register x25 between register fills. In 768 first-way hits, Unicorn executed seven instructions per probe with this change and eight without it. Each register fill costs one extra load. Device frame times remain unmeasured by these tests.

A fresh build from the 225 source archive reproduced both the original and World 12 `xtajit.dll` files after clearing two linker timestamps. No previously compiled FEX objects were needed. The 225 imports and 24 exports matched across builds. [Verification results](verification.txt) include the hashes and test counts.

Run the [export step](../README.md) before the full FEX rebuild. The separate verification script needs the reconstructed `world12/changes-fex` directory.

## Review order

Start with the FEX directory inside the [225 OG release source](https://github.com/camhoc/Madeira/releases/tag/0.2.225-og). It already includes Madeira's FEX changes. The base is Madeira `64d76fc9d27f53c6a46961a436f21acd52a6bea3` with FEX `a43e0b919bf0d44ce4e5e30fee50b436db56da0a` and the release patch stack. Use a disposable copy for manual review.

| Apply in order | Main changes |
| --- | --- |
| [fex7.patch](../world12/fex7.patch) | Requests 64 MiB for the first translated code buffer, up from 16 MiB. Keeps the 128 MiB replacement request and existing fallback. Defaults to a fixed two-way L1 with 131,072 entries. Retains the interrupt fault page write and skips an unused ARM64EC doorbell check on the selected WoW64 path. |
| [fex11.patch](../world12/fex11.patch) | Folds the stack adjustment for eligible 32-bit `RET imm16` instructions with a literal value up to 4091. Lets checked first-way return and jump hits fall through. Avoids a redundant predictor reset during range invalidation and changes the default telemetry setting. |
| [fex12.patch](../world12/fex12.patch) | Loads the table base in `FillStaticRegs`. The branch and dispatcher probes use x25. Guard handling for the disabled return predictor writes to a temporary variable to preserve x25 in the resume context. |

To inspect the patch sequence manually from the extracted `Madeira/FEX` directory, set `WORLD` to the absolute path of [world12](../world12) and run this loop.

```bash
set -e
export GIT_CEILING_DIRECTORIES="$(dirname "$PWD")"
for n in 7 11 12
do
    git apply --check "$WORLD/fex$n.patch"
    git apply "$WORLD/fex$n.patch"
done
```

The automated build uses the original [build_fex7.sh](../world12/build_fex7.sh) in a separate clean tree. Its seven Python transformations produce the same 11 files as the three patches. Applying both sequences to one tree would duplicate changes.

## Selection and rollback

The optimized paths require an exact ASCII case-insensitive match for `nfsw.exe`. Set the environment before launching the process and restart it between tests. Each profile variable accepts unset, empty or exactly `1` as enabled. Any other nonempty value disables that layer and its dependents.

| Environment setting | Effect |
| --- | --- |
| `MADEIRA_NFSW_FEX12=0` | Disables only x25 caching. Use this first to isolate the last patch. |
| `MADEIRA_NFSW_FEX11=0` | Disables layers 11 and 12. |
| `MADEIRA_NFSW_FEX=0` | Disables all three optimization layers. Extra WoW64 diagnostic counters remain available for all processes. |
| `FEX_DYNAMICL1CACHE=1` | Keeps dynamic L1 sizing and disables fixed probes and x25 caching. |
| `FEX_DISKCACHE=1` | Prevents layers 11 and 12 from activating. |
| `FEX_DISABLETELEMETRY=0` | Keeps FEX telemetry enabled. An explicit setting overrides the layer 11 default. |

Check `[nfsw-fex7]` for `enabled`, `fixed_l1` and the requested buffer size. The allocation log reports `granted_bytes`. Check `[nfsw-fex11]` for `hot`, `telemetry_off` and `disk`. The line `[nfsw-fex12] app=nfsw.exe cached_l1=1` confirms selection of the last layer. The D3D9 settings operate independently.

## Reproduce the checks

Use a fresh Linux x86-64 directory without spaces, outside any Git working tree. Keep this directory beside `../world12` in the review package. Install Bash, Git, GNU coreutils, sed, unzip, g++ with C++23 and ASan/UBSan, and Python 3.11 or later with assertions enabled. The tested versions were GCC 14.2, CMake 3.31.6, Ninja 1.13.0, pefile 2024.8.26, Unicorn 2.1.4 and [LLVM-MinGW UCRT 20260421](https://github.com/mstorsjo/llvm-mingw/releases/tag/20260421) for Ubuntu x86-64. Put CMake and Ninja on PATH and pass the extracted LLVM-MinGW root as argument three.

```bash
JOBS=4 bash "$HOME/world12-kit/fex/rebuild.sh" \
  /path/to/Madeira.Nightly.0.2.225.og.source.zip \
  /path/to/Madeira.Nightly.225.og.ipa \
  /path/to/llvm-mingw-20260421-ucrt-ubuntu-22.04-x86_64
```

If you already have the original World 12 IPA, append its path as the fourth argument for a direct DLL comparison. Without it, the verifier checks the recorded normalized SHA-256. The script runs offline, verifies both 225 inputs, and writes `control/xtajit.dll` and `modified/xtajit.dll` locally. It leaves the IPAs untouched. To repeat only the comparison from that build directory, run `python3 /path/to/this-directory/verify.py /path/to/source.zip [World-12.ipa]`.

## Risks and remaining checks

- The larger initial request and fixed per-thread tables can raise memory pressure. Check allocation fallback, generation rotations, frame times and memory use on a repeatable route.
- The x25 change depends on an unused return predictor, a stable table address per thread and preservation or reload across native calls, callbacks, faults and re-entry. Recheck these assumptions if register allocation or thread state changes. See the [original source audit](../world12/fex12-review.txt).
- The host tests exercise extracted code, mock services and selected AArch64 instruction sequences. A physical iOS run is still needed for suspension and resume, exception delivery, long sessions and gameplay. A useful first comparison keeps the other settings fixed and changes only `MADEIRA_NFSW_FEX12`. Check the activation log for each run.

The [original license notices](../world12/licenses) accompany the source. This review directory contains no executable binaries.
