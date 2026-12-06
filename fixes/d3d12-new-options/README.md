# d3d12-new-options-1: answer D3D12 OPTIONS19/20/21 as "not supported" instead of refusing (RE Requiem, opt-in)

Online (Dec 6): searched CheckFeatureSupport OPTIONS19/21 E_INVALIDARG crashes (WineHQ lists, Apple GPTK D3DMetal forum thread 819513, vkd3d-proton #2875): nothing ties RE Requiem to them. Enum order from learn.microsoft.com d3d12_feature (OPTIONS9 = 37, then WAVE_MMA 38 in the SDK header, so OPTIONS19 = 48, OPTIONS20 = 49, OPTIONS21 = 53); the struct sizes in the logs (40, 8, 16 bytes) match those structs.

## Why (log lines; the cause link is UNPROVEN)
RE Requiem on 190 (logs 21b82b67, 06ee17a8): `[madeira-d3d12] CheckFeatureSupport(feature 48, 40 bytes) refused: not implemented`, same for 49 (8 bytes) and 53 (16 bytes), then the game crashes at re9.exe+0x53f492e on a hash map whose bucket array was never allocated. A game that gets E_INVALIDARG may skip part of its setup; a real Windows driver on a current runtime answers these with S_OK.

## Change (madeira-d3d12/src/pe/madeira_d3d12.c, device_CheckFeatureSupport default branch; d3d12-new-options-1.patch against the 190 source zip, `patch -p1 --dry-run` clean)
- With `env.MADEIRA_D3D12_NEW_OPTIONS = 1`: features 48/49/53 at their exact sizes return S_OK with all zeros ("not supported" in every field, the same answer OPTIONS12-18 already get). One `[d3d12-new-options] ... -> S_OK, all zero` line per feature.
- OFF by default (unset/0 = refused, as before). Nothing else changes. NULL data or a different size is still refused.

## Checked / not checked
- The new block compiled with gcc -Wall -Wextra under ASan/UBSan against stubs: on = S_OK + zeroed for the 3 exact sizes, refused for wrong size, NULL, other features; off = all refused. NOT compiled with llvm-mingw arm64ec in the real tree, NOT run on a device. Author's own check only (rule 0f).
- Same-fix groups (rule 16): only games that set the switch are affected. Other D3D12 titles that log these refusals could try it later.
- sha256 a0aac07bbdce9bf027fb3e0d010fd80919228c6e019b697be72b3b9fb75c55b7

## Config line for the test (RE Requiem's own config)
```
env.MADEIRA_D3D12_NEW_OPTIONS = 1
```
Marker: `[d3d12-new-options]`
