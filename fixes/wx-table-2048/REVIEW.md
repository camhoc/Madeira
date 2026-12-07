# REVIEW: wx-table-2048
- License: Wine LGPL-2.1+, patch ours. No BCD, no AGPL.
- Off switch: path is opt-in (env.MADEIRA_WX = 1); unset = unchanged.
- Author check: code reading of the 184 copy only. NOT compiled, NOT run. Context must be re-checked on the current tree.
- Build thread check Dec 4 (PC, 188 tree): dry run clean at fuzz 0 on build/ntdll-unix/signal_arm64_ios.c (path fixed in the patch). Still needs the real compile.
