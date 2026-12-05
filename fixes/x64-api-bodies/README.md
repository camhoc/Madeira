# x64-api-bodies (Overwatch 2 Wall A, Dec 4 2026, OW2 Fable thread)

rev `x64-api-bodies-1` (patch `x64-api-bodies-1.patch`). PE side only: new `dlls/ntdll/x64_api_bodies.c`, include + one call in `dlls/ntdll/loader.c` (load_arm64ec_module, after madeira_x64_fastpath_install).
Base: 0.2.180 source + `ffs-walk-trace-2` (apply that first; `git apply --check` passes in that order).
Syntax-checked only (host clang 18, arm64ec target, -fsyntax-only: no errors, no warnings in the new file with -Wall). The x64 body was assembled with clang and read back with objdump. NOT built with llvm-mingw, NOT device-tested.
Uses the helpers of `cs_x64_fastpath.c` (MADEIRA_CS_X64 patcher by meshoklv, LGPL-2.1+, already in the tree). Our own code otherwise (no fork, no BCD, no AGPL).

**Switch:** `env.MADEIRA_X64_API_BODIES = 1` or `= 2` in the game's own config. Default OFF (unset or any other value: nothing is touched). Log: `[x64-bodies] v1 installed mode=...` or `[x64-bodies] v1 not installed: ...`.

## Cause it addresses (proven part / unproven part)
PROVEN (address math, two builds): Overwatch_loader disassembles kernelbase!VirtualProtect as x64, follows the fast-forward thunk's jmp into the ARM64EC body, whose first bytes `e8 03 00 aa e4` decode as `call rel32`, and reads 15 bytes at kernelbase - 0x1B5193EC:
`AV READ of 70CED96C14` at Overwatch_loader.dll+0xf03a09, kernelbase at 0x70EA2B0000 (ow2-0.2.182-ipad-bnet-2026-11-29). 0.2.95/96: kernelbase - 0x1B51945C = the logged 0x70D1C26BA4.
UNPROVEN: that this fault is what makes the game quit 1-4 s later, and that Wall B is the same thing on mapped memory. Run `ffs-walk-trace` first.

## Fix
VirtualProtect's thunk keeps its 10 prefix bytes; only the jmp's rel32 changes, to point at a real x64 body (0x60 bytes) that does what kernelbase VirtualProtect does: NtProtectVirtualMemory(-1, &addr, &size, new, old) through ntdll's own x64 syscall stub, then TRUE, or SetLastError(RtlNtStatusToDosError(status)) + FALSE. This is what Windows and x86_64 Wine show a 64-bit program. It answers no check for the game and skips none (rule 15).
- `= 1`: body in its own page within 2 GB of kernelbase, with an unwind entry (RtlAddFunctionTable).
- `= 2`: body in the zero bytes after kernelbase `.hexpthk` on its last 4K page (jmp stays inside the module). Refuses to install if the bytes are not there/zero.
ARM64EC callers are unchanged (they do not go through the thunk bytes).

## Risks / not checked
- Not device-tested; nothing shows yet that the game gets further.
- 112 kernelbase / 86 ntdll / 44 kernel32 thunk exports have the same shape problem (tools/ffs-walk/ffs_walk.py). Only VirtualProtect is proven to be read by the loader; it may hit another one next. The trace names it.
- Mode 1: the body is outside any module (a code walker may dislike that). Mode 2: bytes past the section's VirtualSize; FEX's executable-range tracking may not treat them as code (unproven either way), and no unwind entry.
- kernelbase must already be loaded when load_arm64ec_module runs the install (cs_x64_fastpath's TlsGetValue path assumes the same; not confirmed in a log). If not, the log says `not installed: kernelbase=0x0`.
- Not carried over from the EC function: Win9x old_prot NULL case; `[vp-trace]` lines of MADEIRA_TERM_TRACE do not print for x64 callers when on.
- Every 64-bit process whose config has the switch gets it (set it only in the Battle.net / Overwatch config).

## Test
1. Trace run first: `env.MADEIRA_FFS_WALK_TRACE = 1`.
2. Then add `env.MADEIRA_X64_API_BODIES = 1`. Expect `[x64-bodies] v1 installed mode=1`, no `AV READ` at loader+0xf03a09, no VirtualProtect MATCH line. If no change or worse, A/B `= 2`.
3. Golden game with the switch unset: no `[x64-bodies]` lines at all.
