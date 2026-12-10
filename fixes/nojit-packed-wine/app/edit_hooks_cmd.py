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
open(f, 'w').write(s.replace(old, new)); print('edited')
