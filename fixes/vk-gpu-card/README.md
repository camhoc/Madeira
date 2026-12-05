# vk-gpu-card (written Dec 4 2026, Detroit thread; for the build AFTER 188)

## What it fixes
Detroit: Become Human (Vulkan only) stops at its own box: "Your graphics card is not officially supported by Detroit: Become Human. The game is likely to crash or fail at launch. Do you still want to launch the game?" (OK / Cancel). Proof the box is what the 184 sweep row sat at for 120 s: `[win-name] #104 hwnd=0x1009c class='' text="Your graphics card is not officially supported by Detroit: Become Human.?The game is likely to crash or fail at launch.?Do you still want to launch the game?"` and no `[tap]` line after 16:13:13 (logs\sweep-184-full\25-Detroit-Become-Human.txt on the PC).

Why the box shows: UNPROVEN. Quantic Dream's support page says it shows for Intel GPUs and for old drivers, so the game checks the card Vulkan reports. Our "Graphics card the game sees" setting covers DXGI, Direct3D 9 and Windows' adapter, but not Vulkan, which still says Apple (106b).

## What the patch does
New file build/win32u-unix/vk_gpu_card_ios.c, wired the same way as vk_bc_emul.c (ios_vulkan_sym in vulkan_ios.c). With `env.MADEIRA_VK_GPU_CARD = 1` in a game's own config, vkGetPhysicalDeviceProperties / Properties2 / Properties2KHR report the game's chosen card (MADEIRA_GPU_VENDOR / DEVICE / NAME); with no PC card chosen, AMD Radeon RX 6700 XT (1002:73df). Only vendor id, device id and name change. Logs one `[vk-gpu-card]` line.

## Off switch
OFF by default. On only with `env.MADEIRA_VK_GPU_CARD = 1`; remove the line (or = 0) to turn it off. It must stay opt-in: DXVK and vkd3d read the same Vulkan answer to pick per-vendor workarounds.

## Files
- files/build/win32u-unix/vk_gpu_card_ios.c (new)
- files/tests/host/check-vk-gpu-card.py (new host test)
- vk-gpu-card.patch (vulkan_ios.c: 2 hunks; build.sh: 1 compile_one line). Against the 0.2.187 source zip.

## Checks done (author, rule 0f)
- Host test passes with gcc and clang, -Wall -Wextra -Werror (8 env cases: off by default, on, card choice wins, Apple/bad choice gives AMD default, other fields and symbols untouched).
- `patch --dry-run` on the 0.2.187 vulkan_ios.c: both hunks apply (offset -1). The build.sh hunk was NOT dry-run (PC scratch disk full); its context lines were copied from the 187 file.
- NOT compiled for iOS (needs the Wine headers; the host test uses a stand-in vulkan.h). NOT device-tested.

## Build steps
1. Copy files/ into the tree, apply the patch.
2. New switch name: run build/tools/gen-config-catalog.py (tests/host/check-config-catalog.py fails otherwise).
3. Run python3 tests/host/check-vk-gpu-card.py.

## Test (Detroit's own config, after the build that has it)
```
env.MADEIRA_VK_GPU_CARD = 1
```
Pass = no "not officially supported" box and a `[vk-gpu-card] Vulkan reports 1002:73df` line. If the box still shows, the game checks something else (driver version or driver id): report the line and remove the switch.

## Rule 15 note
This is not a bypass of an anti-tamper or integrity check: it extends the existing, shipped "Graphics card the game sees" setting to Vulkan, and the box has its own "launch anyway" button. Flagged here so Cameron can say no.

## Same switch elsewhere (rule 16)
New switch, no other game uses it. Other Vulkan-only games that check the card could use it later.

Code is ours (LGPL-2.1-or-later like the rest of the Wine unix side). Nothing copied.
