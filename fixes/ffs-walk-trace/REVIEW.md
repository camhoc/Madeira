# REVIEW ffs-walk-trace-1 (author's own check, rule 0f; Dec 4 2026)
- Off by default: `madeira_ffs_walk_trace` is 0 unless loader.c reads MADEIRA_FFS_WALK_TRACE=1 at 64-bit process start. Off path = one global load + return.
- No environment read, no allocation, no lock in the exception path. Reads only: PEB loader list (lock-free, bounded), headers/.hexpthk/.text/export table of DLLs whose path starts with C:\windows\system32\ or C:\windows\sysx64\.
- Risk: if a module is unloaded while the list is walked the read can fault inside the exception path. Bounded by the cap (88 lines) and by being off by default. Not seen/tested.
- Risk: `flag()` comes from cs_x64_fastpath.c (same translation unit, loader.c).
- Syntax check: PASS (clang 18 arm64ec target, -fsyntax-only) for loader.c and signal_arm64ec.c. Real build: NOT done. Device: NOT tested.
- Matching math checked offline against the 182 run with tools/ffs-walk/ffs_walk.py (same first-instruction rule): VirtualProtect matches 0x70CED96C14.
- Licence: LGPL-2.1+, our own. No AGPL. No outside code.
- ConfigCatalog: MADEIRA_FFS_WALK_TRACE is new; add a catalog entry if the catalog check requires one (not done here).

## rev 2 (Dec 4, after the build-189 read-through)
Finding confirmed: rev 1 stopped only when BOTH the match cap and the no-match cap were hit, so a run with no matches kept scanning every system DLL on every read fault. Fixed: total scan cap (2048 per process, match or not), stop at the match cap alone, and faults inside a loaded module are skipped before any scan. Log tag is now `[ffs-walk] v2`. Syntax check re-run: PASS (loader.c, signal_arm64ec.c). x64-api-bodies-1 still applies on top (checked). Limit to know: a wild read that comes after 2048 checked read faults is not named.
