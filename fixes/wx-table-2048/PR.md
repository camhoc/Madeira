# wx-table-2048 — Dec 4 2026, "Speed up Elden Ring and RE5 starts" thread

Patch: `wx-table-2048.patch` (Wine, build/ntdll-unix/signal_arm64_ios.c; made from the **184** source copy, two one-line changes, so re-check the context against the current tree). **Not compiled, not device-tested.**

## What
Raises the two tables of the existing opt-in "page-granular W^X" path (ml691-695) from 256 to 2048 entries: `IOS_WX_MAX` and `WX_SLOTS`. Nothing else changes. Threshold stays 32.

## Off switch
The whole path is already OFF by default and only runs with `env.MADEIRA_WX = 1` (`[wx] ml695 MADEIRA_WX=(unset) -> W^X DISABLED`). With the switch unset this patch changes nothing but 28 KB of static table.

## Why (log: PC logs\sweep-184-full\41-Resident-Evil-5.txt, build 184)
- RE5's 6,000,000 trapped writes are NOT FEX's self-modifying-code traps. They are Wine's Mach handler emulating stores into executable pages one at a time: `[fault-cost] ml685 emulated-store faults=6147804 total=40116 ms avg=6525 ns`.
- 71% come from ONE copy loop writing one byte at a time: `pc=0x1736a2768 blockRIP=0x13e3eac hits=4271905 page=0x7206070000 pages2slot=261 | ml725 span=[0x7206070004..0x7206482f24] =4171KB stride=1 restarts=0 pages>=64`.
- The existing demote path would stop trapping a page after 32 writes, but it is off (`MADEIRA_WX=(unset)`) and its table holds 256 pages; that one loop alone had touched 261 pages when the run ended, plus ~128 more from the 2 MB span.
- FEX hot pages were off in the game process (pid 104: `[smc-hot] wow64: hot SMC pages off (threshold 0 ...)`) and no `[smc-hot] page ... took` line exists, so MADEIRA_SMC_HOT_PAGE is not what decides this path. That removing it helps is unproven.

## Risk (from the source's own comments)
ml692 (table change + threshold 8 together) crashed; ml695 turned the path off by default for stale-translation and address-reuse hazards. This is a per-game test switch, not a default.

## Online
Nothing found for RE5 + slow unpack on FEX/box64/Wine ARM (Wine bug list and CrossOver forum hits are GFWL/xlive). Earlier hits (willfaust/FEX PR 21, Madeira PR 518, FEX 6023/6127) are FEX-side SMC and do not touch this Wine-side path.

## Credit / licence
Ours. Wine LGPL. No outside code.
