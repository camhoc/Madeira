# image-patch-wide-1: let MADEIRA_IMAGE_PATCH_TRACE = 2 log long protect ranges too (Roblox Studio mimalloc wall)

Online (Dec 6): no merged/open Wine, FEX, GameNative or MetalSharp work found for Studio's "Expect to have mimalloc working" check (searched Dec 5; PR lists not opened one by one). Diagnostic only.

## Why (proven from log e4bc72c8-RobloxStudioBeta.exe-2026-12-05_14-55-32.txt, build 188, iPhone)
With `env.MADEIRA_IMAGE_PATCH_TRACE = 1` on the Beta card: `grep -c "[image-patch]"` = 0, `grep -c HardAssert` = 1 (line 17909, `RBXCRASH: HardAssert (Expect to have mimalloc working, but it was not detected!)`), same wall as the 12:07 run. The existing trace only reports protect calls of 16 bytes or less with execute rights and status 0, so it says nothing about what mimalloc-redirect.dll does with longer ranges. UNPROVEN what it patches.

## Change (build/ntdll-unix/virtual_ios.c, ios_trace_image_patch only)
- `env.MADEIRA_IMAGE_PATCH_TRACE = 2`: accept ranges up to 4096 bytes, up to 160 lines, still comparing the first 16 bytes (PE vs pool). Value 1 behaves exactly as before; unset/0 = off. Read-only, no behaviour change.
- Patch made against the Nov 21 copy in project files; `patch -p1 --dry-run` clean. NOT compiled in the real tree; the build thread must dry-run it on the 188 tree.

## Config line (RobloxStudioBeta's own config)
```
env.MADEIRA_IMAGE_PATCH_TRACE = 2
```
If this also prints 0 lines, the redirect is not going through NtProtectVirtualMemory on a mapped image at all, and the next step is logging Studio's call into mimalloc.dll.

## Update Dec 6 (190 run, log 12d12a3c): `MADEIRA_IMAGE_PATCH_TRACE = 2` printed exactly 1 `[image-patch]` line (grep -c = 1): Studio's OWN image, rva 0x8c16000 len 2560, log line 6343, BEFORE mimalloc.dll loads (line 7163). Nothing from mimalloc-redirect.dll. HardAssert still 1 (line 17841). So the redirect makes no protect call WITH execute rights on a mapped image. It may still patch via a read-write protect, which this trace filters out.
- image-patch-wide-2-on-top-of-1.patch: value 3 also logs read-write (non-execute) protects. Same file, same function, off by default; dry-run clean on the v1-patched copy; not compiled in the real tree.
- Config: `env.MADEIRA_IMAGE_PATCH_TRACE = 3` in RobloxStudioBeta's own config.
