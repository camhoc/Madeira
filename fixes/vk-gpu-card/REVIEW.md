# REVIEW: vk-gpu-card (author's own check, Dec 4 2026; no second review per rule 0f)
- Off path: madeira_vkgpu_wrap_sym returns the pointer unchanged unless MADEIRA_VK_GPU_CARD is exactly "1" (host test cases 1-3).
- On path: only vkGetInstanceProcAddr is replaced; the wrapper replaces three function names and passes all others, and NULL results, through. Host handles only.
- Real function pointers are stored in globals: fine with one host driver per process (same assumption as vk_bc_emul.c).
- Order with vk_bc_emul: ours is outermost, calls the BC wrapper's vkGetInstanceProcAddr; BC emulation does not hook the Properties calls (not re-read on 187: check `grep -n GetPhysicalDeviceProperties build/win32u-unix/vk_bc_emul.c`; if it does hook them, ours still runs after it).
- D3DKMT's GPU listing in win32u also reads these properties, so with the switch on Windows' adapter list shows the same card. Intended.
- Risk: a game may take an AMD-only path. That is why it is per game and off by default.
- Not AGPL, nothing from BCD.
