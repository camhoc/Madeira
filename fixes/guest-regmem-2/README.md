# guest-regmem-1: log what the guest registers point to at a fault in a game image (for the next build after 188)

Online (Dec 5): searched the exact RE Requiem crash box text; generic fix guides only, a CodeWeavers CrossOver RE Requiem forum page (not read); nothing for re9.exe+0x53f492e or a null hash-map bucket array. Open/merged PRs not rechecked. This is a Madeira-side diagnostic, nothing upstream to copy.

## Why (proven from 4 iPhone logs, same phone)
The same guest fault `D xxx Exception: Code: C0000005 Address: 1453F492E AV READ of 58` (rva 0x53f492e of re9.exe) is in 3 logs: the 187 run (line 32246, AV READ of 58), the 188 704 MB run (line 32128, AV READ of 18, the game's "RESIDENT EVIL requiem - Crash" box appears right after) and the 188 416 MB run (line 33093, AV READ of 58). It is the first fatal thing in each. In the 187 log it came BEFORE the `COMCTL32.dll.345` abort, so that abort was the game's crash dialog (TaskDialog), not the root cause; the comctl fix made the crash box show. The code is an inlined hash-map lookup: `mov rcx,[rcx+rdx*8]` with rcx = 0 (bucket array pointer [map+0x30] is NULL while the bucket count [map+0x10] is not). Why it is null = unproven.

## Change (build/ntdll-unix/signal_arm64_ios.c only; patch made against the Nov 21 copy in project files, `patch -p1 --dry-run` clean; the build thread must dry-run it on the 188 tree)
- New `ios_guest_regmem()`, called right after the existing `ios_guest_fault_context()` (ml1291) at the guest-fault site.
- Prints `[guest-regmem] <reg>=<addr> +<off>: <32 bytes hex>` for 0x180 bytes behind every guest register holding a user pointer (rax, rcx, rdx, rbx, rbp, rsi, rdi, r8-r15), and for rax and r14 a second level: every readable pointer found in their first 0x120 bytes, 0x40 bytes each. The faulting map object (r14 and what it points to) ends up in the log.
- OFF by default. `env.MADEIRA_GUEST_REGMEM = 1` in the game's own config turns it on. Only faults whose guest rip is inside a PE image count (the JIT-area faults every run has are skipped), and only the first 2. Reads only, through the existing Mach read helper; nothing is written.
- Log marker: `[guest-regmem] rip=... (first N of 2; MADEIRA_GUEST_REGMEM=1 is on)`.

## Checked / not checked
- The two new functions compiled in isolation with gcc -Wall under ASan/UBSan against stubs (fake memory, fake registers): OK, off by default prints nothing, on prints the dumps, stops after 2. NOT compiled inside the real ntdll for iOS, NOT run on a device. Author's own check only (rule 0f).
- Risk: it runs inside the segv handler, like ml1291 does (same read helper, same ERR path); about 4-6 KB of log per fault, twice at most.

## Config line for the test (the game's own config, env. prefix)
```
env.MADEIRA_GUEST_REGMEM = 1
```

# guest-regmem-2 (Dec 6, for the build after 190) - REPLACES guest-regmem-1 in the queue; rev 1 is already in 190
Online (Dec 6): no upstream equivalent; Madeira-side diagnostic (see the RE Requiem page, Online section).

## Why (proven from the 190 run with rev 1, log 06ee17a8, lines 33566-33589)
The crash code reads the map at [[r14+0x108]+8] (+0x10 bucket count, +0x30 bucket array = NULL). Rev 1 printed r14 and r14's members (r14[+0x108] = 0x709cc90020, whose +8 = 0x70a2122b80) but stopped one level short: the map object 0x70a2122b80 itself was not dumped.

## Change (build/ntdll-unix/signal_arm64_ios.c, guest-regmem-2.patch, made against the 190 source zip, `patch -p1 --dry-run` clean)
- Third level for r14 only: for each r14 member, the pointers in its first 0x20 bytes get 0x40 bytes each (so +0x10 and +0x30 of the map are in the log). Pointers into the faulting image (vtables) are skipped. At most 24 extra dumps per fault, still only the first 2 faults, still reads only.
- Marker changes to `... MADEIRA_GUEST_REGMEM=1 is on; rev 2)`; new lines look like `[guest-regmem] r14[+0x108][+0x8]=0x... +0: ...`.
- Same switch, OFF by default: `env.MADEIRA_GUEST_REGMEM = 1` in the game's own config.

## Checked / not checked
- The changed functions compiled with gcc -Wall -Wextra under ASan/UBSan against stubs (fake memory laid out like the 190 run): the map at r14[+0x108][+0x8] is dumped, the vtable is skipped, stops after 2 faults, 0 lines when the switch is off. NOT compiled in the real iOS ntdll, NOT run on a device. Author's own check only (rule 0f).
- sha256 c6d9fcd268f31e5446bf7d45dfdcae27b33abe0e42c6b18fb049de1ce6720bc9
