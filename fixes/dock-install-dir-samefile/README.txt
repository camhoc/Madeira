dock-install-dir-samefile (from the Megabonk result-41 thread)
Base: madeira-dock src/launch.c exactly as in 0.2.188 (cmp-checked against ~/Madeira/madeira-dock and the 188 source zip).
Patch: 0009-launch-accept-same-folder-install-dir.patch (apply after dock-patches 0001-0008, lives in the madeira-dock folder).
What it does: only when Valve's client path text differs from the expected C:\External\... path, open both folders and accept if they are the same directory (volume serial + file index). Logs lengths and common-prefix length (numbers only): launch-install-directory-actual-len / -expected-len / -common-prefix / -samefile-open / -samefile.
Off switch: MADEIRA_DOCK_INSTALL_DIR_SAMEFILE=0 (diagnostic numbers still logged). Never accepts a different folder.
Compiled: patched launch.c builds clean (-Wall -Wextra -Werror) for x86_64 and i686 with ~/Madeira/toolchains/llvm-mingw-20260421. Compile check only, not run-tested.
Unproven cause: Steam returns a resolved/other spelling of the symlinked external library path since the wine bump (185+). The new log numbers will confirm or refute it.

