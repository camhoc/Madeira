# gl-trap-missing (step 42 for the 187+ build line)
Own small code (not copied from BOR1NG's build). env.MADEIRA_GL_TRAP_MISSING = 1 logs "[winios-gl] trap: wglGetProcAddress(NAME) refused: REASON" for each lookup opengl32 refuses (no context / not in registry / extension not advertised / driver NULL). Default off, no behaviour change.
Checks: patch applies (git apply --check on unix_wgl.c at wine pin ddf92bab); helper compiled and run on, off; check-config-catalog.py PASS.
NOT compiled inside the Wine iOS tree. Rebuild ntdll-unix. Retest: DOOM 2016 with gl-backend=wmgl + this env.
Branch: fix/gl-trap-missing (camhoc/madeira).
