fix: wmgl-complete
kind: feature
off: env.MADEIRA_GL_PICKER = 0   (hides the OpenGL picker; the 4.6.0 library only matters with gl-backend = wmgl)
test-default: on (UI picker; nothing changes unless someone picks WineMetalGL)
games: doom-2016, all OpenGL games
retest: row 133
status: queued

# wmgl-complete: the rest of BOR1NG's WineMetalGL (camhoc/Madeira PR 8)

Written Dec 7 2026 by the thread "Bring all of BOR1NG's WineMetal GL into our builds".
Credit: BOR1NG (GitHub aaf2tbz), PR https://github.com/camhoc/Madeira/pull/8 (commit 077a8ac6, the picker).
WineMetalGL itself: metalsharp/WineMetalGL, LGPL-3.0-or-later, unmodified dylib.

## What 191 already had (checked in the 191 source zip and IPA)
- wmgl backend in build/win32u-unix/opengl_ios.c (150 mentions; IPA string "wmgl unavailable, falling back to OpenGL ES").
- gl/libwinemetalgl.dylib in the IPA, but version 4.4.0 (libwinemetalgl.version), minos iOS 26.0.
- glIsSync(NULL) fix in-tree: wine/dlls/opengl32/unix_private.h line 66 `return sync ? ... : NULL;`.
- wined3d accepts gl-backend = wmgl (WineProcessBridge.m, Library.swift note).
- Our own gl-trap-missing (step 66) string is in the app binary.

## What was missing (this fix adds it)
1. The OpenGL picker in Settings > Display and Graphics (PR 8 commit 077a8ac6). 191's app binary has none of its strings.
   Choices: Automatic, Zink on MoltenVK, WineMetalGL on Metal (experimental), OpenGL ES. Writes gl-backend to madeira.cfg;
   Reset to defaults also clears gl-backend. Off: env.MADEIRA_GL_PICKER = 0.
2. WineMetalGL pin 4.4.0 -> 4.6.0 (PR 8 pinned 4.4.1 because 4.4.0 needs iOS 26; 4.6.0 is the newest release with an iOS package).
   4.6.0 ios-core SHA-256 b4a67584...e9ef82 (downloaded Dec 7, package's own SHA256SUMS all OK, device dylib minos 17.0).
   driver.h diff 4.4.1 -> 4.6.0: only adds WMGL_ERROR_NO_DEVICE (5) and makes the Metal device lazily; no ABI break.
   fetch.sh ran against the real 4.6.0 package and staged the dylib + 8 licence texts.
   Notices (3 files), docs/LICENSING.md, docs/WINEMETALGL.md updated; tests/host/check-winemetalgl.py now reads the version from fetch.sh
   and checks the picker.

## Not taken from PR 8, on purpose
- "No <= or >= on a Date" (commit 420edd76): only needed for builds made with the iOS 27.3 SDK. 191's app binary says SDK 27.1. Take it if the build Xcode moves to 27.3.
- BOR1NG's private named-stub GL trap: not public; our own log-only gl-trap-missing is already in.

## Checks done
- Patch made against the 191 source zip files (diff -ruN a b). Bracket balance of Library.swift unchanged.
- fetch.sh run end to end against the real 4.6.0 package (with shasum).
## Not checked
- NOT compiled (no swiftc here): laptop compile check needed. Not run on a device. The picker has not been seen on screen.
- Build thread: re-run build/winemetalgl-ios/fetch.sh (delete toolchains/winemetalgl-4.4.0-ios-core.tar.gz is not needed; the new name differs).
