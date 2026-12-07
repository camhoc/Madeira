# RESULT: wmgl-complete (laptop, Dec 7 2026), step 92
PASS. Dry-run clean on the tree with 02-91; added as step 92 on fix/build-0.2.184. All of 02-41 and 60-92 apply --fuzz=0 on both 183 trees.
- Whole-app swiftc typecheck with 02-92: only the old Squeeze error. choicePicker/note/current signatures match.
- check-winemetalgl.py PASS (12, incl. picker + notices version = fetch.sh). check-test-defaults.py PASS. check-config-catalog: same Linux baseline failure.
- Catalog: new env.MADEIRA_GL_PICKER, default 1. Chosen: ON in public builds too, so no test default needed. The picker is UI only and writes gl-backend, which All settings already offered; the default backend does not change.
- Laptop changes: 4 stale "iOS 26" WineMetalGL notes now say iOS 17 / 4.6.0 (gl-backend catalog note, docs/WINEMETALGL.md limits list, opengl_ios.c and WineProcessBridge.m comments; comments only in C/ObjC).
- REVIEW.md: agree (credit, LGPL dylib unmodified + dlopen, SHA pin, nothing outside GraphicsSettings).
- Small notes, no change made: the "OpenGL" picker title is not wrapped in L(); the note text does not mention that MADEIRA_GL_BACKEND in the environment wins over the picker.
- Not checked here: the 4.6.0 SHA-256 (no download on the laptop; fetch.sh checks it on the PC), on-screen look, device run.
Rebuild: re-run build/winemetalgl-ios/fetch.sh, then app; regenerate ConfigCatalog.
