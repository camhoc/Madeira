# supermarket-sim-mip-clamp (for 187)
Adds a recommended list for Supermarket Simulator (Steam 2670630) with `env.MADEIRA_MIP_CLAMP_AUTO = 1` (engine switch already in our catalog: dxmt d3d11_texture_device.cpp).
Credit: idea/numbers from Porthole docs/GAME_FIXES.md (tylerkaska112/Porthole, GPL-3.0-or-later). No code copied, only the setting. Not BCD.
Off switch: delete the line from the game's config. Not device-tested; exe name `supermarket simulator.exe` unchecked.
Not host-tested: tests/host/check-game-recommendations.py MERGED set needs 'supermarket-simulator' added (file not in shared source). Patch dry-run clean on 0.2.181.
Skipped: Rewired WGI auto-detect (WGI_HOST_PADS is already default on in MadeiraApp.swift:49), Witcher3/DL2/VCRT/Rust (already in our tree).
