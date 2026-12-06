# Build list and startup check: spec for the build thread and the iPad driver (Dec 6 2026)

Approved by Cameron Dec 6 (connected-system proposal, items 1, 6, 7). Rules: PROJECT-INSTRUCTIONS.md 3, 18, 19; detail RULES.md 3, 18, 19.

## A. Build thread: write `builds/<N>/` on the PC for every build from 191
Folder: `C:\Users\cam\Desktop\claudepot\builds\<N>\` (closeout copies it into project files).

1. `manifest.tsv`, one row per fix in the build, tab-separated, with this header line:
   `fix	step	commit	in_ipa	switch	default_internal	default_public	kind`
   - fix = the pending-prs folder name (exact).
   - in_ipa = yes / no / src (from fix-markers.sh: marker found in the IPA, missing, or a src: marker).
   - switch = the off line's key, e.g. `env.MADEIRA_GUEST_REGMEM` (or `none`).
   - default_internal / default_public = the value the build really uses (from the catalog's default and "test default" columns), e.g. `1` / `0`.
   - kind = fix / trace / feature (from the fix's header if it has one, else your best reading, marked `?`).
   How: add two optional columns to `fix-markers.txt` lines: `commit | file | text | folder | switch`, and have fix-markers.sh print the manifest rows as it checks each marker. Fixes with no marker line get a row with in_ipa = `unmarked`.
2. `notes.md`: what you already write in next-build-checklist.md for the build (base branch, head, steps, what's in and out, host tests). next-build-checklist.md is frozen after 191's entries.
3. `hashes.txt`: sha256 of the iPhone, iPad, public-ID IPAs and the source zip.
4. `hosttests.txt`: pass/fail per host test.
5. Report the build in the fixed order (RULES.md 3): startup check, new and ON, new and OFF (why), older fixes still OFF (count), not checked. The sweep's Better / Worse / Same list is added later by closeout.

## B. App: one startup log line (small, for 191 if it fits)
At app start, after the catalog is loaded, log once:
`[fixes] build <N> stamp=<0|1>: <X> on, <Y> off; off: <comma list of fix switches that are off>`
Use the same catalog columns as the test-default work (laptop job L). Off switch: none needed (log only).

## C. iPad driver: startup check before anything else on a new build
1. Install the iPad IPA via KravaSigner over the current app (his OK Dec 6, rule 0i).
2. External drive plugged in.
3. Open Madeira: library visible within 60 s. Screenshot.
4. Start one internal-drive game and one external-drive game to their menus. Screenshot each.
5. Check the log: `[build]` line = N, and the `[fixes]` line is present (once B ships).
6. Write `startup.md` (PASS/FAIL, times, screenshot names, log file) next to the build's logs; tell the build thread and the coordinator. Only on PASS does the sweep start and is Cameron told the build is ready.
On FAIL: report the exact failing step and the crash report or log line; the build thread fixes and makes N+1.

## D. Sweep results file
Write `sweep.tsv` for build N: `game	drive	depth	verdict	log_file	notes` with depth = launch / menu / menu input works / gameplay and verdict = IN GAME / FAIL / UNSURE (RULES.md 17). Closeout compares it with N-1.
