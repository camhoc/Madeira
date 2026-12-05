# REVIEW x64-api-bodies-1 (author's own check, rule 0f; Dec 4 2026)
- Off by default: install returns at once unless MADEIRA_X64_API_BODIES is exactly "1" or "2".
- All-or-nothing: thunk prefix must be the linker's pattern in .hexpthk with target in .text (x64_fp_find_ffs), NtProtectVirtualMemory must start `4c 8b d1 b8` (x64 syscall stub), RtlNtStatusToDosError must resolve; otherwise logs "not installed" and leaves the export alone. The rel32 is written last; if that write fails the export reads as before.
- Body bytes: assembled with clang (x86_64), disassembly read back; shadow space + alignment: sub rsp,0x38 at entry (rsp 16-aligned at the calls); 5th arg (old_prot ptr) at [rsp+0x20]; addr/size spilled to the caller's home slots. Failure branch is `jnz` (any non-zero status), matching Wine's set_ntstatus. Unwind info for mode 1: UWOP_ALLOC_SMALL 0x38, prolog 4.
- Runs alongside MADEIRA_CS_X64 / MADEIRA_TLS_X64 (different exports).
- Syntax check: PASS (clang 18 arm64ec target, -fsyntax-only) for loader.c. Real build: NOT done. Device: NOT tested. Host-run of the x64 body: NOT done (needs Windows/Wine x64).
- Licence: LGPL-2.1+. Credit: patcher helpers by meshoklv (cs_x64_fastpath.c). No AGPL, no BCD, no outside code copied.
- ConfigCatalog: MADEIRA_X64_API_BODIES is new; add a catalog entry if the catalog check requires one (not done here).
