# dock-client-202611 (job G): Nov 13 2026 Steam client layout

Review: PASS (laptop), second review: PASS (independent reviewer agent, own scripts; 3 minor doc/log items, all fixed).

Step 83 on fix/build-0.2.184 (build 191). Full write-up: madeira-dock/docs/CLIENT_LAYOUTS.md, "November 2026 build".

## Provenance
- Valve CDN steam_client_win64, manifest 1794536281, bins_win64.zip.119a2159... sha256 5c9337cc... = the manifest. Its steamclient64.dll is byte-identical to the PC copy (sha256 669fa08e..., 26,787,480 B, PE ts 1794535322).
- Authenticode (Linux, no execution): image hash = signed digest, RSA signature valid, signer Valve Corp., chain to DigiCert Trusted Root G4 OK. Same check passes on the Jan DLL (win32 manifest 1769731672 still served).
- UNPROVEN: the players' file hash (reports kept only the timestamp).

## Main finding: slots moved
The Nov build inserts IClientUserMap slot 80 (OnSiteAssociationApproval). Called slots that moved: BIsSubscribedApp 181->182, GetSubscribedApps 182->183, CanLogonOffline 214->215, LogOnOffline 215->216. On the Nov table, 181 and 214 are other methods. So a plain third table entry would NOT have been enough. These four slots are now per layout (client_layout.h slot_*; session.c uses them; Sep/Jan stay 181/182/214/215).
Unchanged: user 1,4,5,6,49,50,56,67,70,71; app manager 2,5; all friends slots; shared connection 0,2; CSteamClient 8,13,33,43,69 (accessors return +0x18/+0x20/+0x90/+0x118, and the bundle constructor stores those objects there).

## ABI
All called wrappers have identical normalised code Jan vs Nov, apart from the known equivalent sign test and IPC ID constants (8 changed; internal to Valve's DLL, Dock does not use them). CSteamClient slot 33 has reordered loads only. RequestCustomBinaries dispatcher, callbacks 1020024/1020025, and launch callback 1270027 (size 524) are the same in both.

## Changes
- client_layout.c: third entry, revision 202611, 34 RVAs (friends + shared connection pinned too), slots 182/183/215/216.
- main.c: switch MADEIRA_DOCK_CLIENT_<revision>=0 (202601 unchanged, new 202611; Sep none).
- tools/check-client-layout.py: per-layout slots, per-revision IPC IDs, names checked for every moved slot, negative control (slot 70 fails the slot-71 check). PASS on Nov and Jan DLLs.
- tests/test-client_layout.c: Nov selection, changed/partial hash rejection, per-layout slots, Jan slots fail on the Nov table.
- docs: CLIENT_LAYOUTS.md section, docs/MADEIRA_DOCK.md switch row.

## Checks
madeira-dock tools/check.sh PASS (ASan/UBSan); build/madeira-dock/build.sh --check builds (dock-patches 0001-0009 on top, -Werror); check-privacy PASS; tests/host/check-dock-*.py: no new failures (contract 4, friends 2, gdi-section 1, start-screen 4 are the same on the base tree). Applies at fuzz 0 on both 183 trees after 02-82.

## Not covered
Device behaviour (needs a prefix on the Nov client). No WinVerifyTrust run. Sep DLL not re-checked (values unchanged). The app's steam-pin-client/steam-pin-cfg still only pin the Jan build.
