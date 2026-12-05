# BUILD BRIEF: 0.3.1 (Wine Linux engine on the 0.2.186 tree), Dec 2; public-build status updated Dec 5

**Status (Dec 5 2026):** the project owner decided on Dec 5 (04:16Z, "The Wine Linux engine can ship publicly.") that the engine may ship in public builds; the same steps are in the regular nightly line as fix/build-0.2.184 steps 60-65 (188), with the notices made public-ready in step 73. A public release still needs Cameron's OK and a passing sweep. Permission: Zagrios and Twenty (@twentyrru) agreed on a voice call with Cameron (Dec 2 2026), on the terms that their licence is copied and they are credited (step 03). Engine: @twentyrru, https://github.com/User-8753102/madeira-linux, release 0.2.180-eac, commit 7226622 (branch wine-linux-0.2.180), GPL-3.0-or-later. A build that bundles the engine is GPL-3.0-only as a whole for the combined parts; the Madeira Converter Exception does not cover the engine, the prebuilt frameworks or Zagrios's work.

Replaces fix/build-0.3.0 (183 base). Same engine, now on the newest tree, plus the delta of the player's 0.2.181-eac release.
Author of the engine: **@twentyrru / "Twenty"** (github.com/User-8753102/madeira-linux). Credit stays in THIRD-PARTY-NOTICES.md (step 01) and Settings > Credits (step 02), with Zagrios (Voile, voile-lkd, Neptune), Obelisk and FEX.

## 0. Get it and apply
`git fetch origin fix/build-0.3.1 && git worktree add ../build-0.3.1 origin/fix/build-0.3.1`
Apply on a copy of the **0.2.186 source**: 0.2.185 source + `apply-delta-0.2.184.sh` (its steps 34-38 are the 186 ones; earlier steps skip as already in). Then:
`./apply-delta-0.3.1.sh "<0.2.186 source root>"` (--fuzz=0, stops on anything that does not apply). Version 0.3.1 / build 301. Keep OUR bundle ID.

| # | step | off |
|---|---|---|
| 01 | Wine Linux engine (the 0.3.0 pack rebased, applies fuzz 0 on the 186 tree) | build WITHOUT MADEIRA_OBELISK_CORE_FRAMEWORK and MADEIRA_OBELISK_GUESTFILES |
| 02 | Their 0.2.181-eac delta (app only) | same switch; env.MADEIRA_EA_STEAM_LINKED = 0, env.MADEIRA_EA_VERIFY_EXISTING = 0 |
| 03 | Their licence copied + credits (docs only) | - |
| 04 | eac-linux-toggle: Engine choice only for games with EAC files, off by default | env.MADEIRA_EAC_LINUX_SUGGEST = 0 |
| 05 | flatten-symlinks: Wine Linux guest files built without symlinks (re-signers broke them); credit MrBouza | MADEIRA_OBELISK_KEEP_SYMLINKS=1 |
| 06 | rocket-league-recommended: Start in Wine desktop + Windows services first (player recipe, sen/MrBouza) | MADEIRA_REC_ROCKET_LEAGUE=false |

### What 02 takes (from tag 0.2.181-eac vs 0.2.180-eac)
- Get Game Parts offers the Wine Linux runtime (only where the engine is bundled).
- Engine picker for hand-added games and EA games; EA environment, registry, licences and drive_c link written for the Linux guest; prefix wineboot fix (`wine wineboot -i`, wait for system.reg).
- EA library lists games bought on Steam and linked to the EA account (storefront STEAM is NOT verified against EA's schema; a refused query falls back to the EA store). EA first install keeps files already in the folder whose CRC matches. EA speed-sample underflow fix.
- Settings credits for Twenty and Zagrios.
- Added by me: off switches env.MADEIRA_EA_STEAM_LINKED, env.MADEIRA_EA_VERIFY_EXISTING (default 1) and the catalog entries for them and env.MADEIRA_EA_STEAM_SOURCE (default 0, theirs: "no change on NFS Heat").
- These two EA changes run in EVERY build, not only bundled ones, so retest the EA store sign-in, library and an install on the ordinary build too.

### What 02 does NOT take
- **FEX byte LSE atomics** (their xtajit64.dll is a binary; its source is a submodule bump in their willfaust/FEX fork, d1b97f3, which this session could not fetch). We already have our own fix: fixes/atomic-byte (Project Zomboid CASALB, SHINOBI LDSETALB), not yet in any build. Queue that one instead, after the laptop compile check; ask @twentyrru for the diff only if we want to compare.
- Their update URLs (VersionLine.swift), version, bundle id (com.willfaust.madeora), README, apps.json, the obelisk/ source tree.

## 1. Bundle the engine
Unchanged from BUILD-BRIEF-030.md section 2 (the 0.2.180-eac frameworks and guest files, SHA-256s there). Their 0.2.181-eac release has new frameworks (ObeliskCore, DXMTNative, guestfiles -0.2.181-eac). NOT checked: sizes, SHA256SUMS, whether integration/ObeliskCore changed (the tag diff shows no changes under integration/, but the binaries were rebuilt). Decide: use 0.2.181-eac assets only after the PC downloads and checks them against the release's SHA256SUMS.

## 2. Rebuilds
App only (Swift, DonorPool.m already in 01, bridging header). ConfigCatalog regenerate (3 new keys). No ntdll/Wine/FEX/DXMT change.

## 3. Checked / NOT checked
- Checked: 01 and 02 apply with --fuzz=0 in order on a 186 tree built from the 0.2.185 source zip + steps 34-38 (only the files those patches touch were extracted, so this is not a full-tree check). apply-delta-0.3.1.sh run on that tree: ok.
- NOT checked: Swift typecheck, host tests (need xcrun / the full tree), app build, device runs, the frameworks. Laptop or build thread must typecheck first.
- Tests to run: check-linux-loading, check-linux-swap, check-hardware-input, check-config-catalog, check-ea-store, check-frontend.
