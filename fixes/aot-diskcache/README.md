# aot-diskcache: FEX saved-code cache (disk cache) on iOS, per game. Written Dec 6 2026 (thread "Add a saved-code cache for faster starts").
Cameron asked "can we do AOT" and said yes (Dec 6 07:34Z). FEX is MIT. AI-written: fork only, never to FEX-Emu (rule 6).

## What I found (checked: build 186/188/190 source zips on the PC)
- The Nov 17 worry is already solved in our FEX: `Arm64JITCore::LoadCachedCode` (FEX/FEXCore/Source/Interface/Core/JIT/JIT.cpp:1478, same file in 186, 188, 190) writes cached code through the RW mirror (`Dest + DualMap::WriteOffset`) and flushes with `NtFlushInstructionCache`, exactly like a fresh compile. Relocations are applied to a heap copy before that (DiskCache.cpp Lookup -> ApplyPackedCodeRelocations). The "persistent cache isn't used on iOS" comment is about the OTHER cache (CodeCache.cpp / ENABLECODECACHINGWIP), not this one.
- So the cache can be tested NOW on 188 with config lines only. No device run has ever had it on: every `[disk-cache]` line in logs/ says `reading=false writing=false` (checked: grep -h over logs/, 0 lines with reading=1).
- What the saving could be: the same `[disk-cache]` line prints `jit_ms`, the time spent translating. Seen in logs/: 2,000 to 5,800 ms. A warm cache can only save part of that. Unproven how much.

## The patch (aot-diskcache-2.patch, apply at the Madeira root with `patch -p1`, touches FEX DiskCache.cpp/.h only, all inside `#ifdef FEX_IOS_HOST`)
1. Size cap works without file mapping (iOS MapFile returns null, so the 1 GB / configured cap never triggered: CacheFileSize stayed 0 or at launch size). Now counts the real file size at open and after every store; logs `[disk-cache] rev=aot-diskcache-1 FULL` once when the cap is hit.
2. Cache refused when the block ring is on (`MADEIRA_BLOCK_RING`, forced for Overwatch.exe and Halo MCC). The ring writes absolute per-process addresses into every block with no relocation, so a saved block would be wrong next run. Logs `[disk-cache] rev=aot-diskcache-1 OFF: block ring is on`. (Same idea as FEX-Emu/FEX#5903's asserts.)
3. Madeira's own codegen switches (env vars starting MADEIRA_FEX_, MADEIRA_X87, MADEIRA_IR_, MADEIRA_NO_DFE, MADEIRA_EC_DF_CTX, MADEIRA_BLOCK_RING: every getenv in FEXCore JIT/dispatcher/frontend/IR on 190) are folded into the cache bucket hash, so changing one starts a fresh cache file instead of loading blocks made under the old setting.
4b. rev 2 (Dec 6 08:20Z): cache refused in 32-bit (WoW64) processes, log `[disk-cache] rev=aot-diskcache-2 OFF: 32-bit (WoW64) process`. Why: 190 iPhone BeamNG, 3 of 3 runs with FEX_DISKCACHE = 1 (2 with VALIDATION = 1, 1 with 0): the 32-bit launcher BeamNG.drive.exe died right after its "Disk Cache features" line, `[mach_exc] UNHANDLED #1 pc=0x155616bb0 addr=0xfff80470` (logs/aot-diskcache/beamng-190-cache-on-run-0110.txt), "Game process removed ... BeamNG.drive.exe", BeamNG.drive.x64.exe never started, Dock "exited before a game window appeared". Baseline without the lines started x64.exe normally. The exact faulting code (pc 0x155616bb0) is not symbolized: that the cache code itself writes there is UNPROVEN; that turning the cache on causes it is 3/3 vs 0/1. Same area as FEX-Emu/FEX#6072 (open, WoW64 code cache fixes). On 190 there is NO config-only workaround (env lines reach every process of the session), so the cache test waits for a build with rev 2.
4. One init line: `[disk-cache] rev=aot-diskcache-1 init reading= writing= validate= entries= file_bytes= cap_bytes= mapped= path=`.
Checks done: patch applies clean to the 190 tree (= 188, same file size/date); clang++ 18 -std=c++20 -fsyntax-only of DiskCache.cpp in the real FEX tree with generated config/IR headers, 3 ways (plain, FEX_IOS_HOST, FEX_IOS_HOST+arm64ec): clean. NOT checked: the `_environ` (Windows) line in a mingw build (same use as ARM64EC Module.cpp:1864), not device-tested.

## Off switch
`env.FEX_DISKCACHE = 0` (the default; FEX's own switch). With it off, `DiskCache::Init` returns on its first line, so none of this patch runs and nothing changes for any game. There is no separate MADEIRA_ switch because every changed line is behind FEX_DISKCACHE.

## Per-game lines (the game's OWN config only, rule 8)
Run 1 and 2 (fill the cache, then validate: hits are compared with a fresh compile, never executed):
```
env.FEX_DISKCACHE = 1
env.FEX_DISKCACHEVALIDATION = 1
env.FEX_DISKCACHEANONCACHING = 0
env.FEX_DISKCACHEFILEMAPPING = 0
env.FEX_DISKCACHEMAXFILESIZE = 268435456
```
Run 3 and 4 (real use): same lines with `env.FEX_DISKCACHEVALIDATION = 0`. Later, for Unity/Mono games (RimWorld, Silksong) try `env.FEX_DISKCACHEANONCACHING = 1` (their game code is anonymous JIT code, so with it off they only cache DLL code).
Delete the cache: Files > Madeira > wine prefix > drive_c > users > (user) > AppData > Local > fex-emu > DiskCache (the init line prints the exact path). Delete it after a game update, after a crash right after a Jetsam kill, or if it passes ~300 MB.

## What to measure (retest row 126)
Satisfactory, then RimWorld, then Silksong. Tap-to-menu time and tap-to-gameplay time for: no lines (baseline), run 1 (cold), run 3 (warm). From each log: the init line, and the last `[disk-cache] ... hits= misses= stores= lookup_ms= jit_ms=` line. Validation runs: grep for `DiskCache: validate host code mismatch` and `DiskCache: validate` size lines. Pass = warm run starts faster with hits > 0 and no new crash. Fail = crash, or mismatches in validation, then delete the lines and the folder.

## Same-fix group / other games (rule 16)
Shared path: FEX JIT code buffer. Only games with FEX_DISKCACHE = 1 run any of it. Overwatch and Halo MCC: refused automatically while their block ring is on.
