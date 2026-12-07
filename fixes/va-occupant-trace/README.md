fix: va-occupant-trace
kind: trace
off: env.MADEIRA_VA_OCCUPANT_TRACE = 0
test-default: on (log only, failure path only, read-only)
games: beamng-drive (any game that hits "[va-scan] FAILED" in the 64-bit guest band)
retest: none yet (BeamNG run to ~4 min gameplay on the next build)
status: written

# va-occupant-trace: name what fills BeamNG's memory map
Written Dec 7 2026, thread "Keep BeamNG from crashing in gameplay". Cameron said yes to code work (Dec 7 23:14Z).

## Why
190 iPhone, BeamNG.drive x64, three runs (broad swap 01:28, classic 01:41, blocks 01:47, Dec 6). ~4 min into gameplay
1 MB allocations are refused, the shader compiler fails ("error X3093: out of memory while parsing") and the game
exits `status=0x80000101`. Proof lines (run 01:47, BeamNG.drive.x64.exe-2026-12-06_01-47-22.txt):
- `[va-scan] FAILED window=0x7100000000..0x7200000000 size=0x40000 ... tries=684 skips=684 ... maxgap=0x1800000 ... firstfail=0x7100090000 errno=17(File exists)`
  Wine's own list still has gaps (up to 24 MB) in the band, but EVERY gap is occupied on the host (skips == tries).
- `[mmap-place] ml1027 NO GAP FITS size=0x810000 after 189171 regions ... largest gap 5 MB` (the unclamped fallback finds nothing either).
- Usable VA is small to begin with: `[va-gaps] ==== end: 27558 MB (26 GB) usable outside the carveout ====` (64-448 GB is iOS's GPU carveout).
So the guest band is filled by host mappings Wine has no view for. WHO makes them is unproven: candidates are Metal/DXMT
buffers, IOSurfaces, the swap file, FEX, or Wine frees that leave the host mapping. The existing describe line only runs
for the first 12 failures and prints no Mach tag, so no log names them.

## What it does
On each `[va-scan] FAILED` (first 48, then every 256th), walks the kernel's regions across the failed window with
mach_vm_region_recurse and prints:
`[va-occupant] #N window A..B refused 0xSIZE: X host regions, Y Wine-owned, Z with NO Wine view | first orphan near ADDR: 0x..+0x.. tag=T prot=.. share=.. ref=.. res=..K`
then one `[va-occupant] #N   tag=T: R regions, M MB` line per Mach user tag (orphans only). Tag tells the owner
(e.g. IOKit/Metal/IOSurface tags vs 0 = untagged mmap from Wine/FEX/swap). Read-only, failure path only, under virtual_mutex.

## Patch
va-occupant-trace.patch, against build/ntdll-unix/virtual_ios.c of the 0.2.190 source zip (`patch -p1` at the Madeira root).
Adds one static function after the `find_view` forward declaration and one call after `ios_fex_arena_census` in map_view.

## Checks
- Author check: helper compiled with gcc -fsyntax-only against stub mach/list types (OK). Insertion points matched exactly once.
- NOT checked: real compile in the Wine iOS tree (the build's compile check must do it), device run.

## Next
Next BeamNG run with this build: grep `[va-occupant]`. The biggest orphan tag is the thing to fix (or to steer out of the
band). Same fix group (rule 16): any 64-bit game hitting `[va-scan] FAILED` in 0x7100000000..0x7200000000; trace only, no retest needed.
