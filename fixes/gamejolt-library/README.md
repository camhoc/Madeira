Game Jolt library (Dec 4 2026). Base ef8c484, git am the patch. Settings > Game Jolt > Add a game (paste link). On by default; env.MADEIRA_GAMEJOLT = 0 = off.
Checked: tests/host/check-gamejolt-store.py (source checks pass). NOT compiled (no swiftc in the cloud): needs the laptop or build-thread compile check.
Unchecked: Game Jolt terms (JS page). Website API shape comes from a public downloader script, not tested live (cloud cannot reach gamejolt.com); needs a device test with a free game.
Docs: docs/GAMEJOLT.md. Branch push to GitHub was blocked, so the patch is the source.
