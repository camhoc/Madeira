# World 12 · i386 Direct3D 9 guest

These 14 ordered diffs reproduce the World 12 guest on Madeira Nightly 0.2.225 OG. Start with **0010** to review indexed draws and **0008** for the underlying transport. The patches follow the original build sequence. Apply all 14 before building.

## Apply and verify

Use the extracted 225 OG source tree. Its DXMT revision is `1b132ed2091c48b8c8fcf4ca7c9b5b73975bdb30`. The nightly source ZIP has SHA256 `e2f90c1e93ef846b7b145290fc77f1b9b2d27ec789d8cf38822a3777116c6935`.

```sh
set -eu
series=/absolute/path/to/this/folder
cd /absolute/path/to/Madeira/dxmt
export GIT_CEILING_DIRECTORIES="$(dirname "$PWD")"
for p in "$series"/*.patch
do
    git apply --whitespace=nowarn --check "$p"
    git apply --whitespace=nowarn "$p"
done
(cd src/d3d9shim && sha256sum -c "$series/../d3d9shim.sha256")
```

All 32 files matched the archived guest byte for byte after a clean replay. Patch 0013 preserves a trailing space in `nf12_guest.h`. The original `../world12/rebuild.sh` uses Python transformations to produce the same tree. Choose one application method.

## Review map

| Patches | What to check |
| --- | --- |
| 0001–0002 | Device pins during child teardown, implicit resources across Reset, frame probes and the MSAA override. Check retained surfaces and failed resets. |
| 0003, 0007 | Skip selected creation bookkeeping, enlarge the wrapper hash table, keep full handle comparisons and enable link-time optimization. These changes and parts of lifetime handling also affect other native i386 clients. |
| 0004–0006 | Upload transient geometry from bounded mirror ranges, suppress duplicate state and hold a sibling mip level through selected managed texture updates. Verify bindings after user-memory draws and memory use under pressure. |
| 0008–0010 | Negotiate through the WoW64 init slot. Combine state and transient draws, or group up to eight eligible indexed triangle lists in order. A packet holds up to 128 records and 16 KiB of payload. |
| 0011–0012 | Accelerate constant comparisons and stream checks, negotiate host texture retention and reuse locks on the 768 KiB transient vertex buffer. Revalidate the persistent mirror and unlock contract on other DXMT revisions. |
| 0013–0014 | Copy float constants into packets, compare them on ARM64 and append eligible scalar state changes in place. Check generation invalidation, state blocks and bitwise equality. |

## Dependencies and controls

Select `env.MADEIRA_D3D9 = native`. The packet path targets `nfsw.exe`, a single non-Ex device without multithreaded creation, and the matching ARM64 receiver in `../world12/host.c`. See `nf8_host.h`, `nf12_host.h` and `tex10.S` there. The extension requires a matching acknowledgement. Keep FEX changes separate when measuring this guest.

Set one shortcut variable at a time and restart. The following names take the prefix `env.MADEIRA_NFSW_`. Boolean switches default on and accept `0` to disable.

- Set `DRAW9 = 0` to isolate indexed grouping. Setting `BATCH = 0` disables the packet path and dependent features. It leaves other guest changes in place.
- `CACHE` enables the state cache required for batching. `STREAM` defaults to 2, accepts 1 for non-indexed transient draws or 0 to disable streaming and Draw9. `VB11` depends on `STREAM8`.
- `ARM12` requires `CPU10` and `TEX10`. `MIRROR` separately controls guest texture retention.
- `MSAA` changes a 4× request at quality zero to 2×. Match actual samples between runs. `PROBE` controls frame diagnostics and `MEASURE12` samples dispatch duration.

## Validation and limits

Local host tests covered 400 reset cycles, 120,000 randomized vertex spans, 120,000 overlapping constant updates, mirror handling, packet ordering and injected failures. See `test_refs.py`, `test_span.c`, `test_state.c`, `test_mirror.py` and `test_queue.py` in `../world12`. The paired binary tests there use Unicorn and simulated graphics handlers.

Deferred draw or unlock failures can arrive after the caller received success. The guest disables the affected optimization without replaying the failed work. Check rendered output and error counters on device. Compare the same route with `DRAW9` enabled and disabled. In `[nfsw-draw9]`, `grouped / packets` counts indexed draws per draw-containing dispatch. It does not measure FPS or a reduction in GPU draws.

The optional [generator patch](../integration/generator.md) reproduces the edited guest thunks. Apply it before regenerating. A stock regeneration erases the guest hooks.
