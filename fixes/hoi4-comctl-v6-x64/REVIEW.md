# REVIEW hoi4-comctl-v6-x64 (second review, Nov 22)

**Verdict: OK TO QUEUE, both patches together.** 0001 applies clean on 0.2.82; 0002 too. Not compiled.

- [x] 0002 adds `comctl32_v6` to build/wine-pe/farm-modules.txt. build-modules.sh reads the file with `grep -v '^#'`, takes the file name from the MODULE line (`MODULE = comctl32_v6.dll`, wine/dlls/comctl32_v6/Makefile.in), builds `dlls/comctl32_v6/arm64ec-windows/comctl32_v6.dll` and installs it stripped into app/Madeira/arm64ec-windows/. Its DELAYIMPORTS (oleacc winmm uxtheme) get UNDELAY like other farm modules when they are in the farm.
- [x] The class list moved to file scope unchanged (byte-identical text); the x86 seeder now reads `madeira_comctl32_v6_body` at `a == 0`. x86 manifests come out the same.
- [x] madeira_seed_winsxs_arm64_comctl removes the old manifest + link first (NSFileManager removes a symlink, not its target), then returns for a native-ARM64 target and for `MADEIRA_WINSXS_X64_COMCTL=0`, and only logs "skipped" when the DLL is missing. Same create/link/write pattern as the proven x86 seeder (0.2.82 lines ~1745-1790).
- [x] Name matches actctx.c: build_manifest_filter makes `<arch>_<name>_<token>_6.0.*.*_*_deadbeef.manifest`, the directory listing is case-insensitive, current_archW is "arm64" for `__arm64ec__` (line 598), and "amd64_" lookups become "a??" (line 3204), so both "*" and "amd64" dependencies find the arm64_ entry. parse_assembly_elem checks the version only (line 2774), not the arch.
- [x] Call site is outside the i386-only block, so it runs for every session; `bundlePath` and `use_arm64ec` are in scope there (0.2.81 lines 2683, 2694).
- [x] Native ARM64 processes: an ARM64 process asking for Common-Controls 6.0 failed before (no entry, error 14001); now it finds an entry whose DLL it cannot load. No worse for activation; noted as a risk in PR.md.

Build thread: run 0002's module once (`build/wine-pe/build-modules.sh comctl32_v6`, or the full default list), commit/ship `app/Madeira/arm64ec-windows/comctl32_v6.dll`, and check the IPA has `Madeira.app/arm64ec-windows/comctl32_v6.dll`. Without the DLL, 0001 does nothing but log "skipped".
