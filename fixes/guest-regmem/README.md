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
