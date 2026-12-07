# RESULT: wx-table-2048 (laptop, Dec 7 2026), step 94
PASS (compile). Not in the step-92 tree; applies (hunk 2 offset +145 lines), fuzz 0. Added as step 94 on fix/build-0.2.184.
- iOS clang syntax compile of build/ntdll-unix/signal_arm64_ios.c: 0 errors, the same 1 old warning.
- Review: nothing else depends on 256 (the [wx] start line prints IOS_WX_MAX). Note: both tables are scanned linearly on each trapped store and each exec fault, so with MADEIRA_WX = 1 a full table costs up to 2048 compares per fault instead of 256. Pages stop faulting once demoted, so this should be short.
- MADEIRA_WX stays OFF in test builds too (no test default): the path's own ml692/ml695 notes record crashes and stale-translation hazards. Cameron decides whether to set it for RE5 only.
- check-guest-ctx / check-rwx-kernel-writes: same old fixture errors before and after.
- Not device-tested. Rebuild: ntdll-unix.
