#!/usr/bin/env python3
# Applies hooks-194.diff by its anchors (works on 195 sources where line numbers moved).
# usage: apply_hooks.py <dir with virtual_ios.c loader_ios.c signal_arm64_ios.c server_ios.c process_ios.c>
import os, re, sys
d = sys.argv[1]
diff = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'hooks-194.diff')).read()
files = re.split(r'^diff -u ', diff, flags=re.M)
for chunk in re.split(r'^--- a/', diff, flags=re.M)[1:]:
    fname = chunk.split()[0]
    path = os.path.join(d, fname)
    s = open(path).read()
    for h in re.split(r'^@@[^\n]*\n', chunk, flags=re.M)[1:]:
        lines = [l for l in h.split('\n') if l[:1] in (' ', '-', '+')]
        old = '\n'.join(l[1:] for l in lines if l[0] in ' -')
        new = '\n'.join(l[1:] for l in lines if l[0] in ' +')
        n = s.count(old)
        if n != 1:
            sys.exit(f'{fname}: hunk anchor found {n} times:\n{old[:300]}')
        s = s.replace(old, new)
    open(path, 'w').write(s)
    print(f'{fname}: ok')
