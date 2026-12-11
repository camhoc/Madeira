#!/usr/bin/env python3
# nojit-packed-wine rev 2: "nojit-test" in Documents/test-hooks/command.txt starts the Minesweeper test.
# usage: edit_hooks_cmd.py <path>/SavesAndShortcuts.swift
import sys
f = sys.argv[1]; s = open(f).read()
old = '''            switch words.first?.lowercased() {
            case "key", "tap", "config":'''
new = '''            switch words.first?.lowercased() {
            case "nojit-test":   // nojit-packed-wine
                DispatchQueue.main.async { NoJitPacked.testRequests.send("command file"); report(NoJitPacked.on ? "sent" : "no-JIT mode is off") }
                return
            case "key", "tap", "config":'''
if s.count(old) != 1: sys.exit('anchor moved')
s = s.replace(old, new)
# rev 3 (NoJIT 10): key/tap hooks also drive the no-JIT test session (not a library game)
for o, n in (('guard w.count == 2, model.current != nil else { return "needs a running game: key <name>" }',
              'guard w.count == 2, model.current != nil || NoJitPacked.session.shown else { return "needs a running game: key <name>" }'),
             ('guard xy.count == 2, model.current != nil else { return "needs a running game: tap <x>,<y>" }',
              'guard xy.count == 2, model.current != nil || NoJitPacked.session.shown else { return "needs a running game: tap <x>,<y>" }')):
    if s.count(o) != 1: sys.exit('anchor moved: ' + o[:60])
    s = s.replace(o, n)
open(f, 'w').write(s); print('edited')
