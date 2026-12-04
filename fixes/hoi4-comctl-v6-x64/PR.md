<!-- claude-projects-attribution: {"github_login":"ft7t8drgwf-wq"} -->
_Requested by **Cameron**_

# 64-bit programs get Common-Controls 6.0 (Paradox launcher installer, HOI4)

**Proof (Sentry GET-HELP-LOGS-1QD, 0.2.72, iPad16,8, game-run.txt, process 011c = 64-bit launcher-installer-windows_2024.14.exe):**
- `[WineProc] winsxs: 10/10 x86 assemblies seeded, 0 skipped` (only x86)
- `011c:fixme:actctx:parse_depend_manifests Could not find dependent assembly L"Microsoft.Windows.Common-Controls" (6.0.0.0)`
- `011c:err:commdlg:DllMain failed to create activation context, last error 14001`
- `Error 0x80070583: Failed to create wixstdba main window.` then exit 1411 (0x583 = ERROR_CLASS_DOES_NOT_EXIST), dowser.exe exit 1.

**Two parts.**
1. **Build (build thread, patch 0002):** 0002 adds `comctl32_v6` to `build/wine-pe/farm-modules.txt`. Ship steps: run `build/wine-pe/build-modules.sh comctl32_v6` (builds `wine/build-arm64ec/dlls/comctl32_v6/arm64ec-windows/comctl32_v6.dll`, strips it, installs `app/Madeira/arm64ec-windows/comctl32_v6.dll`), commit that DLL like the other farm builtins, then check the IPA has `Madeira.app/arm64ec-windows/comctl32_v6.dll`.
   Why: the bundle's `arm64ec-windows/` has no `comctl32_v6.dll` (0.2.81 IPA: i386-windows has it, arm64ec-windows and aarch64-windows only have comctl32.dll). Build `dlls/comctl32_v6` for arm64ec and ship it in arm64ec-windows. Without it part 2 only logs "skipped".
2. **App (this patch, WineProcessBridge.m):** for an ARM64EC target, seed `winsxs\arm64_microsoft.windows.common-controls_..._6.0.2600.2982_none_deadbeef` linked to that DLL. ARM64EC ntdll's actctx.c searches arm64_ for "*" and "a??" for "amd64" and does not check the arch inside the file, so one entry covers both. The comctl32 class list moved to a file-scope string shared with the x86 seeding (no text change).
   Off: `env.MADEIRA_WINSXS_X64_COMCTL = 0`. Log: `[WineProc] winsxs: 64-bit Common-Controls 6.0 seeded|skipped|FAILED`.

**Online (Nov 22):** GameNative #2368 (merged Nov 9) found the same gap on arm64ec Proton 11 (setupapi sources the v6 DLL from arm64ec-windows, which their package lacked, so the winsxs entries stayed empty) and fixed it the same way: install comctl32_v6.dll as `<arch>_microsoft.windows.common-controls_6595b64144ccf1df_6.0.2600.2982_none_deadbeef\comctl32.dll` plus a manifest. Their RE9 died on `unimplemented function COMCTL32.dll.345` (TaskDialogIndirect), so this also helps 64-bit TaskDialog users. GameNative is GPL-3: idea only, this code is our own.

**Risk:** native ARM64 processes in the same session also see the arm64_ entry, which points at an ARM64EC DLL. The entry is removed on a native-ARM64 target. Unknown whether any native ARM64 helper (services, conhost) asks for Common-Controls 6.0.

**Test:** HOI4 (or any Paradox game) through Steam: the launcher installer should finish and the Paradox launcher should open. Look for the `seeded` line and NO `14001` in 64-bit processes.

**Not checked:** compile (needs Xcode on the Mac build). Upstream Wine ships these assemblies via wineboot/fakedll; this is our own code.
