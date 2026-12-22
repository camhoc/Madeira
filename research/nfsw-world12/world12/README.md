# World 12 reference code

This directory contains the transformations, native receiver, headers, tests and original build recipes from the measured 225.12 build. The [parent directory](../README.md) describes the two sessions, the source checker and the export command. The source verifier checks the original files before the optional integration patches.

* [Host implementation](host.c), [packet receiver](nf8_host.h), [constant cache](nf12_host.h), [texture code](tex10.S).
* [FEX changes](../fex/README.md) and [register usage](fex12-review.txt).
* [Build verification](verification.txt) predates the on-device measurements. See [subsequent verification](../VERIFICATION.md) for reproduction results.

## Rebuilding the original experiment

Run the rebuild scripts only in a clean exported copy with the reconstructed `d3d9shim`, `changes` and `changes-fex` directories. The scripts use version-specific executable layouts. Use the exact 225 OG inputs. The historical [rebuild script](rebuild.sh) downloads dependencies, compiles code, runs tests and produces an unsigned IPA locally. Its executable offsets are specific to 225 OG. Use the [source-only integration](../integration/README.md) for review of a future port. The lighter [offline checker](../check.py) is sufficient to verify patch application and host tests.

## Licensing

The new transport code is GPL-3.0-or-later. Contributions for Madeira carry the [Madeira Converter Exception](licenses/LICENSE-EXCEPTION.md). Existing code retains its notices and licenses. See [DXMT](licenses/LICENSE-MADEIRA.md), [FEX](licenses/FEX-LICENSE-MADEIRA.md), [AGPL-3.0](licenses/AGPL-3.0.txt) and the [third-party notices](licenses/THIRD-PARTY-NOTICES.md). These AI-assisted changes target Madeira only.
