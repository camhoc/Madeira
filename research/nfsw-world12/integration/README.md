# Building the native receiver from source

The device-tested World 12 host extended only the 32-bit D3D9 startup slot. The original implementation is in [host.c](../world12/host.c), [nf8_host.h](../world12/nf8_host.h), [nf12_host.h](../world12/nf12_host.h) and [tex10.S](../world12/tex10.S). It used the 225 OG layout. The following two additional patches let the maintainer inspect a source-based implementation without reusing those offsets. They were prepared after the iPad test.

## Apply to DXMT

First apply the [guest patches](../dxmt/README.md) to DXMT from the 225 OG release source. Then apply the two patches in this directory from the same DXMT root.

```sh
set -eu
dir=/absolute/path/to/integration
export GIT_CEILING_DIRECTORIES="$(dirname "$PWD")"
for patch in "$dir"/0015*.patch "$dir"/0016*.patch
do
    git apply --check "$patch"
    git apply "$patch"
done
python3 -B src/d3d9shim/gen_d3d9_thunks.py --root .. --check
```

- **0015** adds [method-specific generator hooks](generator.md). The emitted guest C stays identical to the device-tested source.
- **0016** updates the dispatch-table generator and its output, includes the receiver in the existing native C translation unit and changes the mirror budget in `d3d9_texture.cpp`. The ordinary table keeps its existing init function. The WoW64 table uses the new entry only in a native Madeira iOS build. Both tables retain 324 slots.

Rebuild both the i386 shim and the native DXMT library with Madeira's build system. The [Linux guest check](guest-build.md) can verify the i386 output independently. Neither source patch requires an additional custom binary link step. Do not combine 0016 with the archived 225 executable link scripts.

## Native contract

The entry verifies that the argument is in the caller's WoW64 window. Startup requests use the generated `d3d9_init_params` type for both the ordinary call and the acknowledgement. This avoids reading an aliased struct after the compiler inlines the handler. Unknown or invalid standard handshakes retain the original init behavior. The guest enables packet handling only after a matching reply. The receiver checks the record layout, operation limits, state payloads and inline constants before dispatch.

The streaming path submits transient geometry synchronously and restores bindings. A late failure may follow a success already returned to the game. The guest stops the affected optimization without replaying the submitted work. The native texture hook tracks one negotiated WoW64 window. An ordinary init on a reused window revokes it. The shared budget remains 32 MiB for cold mirrors and reaches 80 MiB total for qualifying re-downloaded mirrors up to 256 KiB. Existing resource, pool and ownership checks stay in place.

## Scope of verification

The [root check](../check.py) regenerates all seven outputs and compiles both table variants. The [C test](test-native.c) checks negotiation, window ownership, revocation, rejection of excess draws and a failed fourth draw. The [texture test](test-texture.py) compiles the changed method with simulated resources in both configurations. It covers the shared limit, gates and ownership. Full Apple SDK compilation, multiple simultaneous clients, memory pressure and physical gameplay remain open for the new integration.
