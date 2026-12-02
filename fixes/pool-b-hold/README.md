# pool-b-hold-1: hold pool-split's region B from image load (for 0.2.184)

Online: CodeWeavers MCC forum, ProtonDB, Steam MCC discussions, WineHQ bugs (Nov 30): nothing for this iOS pool failure. DroidDeck PR #3185 (GPL, idea only) signs in from the host's own WebView; not this problem.

## Proven (quoted, logs/halo-signin-183-2026-11-30.zip, Halo MCC, 0.2.183, iPad, same config)
- Sign-in depends on the pool: launch 2 `[pool-split] ml1036 pair placed: region A 0x148000000+624MB, region B 0x171734000+224MB, 848MB in all`, 0 EXHAUSTED, Xbox page drew "Welcome back". Launch 1: 608 MB single region, 5068 `[jit-pool] EXHAUSTED`, blank page.
- What differed: the same 223 MB read-write shared mapping (obj 0xe22239a2) sat at a different place.
  - Launch 1: `[big-map] before pool request: 0x16f7b0000+223MB tag=0 prot=3/3 share=2`, i.e. directly above the main thread's stack (`ml1135: the placeholder ended at the mapping 0x16ee7c000`), where region B goes. Then `[pool-split] no free run of 64MB or more between the pool and 0x180000000 — the pool stays one region`.
  - Launch 2: `[big-map] before pool request: 0x127f78000+223MB ...` (below the window), and B fit at 0x171734000.
- The run above the stack is free at image load (`[big-map] app start` lists nothing there) and nothing holds it, so placement of that mapping is chance. Same pattern in the earlier small-pool runs (Halo halo-run1/2, BO3 bo3-run1, Stardew, Terraria with a 223 or 249 MB block in that range). Owner of the mapping: unknown (tag 0, share=2). Donor/swap ruled out by control runs.

## Change (Madeira/JITAllocator.c, JITAllocator.h, StikJITHelper.swift; patch vs source/madeira-0.2.181, `git apply --check` clean)
- The image-load constructor (constructor 101, already holds the window and the run above it up to the stack) also holds the largest 16MB-aligned run of 64..512 MB directly above the mapping the first placeholder ended at, below 0x180000000, PROT_NONE (no memory). Only when the first placeholder was obtained, and only above it.
- StikJITHelper releases it right after the first placeholder, before the pool request, and logs `[pool-b-hold] rev=pool-b-hold-1 released 0x...+NMB`.
- The 223 MB mapping then has to go elsewhere (launch 2 shows a lower place works). If nothing else fits it, that is a new failure: watch for it.
- Off: madeira.cfg `pool-b-hold = 0`.

## Checked / not checked
- C block: clang -fsyntax-only on the new block with stub types: OK. Not built for iOS, Swift not typechecked, not device-tested. Written against 0.2.181 source (the newest in source/; 183 source not in the shared folder): rebase onto 183 needed, check it still applies.
- Second review owed (someone who did not write it), REVIEW.md, host test (tests/host/check-pool-b-hold.py) owed.

## Retest (iPad, 184), 3+ launches each
Halo MCC (press Sign in), BO3, Terraria, Stardew. Pass = every launch logs `[pool-b-hold] ... released`, `[pool-split] ... pair placed` with region B >= 200 MB, no 223/249 MB block in 0x16f000000-0x180000000 at `[big-map] before pool request`, 0 EXHAUSTED, Halo sign-in draws. Rule 16 group: jit-pool-full-183 (Halo, Cyberpunk, BO3) + RE Engine pool group (pool code change: retest RE titles) + CEF group (Big Picture, BeamNG).

## Status Dec 1 05:05Z
Owned by the memory pool thread from here (it picked this for 184, OFF by default; pool-first parked). The default and switch name in the patch/README are that thread's to set.
Online: web (Apple dev forums, UTM/QEMU iOS JIT patches, StikDebug/StikJIT, JJTech iOS JIT gist) for reserving iOS address ranges early for a JIT region: nothing beyond what JITAllocator.c already does (PROT_NONE vm_allocate at image load). PRs checked: none new for this (pool-first covers it). Found: nothing found.

## Dec 1 (memory pool thread, owner): patch default flipped to OFF (`madeira_cfg_bool("pool-b-hold", 0)`); A/B uses `pool-b-hold = 1`. README lines saying "ON by default" / "off with pool-b-hold = 0" are out of date.

## Dec 1 (memory pool thread, owner): USE pool-b-hold-2.patch, not -1 (new log evidence: Dave the Diver)
Dave the Diver 183 run 1 (/mnt/project-files/dave-run1-jitpool-183-2026-12-01.log): a 225 MB block (`0x1267a0000+225MB`, low gap) and a 249 MB block (`0x16df8c000+249MB`, above the stack) at `[big-map] before pool request` (lines 217, 222), `ml1135: the placeholder ended at the mapping 0x151d00000+0MB (VM tag 1, prot 3)` (line 230), `ml1036: no hole fits a 896MB pool - SHRINKING to 384MB` (240), `[pool-split] no free run of 64MB or more between the pool and 0x180000000` (243), then EXHAUSTED lines. Here the early placeholder was obtained ABOVE a tag-1 region (early-pool-above: `[big-map] app start` shows it at 0x153000000..), but `madeira_early_intruder_*` is measured before that step and names the tag-1 region BELOW it. Rev 1 started its hold at that region's end, found it below the placeholder's end, and held nothing (source read, not run): it would NOT have helped this launch.
Rev 2 starts from the mapping above the placeholder actually held (vm_region from placeholder end), so it holds the run above the stack in both cases. Default still OFF (`pool-b-hold = 1`). Log tag `rev=pool-b-hold-2`. Patch applies to 0.2.181 (`patch -p1 --dry-run` clean; rebase onto 183 still owed). Second read/compile by the laptop must be redone for rev 2 (the changed block is ~20 lines in JITAllocator.c). Dave the Diver is in the A/B list. Not host-tested.
- Dec 1 (memory pool thread): Dave run 2 (pass, dave-run2-pass-183-2026-12-01.log lines 225/231/238/248/250): the SAME 225 MB (low gap) and 249 MB (above stack) blocks, placeholder ended at the stack (tag 30), pool 560 MB single region, 0 EXHAUSTED. Run 1 differs by a tag-1 region at 0x151d00000 at image load -> 384 MB. So the blocks cost the pair in both runs; the game passes at 560 MB and fails at 384 MB. pool-b-hold-2 should give pair ~780 MB in both (unproven).

## Dec 2 (memory pool thread, owner): rev 3 = pool-b-hold-3.patch; the switch CANNOT be per game
iPad 184 result (via coordinator): `pool-b-hold = 1` in Halo MCC's own config was logged by [game-cfg], no `[pool-b-hold] ... released` line, pool 608 MB (A 544 + B 64). Reason (source read, unproven until rev 3 logs it): the hold is taken in the image-load constructor, which reads Documents/madeira.cfg through madeira_cfg_bool before main, before any game exists (same as `early-pool-above` and `metal-validation`; their comments say so). A game's own config is read at launch, after the 223/249 MB blocks are already mapped. A per-game gate is therefore impossible for this fix; holding always and letting the game decide at release would be the same as default ON. (madeira_cfg.h is in build/, not in the shared source, so the read path itself was not opened.)
For the A/B: put `pool-b-hold = 1` in the GLOBAL Documents/madeira.cfg (test only, remove after), not in the game's config. The A/B has to be re-run with that.
Rev 3 adds one thing: a log line saying why nothing was held (`[pool-b-hold] rev=pool-b-hold-3 nothing held: off ... / no free run ... / no early placeholder`), so a launch with no hold shows the reason. Release line is now `rev=pool-b-hold-3 released`. Mock host test of the changed block (Dave-like layout): held 0x16f000000+272MB with the switch on, state 0 and nothing held with it off. Swift not compiled (no Swift toolchain here): laptop compile check owed. Applies to 0.2.181 (`patch -p1 --dry-run` clean); rebase onto 183 owed. Use -3, not -1/-2.
