# Restart from build 184: batch plan (Dec 10 2026)

Thread: "Restart Madeira from build 184". Cameron's go: Dec 10 12:58 PM MT. Plan source: the doc "Plan to get Madeira ahead of BCD and Playport", section "Update Dec 10".
This file is a working plan, not a rule file. "in build N" still comes only from builds/<N>/manifest.tsv.

## Base (checked Dec 10)
- 184 = Madeira commit d94dde50 on test/wine-1207 (on GitHub camhoc/madeira; "0.2.184: delta fix/build-0.2.184 82cef177 (steps 02-11)"). Source zip on the PC: claudepot "Madeira Nightly 0.2.184 source.zip" (203 MB, SOURCE-INFO.txt read).
- 184 parts: wine 72b53092 (queue/wine-1206), FEX a43e0b91 + 32 fex-patches, dxmt 1b132ed2, madeira-dock 9ce5d634 + 8 dock-patches.
- 198 = a2c15ded on test/wine-1220 (PC only): wine b2dd18a0, same FEX/dxmt/dock commits, 37 fex-patches, 11 dock-patches.
- So everything since 184 is: laptop steps 12-95 (GitHub branch fix/build-0.2.184, build-0.2.184/steps.tsv), the PC-side items below, the wine queue commits 72b53092..b2dd18a0, FEX patches 0033-0037, dock patches 0009-0011.
- NOT proven: that the builds (not the drive) lost the games. The 184 vs 198 A/B on 5 internal games decides. 187/188 scored 0 of 11 because every drive game ended at Dock code 41 (step 75 was written for that).

## Rules for every batch
1. New line starts as a clean branch from d94dde50. Build numbers keep counting up (199, 200, ...).
2. Risky or one-game fixes are OFF by default and ON only in that game's recommended config (rule 3). Every fix keeps its off line.
3. One batch = one build. Gate: startup check (rule 19), then the 10-game check plus 5 internal-storage games, compared with 184 itself. A game that worked on 184 and fails twice = the batch is not accepted; bisect inside the batch.
4. Engine default changes: one or two per build, so a failure names its cause.
5. Left out for good unless Cameron says otherwise: X64_API_BODIES as a global default, every "test-default ON for all games" row from 191-194, the watch companion (step 95 + 194), all NoJIT hooks (side builds only), rule-15 bypasses.
6. Drive items (manifest-keep, dock-wait-library, installscript-scan-light, steam-offline) come back OFF until the drive investigation ends (claudepot builds\197\drive-records-investigation.md). acf-write-log (log only) may be ON.
7. BO3 and Overwatch work (steps 22, 31, 76, 77, 79) returns in batches 3 and 4, ON only for those two games. Batch 1 is app-only on purpose, so it does not carry it yet (Cameron told Dec 10).

## Batches (laptop steps 12-95)

### Batch 1: app only (no engine file changes)

| step | fix | default in the new line | off line (from steps.tsv) | note |
|---|---|---|---|---|
| 12 | raw-abs-delta | OFF | default OFF; env.MADEIRA_RAW_ABS_DELTA = 1 in the game's config turns it on | Batman AA only (step 16 list) |
| 15 | arm64-library-entries | ON | env.MADEIRA_ALLOW_ARM64_ENTRIES = 0 (refused again, as in 184) | app guard only |
| 16 | Batman | list | delete the line from the game config; MADEIRA_RAW_ABS_DELTA = 0 | Batman AA list |
| 20 | dual-network-download rev 3 | OFF | default OFF (Settings toggle / env.MADEIRA_DUAL_NETWORK_DOWNLOAD = 1 turns it on); env.MADEIRA_DUAL_NETWORK_LO | Settings toggle |
| 23 | silksong-wg64 | list | env.MADEIRA_WG_64BIT = 0 in the game's config (or delete the lines) | Silksong list |
| 25 | Counter-Strike 2 recommended list v2 -> v3 with env.MADEIRA_ | list | remove the line / set 0 | CS2 list v3 |
| 26 | pointer-premove | ON | env.MADEIRA_POINTER_PREMOVE = 0 | input timing, app only; watch on the 10-game check |
| 27 | input-queue-keep-ups | ON | env.MADEIRA_QUEUE_KEEP_UPS = 0 | input ring, app only |
| 29 | terraria-rwx-plain-0 | list | remove the line from Terraria's config | Terraria list |
| 32 | rimworld-arial-recommended | list | env.MADEIRA_ARIAL_FONT = 0 in the game's config | RimWorld list |
| 33 | game-page-fix-labels | ON | - (env.MADEIRA_GAME_PAGE_FIX = 0 hides the row) | layout only |
| 34 | graphics-presets | ON | env.MADEIRA_GRAPHICS_PRESETS = 0 (no picker, no writes, no dump); default picker = Game's own (changes nothing | picker only for games with a preset |
| 37 | low-memory-pill | ON | env.MADEIRA_LOW_MEM_PILL = 0 | overlay pill |
| 38 | ea-anticheat-warning | ON | env.MADEIRA_EA_ANTICHEAT_WARNING = 0 | EA warning |
| 39 | supermarket-sim-mip-clamp | list | delete the line from the game's config | Supermarket Simulator list |
| 41 | mewgenics-recommended | list | delete the lines from the game's config | Mewgenics list |
| 67 | jit-help | ON | env.MADEIRA_JIT_HELP = 0 | Settings help sheet |
| 69 | gamejolt-library | ON | env.MADEIRA_GAMEJOLT = 0 | Game Jolt store page (his call Dec 4: ON) |
| 74 | ipad-hook-launch | ON | - (iPad test build hooks only; Home Screen shortcuts behave as intended) | test hook fix; needed by the iPad driver |
| 90 | test-defaults | ON | env.MADEIRA_TEST_DEFAULTS = 0 (test build reads public defaults); each switch keeps its own env.X = 0; public  | mechanism only, with the rule-3 table from 195 (nothing risky global) |
| 91 | test-defaults-per-game + fixes-line | ON | env.MADEIRA_TEST_DEFAULTS = 0 (as 90); the [fixes] line is log only | per-game traces + [fixes] line |

### Batch 2: Steam, Dock and drive launch

| step | fix | default in the new line | off line (from steps.tsv) | note |
|---|---|---|---|---|
| 36 | dock-game-alive-grace | ON | env.MADEIRA_DOCK_GAME_ALIVE_GRACE = 0 | Dock session keep-alive (Cyberpunk); with 71 |
| 71 | dock-game-alive-grace v2 on top of step 36 | ON | env.MADEIRA_DOCK_GAME_ALIVE_GRACE = 0 (unchanged) | with 36 |
| 75 | dock-install-dir-samefile | ON | env.MADEIRA_DOCK_INSTALL_DIR_SAMEFILE = 0 (text-only check; numbers still logged) | Dock 0009; fixed code 41 on 187/188 |
| 82 | steam-pin-cfg | ON | default on; env.MADEIRA_STEAM_PIN_CLIENT = 0 (also turns off steam-pin-client) | steam.cfg pin |
| 83 | dock-client-202611 | ON | default on; env.MADEIRA_DOCK_CLIENT_202611 = 0 | Dock layout for the Nov 13 Steam client |
| 84 | keep-nov-client | ON | env.MADEIRA_STEAM_PIN_CLIENT = 0 (as before) | with 83 |
| 89 | external-validate-stat | ON | default ON; env.MADEIRA_EXTERNAL_STAT_VALIDATE = 0 restores the URL calls | fixed the 190 watchdog kill with the drive in |

### Batch 3: per-game fixes and traces, OFF by default

| step | fix | default in the new line | off line (from steps.tsv) | note |
|---|---|---|---|---|
| 13 | gta-chacha20 | OFF | default OFF; env.MADEIRA_GNUTLS_NO_CHACHA20 = 1 (exactly "1") in the game's config turns it on | GTA V Enhanced only |
| 14 | kk-shape-probe | OFF | default OFF; env.MADEIRA_KK_SHAPE_PROBE = 1 turns it on | Detroit only; Mesa KK rebuild |
| 18 | emulate-mrs | OFF | env.MADEIRA_EMULATE_MRS = 0 | was ON; Zomboid native Java only |
| 21 | cef-reap-big | OFF | env.MADEIRA_CEF_REAP_BIG = 0; env.MADEIRA_CEF_REAP_GRACE_MS = N (default 2000) | was ON for all; State of Decay 2 only |
| 22 | bo3-int2d-log | OFF | env.MADEIRA_INT2D_LOG = 0 | was ON (log only); BO3 only |
| 24 | cs2-volatile-metadata | ON | env.MADEIRA_CS2_VOLATILE_STRIP = 0 | acts only on cs2.exe by path |
| 28 | pool-addr-probe | OFF | default OFF (pool-addr-probe unset/0) | test only |
| 66 | gl-trap-missing | OFF | off by default; env.MADEIRA_GL_TRAP_MISSING = 1 turns it on | DOOM 2016 only |
| 70 | zomboid-memmove-fault-log | OFF | off by default; env.MADEIRA_FAULT_ADDR_LOG = 1 turns it on | Zomboid only |
| 72 | apc-keep-inproc | OFF | opt-in: unset/0 = off (default) | EA installer only; wineserver rebuild |
| 76 | ffs-walk-trace-2 | OFF | off by default; env.MADEIRA_FFS_WALK_TRACE = 1 | OW2 only |
| 77 | x64-api-bodies-1 | OFF | off by default; env.MADEIRA_X64_API_BODIES = 1 or 2 | OW2 only. NEVER a global default (broke 194 at 3 s) |
| 78 | guest-regmem-1 | OFF | off by default; env.MADEIRA_GUEST_REGMEM = 1 | RE Requiem only |
| 81 | image-patch-wide-1 | OFF | off by default; Studio's own config env.MADEIRA_IMAGE_PATCH_TRACE = 2 | Roblox Studio only |
| 85 | image-patch-wide-2 | OFF | off by default; Studio's own config env.MADEIRA_IMAGE_PATCH_TRACE = 3 | Roblox Studio only |
| 87 | guest-regmem-2 | OFF | off by default; env.MADEIRA_GUEST_REGMEM = 1 in the game's own config | RE Requiem only |
| 88 | d3d12-new-options | OFF | off by default; env.MADEIRA_D3D12_NEW_OPTIONS = 1 in the game's own config | RE Requiem only |
| 93 | getctx-null-context | ON | env.MADEIRA_GETCTX_NULL = 0 | returns an error instead of crashing; Wine PE ntdll |
| 94 | wx-table-2048 | OFF | unset env.MADEIRA_WX (default) = path off; the tables only matter with MADEIRA_WX = 1 | only with MADEIRA_WX = 1 |

### Batch 4: FEX changes

| step | fix | default in the new line | off line (from steps.tsv) | note |
|---|---|---|---|---|
| 19 | gen-store-decoder | OFF | env.MADEIRA_GEN_STORE = 0 (both the ntdll decoder and the FEX decline widening) | was ON for all; ntdll + FEX 0033; own build when turned ON |
| 30 | fex-repne-bsf-bsr | ON | env.MADEIRA_FEX_REPNE_BSF = 0 | FEX 0034, upstream FEX PR 6126 |
| 31 | fex-partial-size | OFF | env.MADEIRA_FEX_PARTIAL_SIZE = 0 | was ON for all; OW2 only; FEX 0035 |
| 79 | bo3-fex-exec-track | OFF | off by default; env.MADEIRA_FEX_EXEC_TRACK = 1 | BO3 only; FEX 0036 |
| 86 | aot-diskcache rev 2 | OFF | env.FEX_DISKCACHE = 0 (default; FEX's own switch, nothing runs) | per game (Satisfactory, RimWorld, Silksong); FEX 0037 |

### Batch 5: engine default changes, one or two per build

| step | fix | default in the new line | off line (from steps.tsv) | note |
|---|---|---|---|---|
| 17 | aarch64-vulkan | ON | env.MADEIRA_VULKAN_AARCH64 = 0 (as in 184); without the DLLs it logs and does nothing | new aarch64 Vulkan DLLs; inert without an ARM64 program |
| 35 | pool-b-hold rev 3 on top of step 06, FOR 186, DEFAULT ON | OFF | GLOBAL Documents/madeira.cfg pool-b-hold = 0 (a game's config does nothing) | was default ON in 186; own build when turned ON |

### Batch 6: big features (Wine Linux, WineMetalGL, DXMT)

| step | fix | default in the new line | off line (from steps.tsv) | note |
|---|---|---|---|---|
| 40 | winemetalgl-wmgl | OFF | opt-in only: gl-backend = wmgl (madeira.cfg); unset = zink/gles as before; falls back to gles if the dylib is  | WineMetalGL backend; needs the Wine GL driver API it was ported to (check on 184 Wine) |
| 60 | Wine Linux engine | OFF | build without the MADEIRA_OBELISK_* settings: nothing bundled, Engine picker hidden, every game on Wine iOS | Wine Linux engine; picker hidden unless bundled |
| 61 | Delta of madeira-linux 0.2.181-eac over 0.2.180-eac | ON | env.MADEIRA_EA_STEAM_LINKED = 0, env.MADEIRA_EA_VERIFY_EXISTING = 0 (default 1); env.MADEIRA_EA_STEAM_SOURCE d | EA changes run in every build |
| 62 | Engine authors' licence + SOURCES/CREDITS + notice text | - | - | docs |
| 63 | eac-linux-toggle | OFF | default Wine iOS; picker hidden without bundled engine | EAC games only |
| 64 | flatten-symlinks | - | only acts when the engine is bundled | bundle tool |
| 65 | rocket-league-recommended | list | env.MADEIRA_REC_ROCKET_LEAGUE = 0 | Rocket League list |
| 68 | WineMetalGL labelled EXPERIMENTAL | - | gl-backend unset or not wmgl | label |
| 73 | Wine Linux engine notices for PUBLIC builds | - | - (the engine still bundles only with the MADEIRA_OBELISK_* build settings) | notices |
| 80 | d3d9-support-df-formats | ON | default True = no change; dxmt = d3d9.supportDFFormats=False to test | DXMT option, default = no change |
| 92 | wmgl-complete | ON | env.MADEIRA_GL_PICKER = 0 hides the picker; default backend unchanged (wmgl only when chosen) | GL picker + WineMetalGL 4.6.0; with 40 |

### Batch OUT: left out

| step | fix | default in the new line | off line (from steps.tsv) | note |
|---|---|---|---|---|
| 95 | watch-companion stage 1 | - | env.MADEIRA_WATCH = 0 (nothing sent, watch commands ignored); without embed-watch.sh there is no watch app at  | watch companion: left out (cannot be signed, his cert lacks the watch id) |

## PC-side items since 184 (not in steps.tsv; list is from build notes, NOT yet checked against git; build thread asked for the full commit list)
| build | item | proposed batch | default |
|---|---|---|---|
| 185 | apply-sh-loud (build tool) | 1 | - |
| 185 | vk-bc-decode (PC patch) | 5 | check its switch first |
| 187 | 44 fps-overlay-vulkan-presents | 1 | ON |
| 187 | 45 KK 0035 present count | 5 | with KK rebuild |
| 187 | 46 upstream636 fps stall (+46b test) | 5 | own build |
| 187 | 47 short-map-rw-alias | 5 | OFF (it was OFF) |
| 187 | 48 flight-recorder-2 v4 | 1 if app-only, else 3 | log only |
| 187 | 50 extra arm64ec DLLs, 51 extra arm64ec programs (about 85 exes in system32) | 5 | own build: SUSPECT, first build where every drive game got code 41 |
| 187 | 52 dbgcore default on, 53 arial default on | 5 | OFF, per game (195 already made dbgcore per game) |
| 187 | hoi4-comctl; 188 comctl-v6-native-target, mfc-sysx64 | 5 | OFF, per game; comctl was on the 188 watch list |
| 188 | ec-native-nowrite (Hades II) | 3 | OFF, Hades II only |
| 189 | tls-alert-trace, vk-gpu-card, dxil, kk 0036 + 0037 (kk-bg-compile) | 3 (traces), 5 (KK) | OFF, Detroit only |
| 190 | pin/cfg, AppleDouble bundle fix, client layout sha | 2 | ON |
| 192 | aau-image-tail-page | 3 | OFF, A.A.U. only |
| 195 | illegal-owner (Roblox Studio), va-occupant (BeamNG) traces | 3 | OFF, per game |
| 195 | bcd-credit, remote-recs 200, log-outbox, test-defaults rule 3, [fixes] line | 1 | as in 195 |
| 196 | dock-41-paths (Dock 0010, log only), Cloudflare wording | 2 / 1 | ON |
| 196 | manifest-keep | 2 | OFF until the drive check |
| 197 | dock-wait-library (Dock 0011) | 2 | OFF until the drive check |
| 198 | acf-write-log / installscript-scan-light / steam-offline | 2 | ON (log) / OFF / OFF |
| all | wine queue 72b53092..b2dd18a0 | 3 or 5 by commit | needs the commit list |

## Build order
- 199 = batch 1 (app only: 184's native libraries and Windows files reused byte for byte; proves the app-side work is safe).
- 200 = batch 2 (app + dockhost).
- 201 = batch 3 (ntdll-unix, Wine PE ntdll, wineserver, KK: everything OFF or per game).
- 202 = batch 4 (FEX patches 0033-0037; only 0034 on by default).
- 203+ = batch 5, one or two default changes per build (pool-b-hold ON; extra DLLs/programs; KK; upstream636; aarch64 Vulkan).
- then batch 6 (Wine Linux engine, WineMetalGL), then the BCD pieces the Dec 9 cross-check cleared.

## Open
- Full PC commit list 184..198 and the wine commit list (asked of the build thread Dec 10).
- Whether a clean d94dde50 tree still builds on the PC (stage wine1207 outputs still there?).
- A/B 184 vs 198 result (iPad driver; waits for the drive to move to the PC).
- Which wine commits ported the "186 Wine OpenGL driver API" that step 40 needs.
