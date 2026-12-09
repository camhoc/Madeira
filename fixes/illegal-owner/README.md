fix: illegal-owner
kind: trace
off: env.MADEIRA_ILLEGAL_OWNER = 0
test-default: on (log only, runs only when c000001d is raised, first 6, read-only)
games: roblox-studio (any game with a c000001d at a JIT-pool pc)
retest: row 134 (Roblox Studio, 195)
status: written

# illegal-owner: name the pool copy that owns a c000001d pc
Written Dec 9 2026, thread "Get Roblox Studio past its splash screen" (coordinator OK, rule 0c).

Online (Dec 9): searched FEX/Wine "illegal instruction c000001d ... JIT trampoline ... Roblox Studio" and Wine MRs on ARM64EC write faults / SMC. Results were general: [Wine MR 10985](https://list.winehq.org/hyperkitty/list/wine-gitlab@list.winehq.org/thread/SYVPHZYSWIV3PQD4ULMHFQNYESR5N3OC/) (ARM64EC memory tracking for non-image maps), [FEX issue 5222](https://github.com/FEX-Emu/FEX/issues/5222), the [Wine ARM64EC cooperative suspend MR 10903](https://list.winehq.org/hyperkitty/list/wine-gitlab@list.winehq.org/thread/DA26FC4M7ZPGEDJI6NIUEI42S56RGB5E/). None opened in full; none visibly about this fault. Nothing found = unproven that anyone fixed it.

## Why (proven from log a7930754-madeira-log.txt, 194 iPhone, Roblox Studio, MADEIRA_GUEST_LOG = all)
- `[illegal-insn] c000001d pc=1570b8004 ... words(-8..+7)=00000000 x7 then 38ec8348 24548948 ...`: 7 zero words, then RAW x64 bytes (`48 83 ec 38 48 89 54 24`). Seen 3x on Studio tids 88/8c/90 (line 12560 on) and once in RobloxCrashHandler at 15fce4004 (line 13743).
- `[store-noalias] ... insn=0x24548948 pc=0x1570b8004`: the CPU ran those x64 bytes as ARM code.
- `[illegal-x64] state.rip=71fe084bf0`: kernelbase.dll+0xa4bf0, a `48 8b c4 48 89 58 20 55 5d e9 <rel32>` hot-patch stub. `[image-patch] #2/#3` (cbb12b22 log) changed its 4-byte rel32 `0e20faff` -> `02b4fffe`, so something rewrote that jump. Who: UNPROVEN (mimalloc-redirect is a candidate).
- No `[jit-pool] image ... -> pool` line covers 0x1570b8004; the nearest is mimalloc.dll at pool 0x1570be000 (6 pages above). So the pc is in a range no logged image owns. Stale/freed range: UNPROVEN.

## Change (build/ntdll-unix/virtual_ios.c: new ios_illegal_owner_report(); signal_arm64_ios.c: one call after the [illegal-insn] line)
Prints `[illegal-owner] pc=... in pool copy #N: pe=... pool=... size=... off=... machine=... hybrid=... unmapped=... owner_peb=...` for every live mapping whose pool copy contains the pc, or `in NO live pool copy (freed or stale range)`. Reads only. Patch made against the Nov 21 copies in project files; `patch -p1 --dry-run` clean on both. NOT compiled in the real tree: the build thread must dry-run it on the 195 tree and compile.

## Config
On by default (log only). Off: `env.MADEIRA_ILLEGAL_OWNER = 0`. For the retest, Studio's own config needs only the existing `env.MADEIRA_IMAGE_PATCH_TRACE = 2` and `env.MADEIRA_GUEST_LOG = all`.
