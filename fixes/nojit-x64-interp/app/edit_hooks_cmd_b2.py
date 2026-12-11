#!/usr/bin/env python3
# nojit-x64-interp (rev 4): "nojit-test-ec" / "nojit-test-x64" in Documents/test-hooks/command.txt.
# Run AFTER nojit-packed-wine/app/edit_hooks_cmd.py.   usage: edit_hooks_cmd_b2.py <path>/SavesAndShortcuts.swift
import sys
f = sys.argv[1]; s = open(f).read()
old = '''            case "nojit-test":   // nojit-packed-wine'''
new = '''            case "nojit-test-ec", "nojit-test-x64":   // nojit-x64-interp
                let kind: NoJitPacked.TestKind = words.first?.lowercased() == "nojit-test-ec" ? .ec : .x64
                DispatchQueue.main.async { NoJitPacked.kindRequests.send(("command file", kind)); report(NoJitPacked.on ? "sent" : "no-JIT mode is off") }
                return
            case "nojit-test":   // nojit-packed-wine'''
if s.count(old) != 1: sys.exit('anchor moved (run nojit-packed-wine/app/edit_hooks_cmd.py first)')
s = s.replace(old, new)
open(f, 'w').write(s); print('edited')
