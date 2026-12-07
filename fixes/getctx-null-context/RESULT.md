# RESULT: getctx-null-context (laptop, Dec 7 2026), step 93
PASS. Not in the step-92 tree; applies --fuzz=0. Added as step 93 on fix/build-0.2.184 (all of 02-41 and 60-94 apply on both 183 trees).
- llvm-mingw arm64ec syntax compile of wine/dlls/ntdll/signal_arm64ec.c: 0 errors, 18 warnings (same as before).
- Review: the NULL check comes before anything reads the pointer; the old body is unchanged behind a forward-declared static. Windows also returns STATUS_ACCESS_VIOLATION here. The env read is safe: a 2-WCHAR buffer, so anything except "0" (including too long) means on. Logs at most 8 lines.
- Laptop: new catalog key env.MADEIRA_GETCTX_NULL, default 1 (on in every build, so no test default); inventory row added.
- check-ctx-fp PASS. Rebuild: Wine PE ntdll arm64ec; regenerate ConfigCatalog.
