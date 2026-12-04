jit-help (written Dec 4 2026, against 0.2.181 source, NOT compiled: no Swift toolchain in the cloud session)
Adds "Help with JIT" row under Settings > JIT (JITSettingsSection). Opens a bundled, offline sheet with the plain steps from guides/16-setup-and-jit-troubleshooting.md.
One file: Madeira/JITSetup.swift (no pbxproj change). Off switch: env.MADEIRA_JIT_HELP = 0 (default on).
Build thread: apply with `patch -p0`/git apply from the Madeira source root, run the iOS typecheck, add the env.MADEIRA_JIT_HELP line to ConfigCatalog via the generator.
Unproven: the guide's fixes were checked online only, not on a device. Text may change after Cameron reviews the guide.
