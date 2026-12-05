# ffs-walk-trace (Overwatch 2 Wall A, Dec 4 2026, OW2 Fable thread)

rev `ffs-walk-trace-2` (patch `ffs-walk-trace-2.patch`; rev 1 is in superseded/, do not apply). PE side only: new `dlls/ntdll/ffs_walk_trace.c`, one call in `dlls/ntdll/signal_arm64ec.c` (prepare_exception_arm64ec, after ios_cmd_exc_ctx), switch read in `dlls/ntdll/loader.c` (load_arm64ec_module).
Base: 0.2.180 source. `git apply --check` passes on 0.2.180. Apply BEFORE `x64-api-bodies-1` (that patch's loader.c hunk sits next to this one).
Syntax-checked only (host clang 18, `--target=arm64ec-w64-windows-gnu -fsyntax-only`, loader.c + signal_arm64ec.c: no errors, no warnings in the new file with -Wall). NOT built with llvm-mingw, NOT device-tested. Our own code (no fork, no BCD, no AGPL).

**Switch:** `env.MADEIRA_FFS_WALK_TRACE = 1` turns it on (game's own config). Default OFF: unset or anything else = no code runs beyond one flag test per exception. Log only; it changes nothing the game can see (rule 15: it is a trace, not a bypass).

## What it does
For each READ access violation of a 64-bit program (address >= 0x10000) it scans the fast-forward export thunks (`.hexpthk`) of the loaded DLLs under C:\windows\system32 and C:\windows\sysx64 and logs any export whose ARM64EC body's first bytes, read as x86 `call rel32` / `jmp rel32` / `jmp rel8`, land within 15 bytes of the fault address:

`[ffs-walk] v2 MATCH read of <addr> = L"kernelbase.dll"!VirtualProtect read as x64 code: thunk rva ... body rva ... bytes e8 03 00 aa ... decode as x86 call to <target>`
`[ffs-walk] v2 the matched read of <addr> by L"Overwatch_loader.dll"+0x... on thread ....`
`[ffs-walk] v2 no match: read of <addr> by <module>+0x... (N thunks in M system DLLs checked)` (first 24)
`[ffs-walk] v2 trace ON ...` once per 64-bit process at start.
Caps: 64 match lines, 24 no-match lines, and (rev 2) at most 2048 scans per process in total, after which a `scan limit reached` line prints and the trace costs one compare per fault. Faults at an address inside a loaded module are skipped and not counted.

## Limits (say these when reading a log)
- Only the FIRST x86 instruction of a body is decoded. A walk that goes several instructions before a wild call is not named (use the offline tool).
- A walk that lands on mapped memory does not fault, so it is not seen at all (that is the suspected Wall B case; unproven).
- The module list is walked without the loader lock (bounded to 512 entries). Game images are never read (system DLLs only).

## Offline tool
`tools/ffs-walk/ffs_walk.py` (pefile + capstone, PC only): full straight-line x86 walk of every thunk export. On the 181 DLLs it lists 112 "wild" exports in kernelbase, 86 in ntdll, 44 in kernel32 (first control transfer leaves the image), and with `--base 0x70EA2B0000 --fault 0x70CED96C14` it marks VirtualProtect as the match for the 182 run (checked Dec 4).

## Test
Battle.net config: `env.MADEIRA_FFS_WALK_TRACE = 1`, Overwatch run to Wall A. Expect a MATCH line naming kernelbase VirtualProtect at the "AV READ" the loader takes at +0xf03a09. Any other MATCH names the next export to give an x64 body.
