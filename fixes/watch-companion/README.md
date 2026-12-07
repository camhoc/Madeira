fix: watch-companion
kind: feature
off: env.MADEIRA_WATCH = 0        (phone side; the watch app itself is only embedded when tools/embed-watch.sh is run)
test-default: off (until the sign test below shows KravaSigner keeps Watch/)
games: all
retest: none
status: written

# Madeira watch companion (stage 1)
Shows the running game and build number, alerts on crash / download finished, Quit button.

Pieces
- watch/Sources/*.swift: SwiftUI watch app (no Xcode project; built by embed-watch.sh with swiftc, so the iPhone project file is untouched).
- watch/embed-watch.sh: builds the watch app and copies it into Madeira.app/Watch/ in an unsigned .app, before the IPA is signed/zipped. Not run = no watch app = iPhone app unchanged.
- app/WatchBridge.swift: iPhone side (WatchConnectivity). Inert unless a watch is paired AND env.MADEIRA_WATCH != 0.
  Add the file to the Madeira target (one line in project.pbxproj, or drop in app/Madeira/ if the target uses a folder reference). No other app file changes in stage 1.
- app/0001-fpsoverlay-watch-stats.patch: FPSOverlay.swift sends fps, memory, thermal to the watch once a second and hides the on-screen overlay when env.MADEIRA_WATCH_HIDE_OVERLAY = 1 or the watch toggle is on. Overlay math is unchanged; hidden = opacity 0, timers keep running. Off: env.MADEIRA_WATCH = 0 stops sending, and the overlay then only hides if MADEIRA_WATCH_HIDE_OVERLAY = 1.
- Call sites (stage 2, not wired yet): WatchBridge.gameStarted(name:), .gameEnded(crashed:), .downloadFinished(name:).

FIRST TEST (decides everything): build an IPA with Watch/ embedded, install with KravaSigner, then check on the iPhone that the Watch app list shows Madeira. Online (Dec 7): nothing found on KravaSigner and watch apps (no docs, no issues). Related, unproven for us: Apple forums report enterprise/ad-hoc distributed iOS apps not installing their watchOS app (developer.apple.com/forums/thread/740031 and /827053), and watch installs need the profile to include the watch bundle ID (<id>.watchkitapp), which free-account signers may not create. Expect the watch part may be dropped or fail to install; the iPhone app is unaffected either way.
Not compiled yet: needs Xcode (laptop 10.0.0.143 compile check).
