# REVIEW dock-game-alive-grace
Status: author's own check only. NEEDS second review + laptop compile.
- patch -p1 --dry-run on 181 Library.swift/ConfigCatalog: OK.
- Check: madeira_shown_frame_count exists (Madeira-Bridging-Header.h:60) - yes.
- Check: MadeiraConfig.flag default true for unset env.MADEIRA_DOCK_GAME_ALIVE_GRACE (same call as MADEIRA_DOCK_HIDE_DESKTOP).
- Check: the poll block runs every 0.5 s on the main thread; dockShownFrames/dockShownMovedAt are only touched there.
- Check: does a visible desktop present frames after the game exits? If so the 10 s window never expires.
Off switch: present.
- v2 Dec 4: author's own check only (rule 0f). Dry-run OK on 181. Needs Swift compile on the build tree. See README v2 section.
