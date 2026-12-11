fix: bcd-optin-dlls
kind: feature
off: env.MADEIRA_OPTIN_DLLS = 0        (or no line: nothing is linked; a link left by an earlier session is removed)
test-default: off (does nothing unless a game's OWN config lists DLL names; rule 3 Dec 9)
games: watch-dogs (owned), meccha-chameleon, the-plucky-squire, disney-speedstorm, bright-memory-infinite, football-manager-2020, forza-horizon-4 (the imported BCD lists that still name a DLL; see "Per-game lines")
retest: row 135
status: queued (for the next build after the test-plan OK; apply with apply.py, compile check by the build thread)

# bcd-optin-dlls: BCD's env.MADEIRA_OPTIN_DLLS, ported (Dec 9 2026)

Thread "Port BCD's DLL and wintypes code". Cameron's rule 5 change (Dec 9): BCD code may be copied with credit.
Credit: BCD by thebcd69 (https://github.com/thebcd69/bcd-games, commit c3e6e1b, BCD 0.1.1005). The dxdiagn
patch script is by Russell Barton (GPL-3.0-or-later), taken via BCD. Every copied file keeps its header; the new
code says "Modified by camhawk, 2026-12-09". BCD Material is GPL-3.0-only + LICENSE-BCD.md (copied into
build/wine-pe/bcd-patches/): any build carrying this must post full source and show the Credits line
"Includes work from BCD by thebcd69 (https://github.com/thebcd69/bcd-games)".

Online (Dec 9): searched the Unity IL2CPP wintypes / api-ms-win-core-winrt-robuffer c0000135 and Wine wintypes MRs.
Found [Wine MR 7597 wintypes IBufferByteAccess](https://list.winehq.org/hyperkitty/list/wine-gitlab@list.winehq.org/thread/ML4SHWH7G3RNAFWOL2UJNMJBX2RSE6RW)
(approved 2025, already in our Wine) and [Wine bug 49477 "some api-ms-win-core-* not found"](https://list.winehq.org/archives/list/wine-bugs@list.winehq.org/thread/QYQQBOFYKD7PHJH6O7X33OWUB6F5C45Y).
BCD's own PR list could not be read from here (GitHub page blocked to the fetcher, repo not in this session's scope).
Nothing found that changes the plan.

## The main finding: most of it is already in our build
BCD's farm ships only a small Wine set; every extra DLL is opt-in per game. OUR farm
(build/wine-pe/build-modules.sh default list + farm-modules.txt) already ships, to EVERY session:
wintypes, dxva2, tbs, wmadmod, msi, mspatcha, odbccp32, sxs, rstrtmgr, qwave, sensapi, ddraw, oledlg, fwpuclnt,
httpapi, gameinput, twinapi.appcore, msvcp_win, sfc, sfc_os, mscms, windows.gaming.ui.gamebar, coremessaging,
xinputuap, glu32, tdh, dxdiagn (stock), setupapi/combase/kernelbase (stock).
(checked: public 181 tree app/Madeira/arm64ec-windows and build-modules.sh; the 194 tree is being checked, see Status.)
So env.MADEIRA_WINTYPES = 1 (BCD's other switch, 20 rules) needs NO engine code here: wintypes.dll is in every
session already. Same for most OPTIN_DLLS names. The importer now counts those lines as satisfied
(pending-prs/bcd-recs-import/tool/bcd_import.py, v2 below).

## What this fix adds (only what is really missing)
1. app/Madeira/WineProcessBridge.m: madeira_link_optin_dlls(), BCD's reader, adapted. After the farm pass it links each
   listed `<name>-optin.dll` as `<name>.dll` (sysx64, plus system32 in an ARM64EC session) for that session only; removes
   such links when the next session does not list them; dbgcore.dll -> dbghelp.dll when dbgcore is listed and not
   shipped; logs `[optin-dlls] ... already in every session's farm` for names we ship, and says plainly when a name
   is not in the build. MADEIRA_WINTYPES = 1 is only logged. Both variables are cleared when the session ends.
2. build/wine-pe/build-optin-dlls.sh (run by the build thread after build-modules.sh):
   - stock DLLs we do not ship, as `<name>-optin.dll`: evr, mfplay, avicap32, xpsprint, ntdsapi, bluetoothapis
     (any that a build already ships under its plain name is skipped).
   - patched copies of DLLs we DO ship, via BCD's scripts in build/wine-pe/bcd-patches/:
     combase (implicit MTA), dxdiagn (Initialize without devenum). NOT setupapi: Wine 11.22 has no devinst_table any
     more (devices go through CM_Locate_DevNodeW), so the race BCD's lock fixed does not exist in our Wine; BCD's
     script finds 0 anchors there (checked Dec 11 against wine-11.22 from the GitHub wine-mirror). The Wine file is restored after; the shipped DLL is
     untouched; a patch whose anchors are missing builds nothing and says so.
3. Not ported (separate, bigger jobs; rules stay held): mfasfsrcsnk + wmvdecod (needs BCD's FFmpeg winedmo: RE2/3/7,
   DMC HD), msvproc (needs BCD's WG_VPROC winegstreamer code: Hollow Knight, Cult of the Lamb), sapi (Speech/Common
   path: Pentiment), kernelbase-optin (ZERO_MITIGATION_POLICY: Trackmania, which has 5 other blockers), BCD's *_SRC
   DLL switches (report D4: not ported on purpose).

## Same-fix groups / clash check
- Cross-check C-table: no item covers OPTIN_DLLS; D4 recommended porting OPTIN_DLLS only, not *_SRC. Done that way.
- Our own pending-prs/dbgcore-optin (183 ledger) and gamingtcui-stub (superseded, gamingtcui ships since 187):
  the reader's dbgcore link only acts when no dbgcore.dll ships, so it cannot fight a shipped dbgcore.
- The farm pass runs first and relinks every shipped name each session, so a patched -optin link can never outlive
  its session for a shipped name; the cleanup loop covers names the farm does not ship.
- Retest after this lands: Watch Dogs (owned, dxdiagn+ddraw), plus a launch check of the "covered" owned games
  Bloons TD 6, Risk of Rain 2, Slime Rancher 2, PAYDAY 2 (their BCD rule only asked for DLLs we already ship).

## How to apply (build thread)
1. `python3 pending-prs/bcd-optin-dlls/apply.py --check <tree>` then `apply.py <tree>`: 3 anchor edits in
   app/Madeira/WineProcessBridge.m (the function, one call after the farm pass, two unsetenv at session end) and copies
   build/wine-pe/build-optin-dlls.sh + build/wine-pe/bcd-patches/, then regenerates ConfigCatalog.generated.swift
   (gen-config-catalog.py; without it --check fails on the 2 new keys, found by the build thread's compile check). Anchors checked Dec 11: found once each in public 181
   and in willfaust/Madeira main fbad430. Refuses to change anything if an anchor is missing; safe to run twice.
2. After build-modules.sh: `build/wine-pe/build-optin-dlls.sh`. It prints what it skipped. The IPA must carry the new
   arm64ec-windows/*-optin.dll files (same folder as every other farm DLL).
3. Off: no line, or `env.MADEIRA_OPTIN_DLLS = 0`. Build-side off: `MADEIRA_OPTIN_BUILD=0` (no -optin files at all).
4. Licence: copy build/wine-pe/bcd-patches/LICENSE-BCD.md to the repo root once, add the Credits line, post full source.

## Per-game lines (ON only for these games, through the imported BCD lists, never madeira.cfg)
Imported lists in pending-prs/bcd-recs-import/out-optin/ (importer v2, re-run Dec 11 with the REAL 199/200 listing;
104 lists, was 72; 19 more "covered") carry:
```
Watch Dogs (243470):              env.MADEIRA_OPTIN_DLLS = dxdiagn
The Plucky Squire (1627570):      env.MADEIRA_OPTIN_DLLS = mfplay
Bright Memory: Infinite (1178830): env.MADEIRA_OPTIN_DLLS = mfplay
Disney Speedstorm (1537830):      env.MADEIRA_OPTIN_DLLS = mfplay
Football Manager 2020 (1100600):  env.MADEIRA_OPTIN_DLLS = avicap32
MECCHA CHAMELEON (4704690):       env.MADEIRA_OPTIN_DLLS = combase
Forza Horizon 4 (1293830):        env.MADEIRA_OPTIN_DLLS = gamingtcui   (BCD also listed dxva2, which already ships)
```
Rotfront (4502770): BCD's dbgcore becomes OUR existing switch `dbgcore = stub` (our own dbgcore-optin.dll, fix
dbgcore-optin, 183; WineProcessBridge.m:1461 in build 200 per the build thread). 105 lists in all. The reader never links or removes dbgcore-optin.dll, so the two cannot fight (added Dec 11
after the real listing showed the file).
On a build without this fix these lines do nothing (an env value nobody reads). 18 more BCD rules are "covered": they
asked only for DLLs our farm already ships, so nothing is imported for them. The farm list the importer used is
farm-listing-used.txt = the real arm64ec-windows of the 199 IPA (build 200 is identical). Note: 199/200 do NOT have
gamingtcui (187/188 did), so gamingtcui is now in build-optin-dlls.sh's list. The 198 IPA (717 files) already ships
evr, mfplay, avicap32, xpsprint, ntdsapi and gamingtcui as plain DLLs; on a 198-based tree the script skips them.

## Compile check (build thread, Dec 11, PC, test/batch1-200 scratch copy, branch test/bcd-optin-dlls 96e521d4)
WineProcessBridge.m: 0 errors, the same 2 warnings as without the port (file compiled alone, no app link).
build-optin-dlls.sh against build 200's 432-file folder, rc 0: mfplay, avicap32, xpsprint, ntdsapi, gamingtcui,
combase (2 edits, BCD verify OK, 355 exports), dxdiagn (3 edits, verify OK) built as -optin; evr and bluetoothapis
skipped (already ship); no missing-import warnings. Catalog --check failed -> apply.py now regenerates it.

## Status
- Dec 11: apply.py replaces the 181-based diff; anchors found in 181 and upstream fbad430. BCD's combase and dxdiagn
  scripts apply cleanly to wine-11.22 (2 and 3 edits); our Wine branch may differ in those files, the build script
  then skips that DLL and says so. Not compiled in the real tree (no iOS toolchain here): compile check = build thread.
- Author's check: Objective-C syntax check (re-run Dec 11, -Wall -Wextra, clean) of the new function with stub headers (clang -fsyntax-only, passes); build
  script tested with a mock tree (stock path builds and names -optin files, skips shipped names, refuses an unconfigured
  build tree for the patched path). Real compile check: laptop/PC, not done.
