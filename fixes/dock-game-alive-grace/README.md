# dock-game-alive-grace: keep a Dock session while the game window still draws (for build 185+)

Thread "Fix Cyberpunk not launching", Dec 2 2026. Base: source/madeira-0.2.181. Swift only (Library.swift + one ConfigCatalog line). NOT compiled, NOT device-tested, NOT reviewed by a second reader.

## Evidence (Cyberpunk 2077, 184, iPad16,8; log logs/cyberpunk-184-2026-12-02/cp-poolb-no-hold-11-24.txt)
- 11:24:36.6 `Game process removed: AppID 1091500 ...redprelauncher.exe`; 11:24:41.08 `[child-end] dockhost.exe status=0x0 lived=22.80s`; 11:24:41.50 `[steam-host] ml1830 launch-game-ended=1` and `[dock-status] host-ended result=0 starting=1`. No `Game process added ... Cyberpunk2077.exe` before that (the good Dec 1 run added it 3.3 s after the removal).
- The game exe kept running and drew (`PS compiled for DUAL-SOURCE blending`, `game shown (game-window)` +52.2 s). Then Library.swift:2101-2107 closed the session: `[frontend] the Dock game ended and Steam shut down; closing the desktop` (log line 26305, after the game window), `[game-end] ... exit code -1 (redprelauncher.exe ...)`, session-summary `43 s, 0 s with frames`.
- Why the host ended early (the race itself) is in the native Dock host, not in this tree: UNPROVEN beyond the two timelines.

## Change
Library.swift poll: tracks `madeira_shown_frame_count()` (frames of game windows, not hidden desktop windows) and its last-change time. The "host result 0 -> winios_close_desktop()" block now waits while the game window presented a frame in the last 10 s; logs `[dock-game-alive-grace] ...` once. When the game stops drawing the old behaviour runs 10 s later.

## Off switch
`env.MADEIRA_DOCK_GAME_ALIVE_GRACE = 0` (madeira.cfg), restores the old behaviour.

## Not done / risks
- A visible desktop could keep presenting frames after the game exits, so a session might not close by itself: unproven; `madeira_shown_frame_count` should exclude hidden desktop windows only. The existing "Close Madeira offered" path stays.
- DockStartScreen.swift:346 still sets the starting-screen failure text for result 0 while `launching` (the 11 s before the game window); not changed.
- Native host side (why launch-game-ended fires) needs the Dock host source (asked from the laptop: source/extracts-185).
- Retest: Cyberpunk 3 launches on the build; also one game that exits normally (e.g. Terraria quit) to see the session still returns to the library within ~10 s of the last frame.
