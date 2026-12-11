#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# bcd-optin-dlls: apply to a Madeira tree (anchor-based, like BCD's patch scripts). camhawk, 2026-12-11.
# The code it adds is ported from BCD by thebcd69 (https://github.com/thebcd69/bcd-games, c3e6e1b); see README.md.
# usage: apply.py <madeira repo root>          apply (fails, changing nothing, if an anchor is missing)
#        apply.py --check <madeira repo root>  only report whether every anchor is found once
import os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__))
check = sys.argv[1] == "--check"
root = sys.argv[2] if check else sys.argv[1]
wpb = os.path.join(root, "app/Madeira/WineProcessBridge.m")
s = open(wpb).read()
MARK = "static void madeira_link_optin_dlls("
fn = open(os.path.join(HERE, "files/app/Madeira/madeira_link_optin_dlls.m.txt")).read()
edits = [
    ("/* ml1275: C:\\windows\\mono\\mono-2.0 -> the bundle's Wine Mono, when the build", "before", fn),
    ("            /* WoW64: the i386 farm, syswow64\\wbem and the x86 side-by-side", "before",
     "            /* bcd-optin-dlls: after the farms, so a listed name's link wins over the farm's for this session. */\n"
     "            madeira_link_optin_dlls(fm, prefix, sys32Dir, bundlePath, use_arm64ec);\n\n"),
    ('        unsetenv("MADEIRA_DIRECT_WINDOW_SIZE"); /* a game\'s opt-in must not resize the next game */\n', "after",
     '        unsetenv("MADEIRA_OPTIN_DLLS"); unsetenv("MADEIRA_WINTYPES");   /* bcd-optin-dlls: a game\'s list is its own */\n'),
]
if MARK in s:
    print("bcd-optin-dlls: already applied to", wpb); sys.exit(0)
bad = [a[:60] for a, _, _ in edits if s.count(a) != 1]
for a, _, _ in edits: print("anchor %-62r found %d" % (a.strip()[:60], s.count(a)))
if bad: sys.exit("bcd-optin-dlls: anchors not found exactly once; nothing changed")
if check: sys.exit(0)
for a, where, text in edits:
    s = s.replace(a, text + a if where == "before" else a + text)
open(wpb, "w").write(s)
dst = os.path.join(root, "build/wine-pe")
shutil.copy2(os.path.join(HERE, "files/build/wine-pe/build-optin-dlls.sh"), dst)
shutil.copytree(os.path.join(HERE, "files/build/wine-pe/bcd-patches"), os.path.join(dst, "bcd-patches"), dirs_exist_ok=True)
print("bcd-optin-dlls: applied (WineProcessBridge.m: 3 edits; build/wine-pe/build-optin-dlls.sh + bcd-patches/)")
# The settings catalog is generated from the getenv() reads, so the two new keys (env.MADEIRA_OPTIN_DLLS,
# env.MADEIRA_WINTYPES) need it regenerated, or gen-config-catalog.py --check fails (build thread, Dec 11).
gen = os.path.join(root, "build/tools/gen-config-catalog.py")
if os.path.exists(gen):
    import subprocess
    rc = subprocess.call([sys.executable, gen])
    print("bcd-optin-dlls: ConfigCatalog.generated.swift regenerated" if rc == 0 else
          "bcd-optin-dlls: WARNING gen-config-catalog.py failed (rc %d); run it by hand" % rc)
else:
    print("bcd-optin-dlls: no build/tools/gen-config-catalog.py; regenerate the settings catalog by hand")
