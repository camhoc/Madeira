# RESULT: watch-companion (laptop, Dec 7 2026), step 95
PASS for what Ubuntu can check. Added as step 95 on fix/build-0.2.184; all of 02-41 and 60-95 apply --fuzz=0 on both 183 trees.

Checked
- (1) WatchBridge.swift added to the Madeira target (pbxproj A1WB0001/A2WB0001). FPSOverlay patch: hunk 2 applied; hunks 1 and 3 failed on context (this FPSOverlay has no blank line after memMB, and memoryWarning follows thermalState), so I placed them by hand with the same lines. Whole-app typecheck with 02-95: only Squeeze. No stub needed: the iOS SDK here has WatchConnectivity, so the real #if branch was typechecked.
- Watch app vs the iOS SDK (no watchOS SDK): the only error is the iOS-only WCSessionDelegate methods, which watchOS does not need. The rest typechecks.
- (2) embed-watch.sh read: the layout (Watch/MadeiraWatch.app, WKApplication, WKCompanionAppBundleIdentifier, <id>.watchkitapp, arm64_32 + arm64 lipo) looks right for a single-target watch app. bash -n OK. Not run.
- (3) Catalog: env.MADEIRA_WATCH default 1, env.MADEIRA_WATCH_HIDE_OVERLAY default 0 ("App & front end"). No test default: on already, inert without the watch app. The embed script is not called by any build script (host test checks it).
- New tests/host/check-watch-companion.py: 9 PASS.

Laptop changes
- WatchBridge reads both switches with MadeiraConfig.flag (madeira.cfg first, then the environment). It read ProcessInfo only, so a madeira.cfg `env.MADEIRA_WATCH = 0` would not have worked.
- didReceiveMessage hops to the main thread before touching game/hideOverlay (they are also used by the overlay timer on main); the off check stays first.
- embed-watch.sh refuses anything but an .app folder (it does rm -rf "$APP/Watch"), and copies CFBundleShortVersionString/CFBundleVersion from the iPhone app (Apple's tools expect the companion's to match). It also adds CFBundleInfoDictionaryVersion.

Could not check
- watchOS compile, the embed script run, signing/KravaSigner install, and anything on a phone or watch. Stage-2 call sites are not wired (gameStarted/gameEnded/downloadFinished), so the watch shows no game name yet. The Quit button sends nothing useful until gameStarted is called (the bridge requires a game).
- Note: patch does not keep the exec bit; run with `bash build/watch-companion/embed-watch.sh`.
