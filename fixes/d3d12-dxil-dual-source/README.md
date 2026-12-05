# d3d12-dxil-dual-source

Written Dec 4 2026 (evening, MT) from the Discord scan (The Complex: Expedition, player log on 0.2.180).
Status: WRITTEN. Not compiled for iOS, not device-tested. Based on the 0.2.181 public source tree; rebase onto the current build tree.

## What it fixes
Log lines (discord/scan-2026-12-05/madeira-reports, The Complex: Expedition):

    [madeira-d3d12] ml1049 MainVS: Error Domain=AGXMetalG16G_B0 Code=3 "Fragment shader does not write to render target color(0), index(1) that is required for blending"
    lazy pipeline failed at first draw (vs 'MainVS', ps 'MainPS'); its draws are skipped

Same error as Subnautica 2 (pending-prs/d3d12-dual-src-fallback, d3d12-dual-source-mrt).

## Cause (read from source, not yet proven on a device)
The PE side sets MADEIRA_IR_PS_DUAL_SOURCE_BLEND and passes it down. The SM5 (AIRCONV) backend uses it (ml1023, ps.dual_source_blending). The DXIL path (Apple Metal Shader Converter) never calls IRCompilerSetDualSourceBlendingConfiguration, and nothing supplies the "dualSourceBlendingEnabled" function constant that the converter's default (DecideAtRuntime) asks for. So a UE5 DXIL pixel shader has no index(1) output.

## Change
- madeira_ir_unix.mm: bind IRCompilerSetDualSourceBlendingConfiguration as an optional symbol; when the pixel shader's pipeline is dual-source, call it with ForceEnabled before compiling. Logs once: "[madeira-ir] d3d12-dxil-dual-source: DXIL pixel shader compiled for dual-source blending".
- madeira_dxil_cache.h: the DXIL cache key adds a tag only when dual-source is on, so existing cache entries keep their keys.
- dxil_cache_test.c: one more key check.

## Off switch
madeira.cfg / game config: `dxil-dual-source = 0` (old behaviour).

## Build thread
- Re-run build/tools/gen-config-catalog.py (new key dxil-dual-source; left out of the patch to avoid a conflict).
- It complements d3d12-dual-src-fallback: with this fix the pipeline should build, so the fallback's factor rewrite should stop firing for DXIL shaders. Check the two together.

## Retest
The Complex: Expedition, Subnautica 2 (look for the new log line and for the ml1049 index(1) error to be gone). Golden: Elden Ring + one other D3D12 game.

## Not checked
iOS compile; whether a shader compiled with ForceEnabled but used in a second pipeline without dual-source still links (the PE shader cache key already includes ps_flags, so each case gets its own compile).
