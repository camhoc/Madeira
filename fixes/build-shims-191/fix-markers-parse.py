#!/usr/bin/env python3
"""fix-markers.txt -> tab-separated lines for fix-markers.sh: commit, file, text, folder, switch.
Line format: `commit | file | text [| folder | switch]`. The two optional columns are read from the RIGHT and only when
both look like them (folder: letters, digits, . _ - or ?; switch: env.NAME, a madeira.cfg key, none or ?), so a marker
text that itself holds a '|' (4 lines on Dec 6) stays whole. Comment and blank lines are dropped."""
import re, sys
FOLDER = re.compile(r'[A-Za-z0-9._-]+|\?|-')
SWITCH = re.compile(r'env\.[A-Za-z0-9_]+|[a-z0-9][a-z0-9.-]*|none|\?')
for raw in open(sys.argv[1], encoding='utf-8', errors='replace'):
    line = raw.rstrip('\r\n')
    if not line.strip() or line.lstrip().startswith('#'):
        continue
    parts = line.split('|')
    if len(parts) < 3:
        continue
    commit, file = parts[0].strip(), parts[1].strip()
    rest = parts[2:]
    folder = switch = ''
    if len(rest) >= 3 and FOLDER.fullmatch(rest[-2].strip()) and SWITCH.fullmatch(rest[-1].strip()):
        folder, switch = rest[-2].strip(), rest[-1].strip()
        rest = rest[:-2]
    text = '|'.join(rest).strip()
    print('\t'.join([commit, file, text, folder, switch]))
