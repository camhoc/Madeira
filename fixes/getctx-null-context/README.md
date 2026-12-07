# getctx-null-context

Patch: `getctx-null-context.patch` (wine/dlls/ntdll/signal_arm64ec.c).
NtGetContextThread(handle, NULL) returns STATUS_ACCESS_VIOLATION instead of faulting inside ntdll.
Log line: `[getctx-null] rev=getctx-null-1`. Off: `env.MADEIRA_GETCTX_NULL = 0`.
Idea from armada-os/armada PR 988 (DroidDeck-Proton patch 0003, Crash Bandicoot N. Sane Trilogy); own code.
Already shipped in PC build 0.2.189 (test/wine-1212, commit 311d6c0d).
