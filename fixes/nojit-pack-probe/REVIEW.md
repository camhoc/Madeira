# REVIEW: nojit-pack-probe
- Author's own check (rule 0f), compile check pending (laptop / build machine, iOS SDK).
- Licences:
  - app/MadeiraNoJitProbe.c/.h: GPL-3.0-or-later (Madeira).
  - tools/pe2dylib.py: LGPL-2.1-or-later. Its x18 rewrite ports the logic of Madeira's own Wine ios_jit_patch_x18 (ntdll-unix virtual_ios.c, Madeira Wine, LGPL). It uses a fixed TSD slot instead of the slot found at runtime.
  - dylibs/: Wine code (LGPL-2.1+), from Madeira 0.2.181 aarch64-windows msvcrt.dll (sha256 c6fc7570...) and kernelbase.dll (sha256 b9f98e64...). Wine is already shipped with Madeira, and its source is posted with each build.
- Safety: test code only. It runs once at app start when switched on, touches no game or prefix, and restores TSD slot 6 after the call.
- Off line: env.MADEIRA_NOJIT_PROBE = 0 (nightly default is off because the define is missing).
- Credits: camhawk.
