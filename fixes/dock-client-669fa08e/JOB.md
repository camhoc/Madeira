# Job for the laptop: independent inspection of the Nov 13 2026 Steam client (Dock layout)
Written 2026-11-28 (Fix games not finding Steam thread). Rules: Madeira Dock never takes an ABI from a date, version or interface presence; only an exact sha256 plus verified method addresses (madeira-dock/docs/CLIENT_LAYOUTS.md). Nothing here is coded.

## Why
49 kept Get Help reports (Nov 22-27, builds 0.2.75/0.2.95/0.2.180, ~28 Black Ops II) fail with Dock code 30: session-client-adapter=0, session-unsupported-client=1, client-pe-timestamp=1794535322. Dock supports only two exact builds (Sept 2026 caba4826..., Jan 2026 71b391fe...). Report: reports/dock-unsupported-client-nov13-2026-11-28.md.

## The file
Cameron's Windows PC (regular Steam, auto-updated) has steamclient64.dll:
- size 26,787,480 bytes
- SHA-256 669fa08e259277fbf5a1dfe15ce88afe734e89151194304b44d92f418dcc985b
- PE timestamp 1794535322 (= the players' timestamp, 2026-11-13 02:02 UTC)
Companion steam.exe: 5,830,808 bytes, SHA-256 c97eb13c5a2a0c74aaac61e461a588da3bf8a703be93735a3efa83e71cf8aabf, PE timestamp 1794535241.
Fetch (valid until ~2:26 PM MT Nov 28): `curl -O http://10.0.0.60:52818/steamclient64.dll`, then verify the SHA-256 above before anything else.
UNPROVEN: that the players' scrubbed sha equals this one. The timestamp matches; the hash of the players' file was never kept. Say so in the layout notes.

## Better source (do this too)
Per CLIENT_LAYOUTS.md provenance: fetch the same build from Valve over HTTPS (client-update.akamai.steamstatic.com, manifest + bins zip, check the package sha256 against the manifest), confirm its steamclient64.dll equals the PC copy byte for byte and has a valid Valve Authenticode signature. Keep downloads under .build/ (ignored); no Valve DLLs in the repo.

## What to produce
A third entry in madeira-dock/src/client_layout.c: sha256, a revision label (e.g. 202611), and the RVAs for the struct dock_client_layout fields (client_layout.h): engine_user, engine_result, engine_manager; logon, logged_on, connected, cached, select_account, token; running, subscribed, subscriptions, launch, install_dir (the 14 called methods); ceg_request (IClientUserMap slot 71 RequestCustomBinaries); logon_state, can_offline, logon_offline (slots 5, 214, 215); and the friends/shared-connection block (may stay 0 = feature off, launch unaffected).
Method per the doc: RTTI vtables (CSteamClient, IClientUserMap, IClientAppManagerMap), names via RIP-relative IPC strings, `python tools/check-client-layout.py <dll>` (extend it for the new build), compare against both existing builds, include the negative control (slot 70 must fail the name check). Slots were unchanged between Sept and Jan; check whether they still are.
Then: tests rejecting a changed fingerprint, a switch like MADEIRA_DOCK_CLIENT_202601=0 for the new adapter (e.g. MADEIRA_DOCK_CLIENT_202611=0), docs/CLIENT_LAYOUTS.md update, REVIEW.md, second review.

## Not covered
Device behavior is unproven until an iPad runs Dock on this client (needs a prefix with this client staged; Cameron's iPad has a January client).

## 2026-12-06 update from the build thread
Target DLL is still sha 669fa08e... (PC's C:\Steam copy unchanged; manifest 1794536281 is only the package number). The PC will serve it on 10.0.0.60:52818 (python http.server) when its session is up. 189 pin (SteamRuntime.swift:30) matches only the Jan build 71b391fe; Dock code 30 is session.c:126-131 (engine slot 8 vs layout table, madeira-dock/src/client_layout.c).
