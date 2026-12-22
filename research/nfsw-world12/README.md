# NFS World on Madeira · World 12

**For camhawk and the Madeira maintainers.** This is the source behind the NFS World result reported in Discord. The reference build is **225.12**, a custom build of [Madeira Nightly 0.2.225 OG](https://github.com/camhoc/Madeira/releases/tag/0.2.225-og). The tester drove an online race on **NightRiderz Horizon** using an M2 iPad Pro on iPadOS 27.3.

[Launch checklist](STARTUP.md) · [Measured results](measurements/MEASUREMENTS.md) · [D3D9 patches](dxmt/README.md) · [Native integration](integration/README.md) · [FEX patches](fex/README.md) · [Verification](VERIFICATION.md)

This directory is a reviewable experiment against the 225 OG source release. It does not change the default build or any submodule pin. The [measured build](world12) and the [later integration patches](integration) have different verification status.

## Result and scope

**The result varied between runs.** The same World 12 package averaged **50.46 FPS** over about 348 seconds in one session and **32.13 FPS** over about 217 seconds in another. Both used 1720 × 1200 with 2× MSAA. These mixed-session averages measure CPU intervals between successful Present calls. The logs do not mark race boundaries.

The final 100 seconds of recorded gameplay counters averaged 49.4 and 39.4 FPS respectively. During a separate 40-second dip in the second run, the game delivered 17.4 FPS and its main thread spent about 73% of its scheduled CPU time on efficiency cores. [Timing and thread data](measurements/MEASUREMENTS.md) cover both sessions. The counters below refer to the first.

| Observation | What it establishes |
|---|---|
| 1,803.7 indexed draws in 250.0 draw-containing packets per frame | The 32-bit shim reduced transitions to ARM64 for those draws. DXMT still performed the draws individually. |
| 3,007,344 eligible vertex buffer lock reuses | Each avoided one native Unlock and one native Lock under the tested conditions. |
| 14,725,732 repeated shader constant writes | ARM64 skipped 28.76% of the writes it checked. |
| 2.17% of timed intervals over 1/30 s | Slow frames remain. The test did not establish a sustained 60 FPS. |

The measurements include all active optimizations. No individual FPS gain has been established. Please review the D3D9 and FEX changes separately. The previously shared indexed-draw experiment covers only part of this behavior. Do not layer the two implementations.

## Reproduce the source checks

Download `Madeira.Nightly.0.2.225.og.source.zip` from the linked release. Use Linux x86-64 with Python 3.11+, Git, GCC and G++ with C++17 support. Run from this directory.

```sh
python3 check.py /path/to/Madeira.Nightly.0.2.225.og.source.zip
```

The check uses a temporary copy of selected 225 files. It verifies the input digest, applies the patch series, compares the output against the archived file hashes, regenerates all seven D3D9 outputs and exercises the native dispatch and texture code with mock services. It needs no game, account, IPA, Apple signing credentials or network. Add `--keep ./review-tree` to retain the source subset in a new directory for inspection.

To run the historical rebuild scripts, first export a clean kit outside this repository. For example, choose a new directory under your home directory.

```sh
python3 check.py /path/to/Madeira.Nightly.0.2.225.og.source.zip --export "$HOME/world12-kit"
```

The export restores all 32 guest files, the 23-file subset used for review and 11 FEX files before the optional integration patches. The repository stores their SHA-256 manifests instead of checking in copies of the dependencies. Use the exported kit for the [original host scripts](world12) or [separate FEX rebuild](fex). The checker itself never generates an IPA.

## Review order

1. **Start with the exact guest.** [0001 through 0014](dxmt) reproduce the 32-file World 12 shim. Review lifetime and reset handling first. Look at 0008–0010 together for packet transport, streaming and grouped draws. Then examine buffer reuse and shader constants. Some lifetime and build changes also affect other applications.
2. **Check the native side.** The actual device build used [host.c](world12/host.c) and [tex10.S](world12/tex10.S). [0015 and 0016](integration) are new source integration work for this review. They make the generator reproduce the guest and wire up the receiver and texture policy in source. The integrated version still needs a complete Apple build and a physical device run.
3. **Review the translator independently.** [Three FEX patches](fex/README.md) cover the starting allocation, code lookup, returns and thread-local lookup base. They apply to the FEX tree as shipped in the 225 source ZIP.
4. **Inspect the reference build.** [world12](world12) contains the original transformations, native code, tests, build recipes and notices. The original build scripts have version-specific assumptions. Do not reuse executable offsets on another build.

## Suggested acceptance checks

Use the same game settings, effective MSAA, warmed-up route and scene. Change one option per run and restart the process. The following switches are specific to World 12.

| Question | Change from the full profile |
|---|---|
| What does indexed grouping add with the other changes present? | `env.MADEIRA_NFSW_DRAW9 = 0` |
| What does vertex buffer lock reuse add? | `env.MADEIRA_NFSW_VB11 = 0` |
| What does ARM64 constant filtering add? | `env.MADEIRA_NFSW_ARM12 = 0` |
| What does the last FEX register change add? | `env.MADEIRA_NFSW_FEX12 = 0` |
| What is the combined effect of FEX changes? | `env.MADEIRA_NFSW_FEX = 0` |

Setting `MADEIRA_NFSW_BATCH=0` also disables dependent features. It cannot isolate indexed grouping. Confirm the selected paths in the log. Check rendering, memory pressure, device loss, resume and error handling before considering a default change. Verify an unrelated 32-bit title as a regression check.

## Provenance

The [225 source information](world12/SOURCE-INFO.txt) identifies the release commits and applied patches. Retain the [original licenses and notices](world12/licenses). This AI-assisted experiment is for Madeira maintainers. Do not forward it to upstream FEX-Emu or DXMT. The package excludes the game, launcher, account files, device logs, signing material and IPA binaries.
