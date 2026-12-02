#!/usr/bin/env python3
"""Build a Nyxian kit on the CI Mac the way Nyxian builds it on the device.

Nyxian 0.11.4 hides the Swift driver's own errors: a bad flag only shows
"Failed to run project." This script uses Config/Project.plist's flags with
Xcode's compilers, so the real error messages land in the job log.

Steps (each one prints its command result; the script never fails the job):
  1. legacy Swift driver dry run (the driver Nyxian embeds), if Xcode has it
  2. compile every .swift file (one module, like Nyxian)
  3. compile every .c/.cpp/.m/.mm file with NXClangFlags
  4. link everything with NXLinkerFlags

Usage: test-kit.py KIT_DIR
"""
import os
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile

kit = os.path.abspath(sys.argv[1])
sdk = subprocess.run(["xcrun", "--sdk", "iphoneos", "--show-sdk-path"],
                     capture_output=True, text=True).stdout.strip()
with open(os.path.join(kit, "Config", "Project.plist"), "rb") as f:
    proj = plistlib.load(f)
work = tempfile.mkdtemp(prefix="nyxian-kit-test-")
modcache = os.path.join(work, "ModuleCache")
os.makedirs(modcache)

variables = {"SRCROOT": kit, "SDKROOT": sdk, "CACHEROOT": work, "BSROOT": "@BSROOT@"}


def expand(s, depth=0):
    def sub(m):
        name = m.group(1)
        if name in variables:
            return variables[name]
        v = proj.get(name)
        if isinstance(v, str) and depth < 10:
            return expand(v, depth + 1)
        return ""
    return re.sub(r"\$\(([^)]+)\)", sub, s)


def flags(key):
    out = [expand(x) for x in proj.get(key, [])]
    # Nyxian's own bootstrap paths do not exist on the Mac; Xcode's defaults stand in.
    cleaned, skip = [], False
    for i, a in enumerate(out):
        if skip:
            skip = False
            continue
        if a in ("-resource-dir",) and i + 1 < len(out) and "@BSROOT@" in out[i + 1]:
            skip = True
            continue
        if a == "-module-cache-path" and i + 1 < len(out):
            cleaned += [a, modcache]
            skip = True
            continue
        if "@BSROOT@" in a or a == "-lclang_rt.ios":
            continue
        cleaned.append(a)
    return cleaned


def files(exts):
    found = []
    for dirpath, dirnames, filenames in os.walk(kit):
        rel = os.path.relpath(dirpath, kit)
        if rel.split(os.sep)[0] in ("Resources", "Config"):
            dirnames[:] = []
            continue
        found += [os.path.join(dirpath, n) for n in filenames if os.path.splitext(n)[1] in exts]
    return sorted(found)


def run(title, cmd, cwd=None, max_lines=80):
    print(f"::group::{title}")
    print("$ " + " ".join(cmd[:60]) + (" ..." if len(cmd) > 60 else ""))
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    text = (p.stdout + p.stderr).splitlines()
    errors = [l for l in text if "error:" in l]
    for l in (errors or text)[:max_lines]:
        print(l)
    if p.returncode != 0 and errors:
        # the linker's own messages (undefined symbols etc.) have no "error:" in them
        print("--- last lines of output ---")
        for l in text[-max_lines:]:
            print(l)
    print("::endgroup::")
    status = "OK" if p.returncode == 0 else f"FAILED (exit {p.returncode}, {len(errors)} error lines)"
    print(f"[nyxian-kit-test] {title}: {status}")
    if errors:
        print(f"[nyxian-kit-test] first error: {errors[0]}")
    if p.returncode != 0:
        for l in [l for l in text if l.startswith(("Undefined symbols", "ld: ", "  \"_"))][:15]:
            print(f"[nyxian-kit-test] {l.strip()}")
    return p.returncode == 0


name = proj.get("NXDisplayName", "Madeira")
swift_flags = flags("NXSwiftFlags")
clang_flags = flags("NXClangFlags")
linker_flags = flags("NXLinkerFlags")
swift_files = files({".swift"})
clang_files = files({".c", ".cpp", ".cc", ".cxx", ".m", ".mm"})
print(f"[nyxian-kit-test] {len(swift_files)} Swift, {len(clang_files)} C-family files")

# 1. Legacy driver (Nyxian embeds swift::driver::Driver, not the new swift-driver).
env = dict(os.environ, SWIFT_USE_OLD_DRIVER="1")
print("::group::1. legacy swift driver dry run")
p = subprocess.run(["xcrun", "swiftc", "-driver-print-jobs"] + swift_files + clang_files +
                   ["-o", os.path.join(work, name)] + swift_flags + ["-module-name", name],
                   capture_output=True, text=True, env=env)
print((p.stderr or "")[:4000] or "(no driver errors)")
print("::endgroup::")
print(f"[nyxian-kit-test] 1. legacy driver: {'OK' if p.returncode == 0 else 'FAILED exit %d' % p.returncode}")

# 2. Swift compile
objdir = os.path.join(work, "obj")
os.makedirs(objdir)
ok_swift = run("2. swift compile",
               ["xcrun", "swiftc", "-c"] + swift_files + swift_flags +
               ["-module-name", name, "-j8"], cwd=objdir)

# 3. C-family compile
c_ok = 0
c_fail = []
compile_only = [f for f in clang_flags]
for src in clang_files:
    obj = os.path.join(objdir, os.path.basename(src) + ".o")
    p = subprocess.run(["xcrun", "clang", "-c", src, "-o", obj] + compile_only,
                       capture_output=True, text=True)
    if p.returncode == 0:
        c_ok += 1
    else:
        c_fail.append((src, [l for l in p.stderr.splitlines() if "error:" in l][:5]))
print("::group::3. C/ObjC/C++ compile")
for src, errs in c_fail:
    print(os.path.relpath(src, kit))
    for e in errs:
        print("   " + e)
print("::endgroup::")
print(f"[nyxian-kit-test] 3. C-family compile: {c_ok} OK, {len(c_fail)} failed")
if c_fail:
    print(f"[nyxian-kit-test] first C error: {os.path.relpath(c_fail[0][0], kit)}: {c_fail[0][1][:1]}")

# 4. Link (Apple ld here, ld64.lld on the device)
objs = [os.path.join(objdir, n) for n in os.listdir(objdir) if n.endswith(".o")]
target = []
for i, a in enumerate(swift_flags):
    if a == "-target":
        target = ["-target", swift_flags[i + 1]]
link = ["xcrun", "swiftc"] + target + ["-sdk", sdk] + objs + ["-o", os.path.join(work, name)]
for a in linker_flags:
    link += ["-Xlinker", a]
link += ["-framework", "Foundation", "-framework", "UIKit"]
run("4. link", link)
shutil.rmtree(work, ignore_errors=True)
