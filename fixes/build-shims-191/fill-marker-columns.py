#!/usr/bin/env python3
"""Fill the optional `| folder | switch` columns of fix-markers.txt (job N), best effort.
    fill-marker-columns.py fix-markers.txt --repo <Madeira git repo> --pending <pending-prs dir> --catalog <ConfigCatalog.generated.swift>
        [--gen build/tools/gen-config-catalog.py] [--out new.txt]
Lines that already have both columns are kept as they are. For the others:
  folder: the pending-prs folder whose HEAD.txt/README/PR/REVIEW/RESULT names the commit; else a folder name found in the marker text ("[name]", "rev=name-N") or in the commit's subject/body
          (longest name that appears as a whole word); else "?".
  switch: an env.MADEIRA_X / catalog key named in the marker text; else the one catalog key the commit's added lines read
          (several: the one whose name shares a word with the folder, else "?"); none when the commit's added lines read
          no switch at all; "?" when the commit is not in --repo.
Prints a summary and the lines it could not fill to stderr."""
import argparse, os, re, subprocess, sys

ap = argparse.ArgumentParser()
ap.add_argument('markers'); ap.add_argument('--repo', required=True); ap.add_argument('--pending', required=True)
ap.add_argument('--catalog', required=True); ap.add_argument('--gen'); ap.add_argument('--out')
a = ap.parse_args()

folders = sorted((d for d in os.listdir(a.pending) if os.path.isdir(os.path.join(a.pending, d))), key=len, reverse=True)
keys = set(re.findall(r'ConfigOption\(key: "([^"]+)"', open(a.catalog, encoding='utf-8').read()))
if a.gen and os.path.exists(a.gen):
    keys |= set(re.findall(r'^\s+"((?:env\.)?[A-Za-z0-9_.-]+)": \{', open(a.gen, encoding='utf-8').read(), re.M))
envkeys = {k[4:]: k for k in keys if k.startswith('env.')}
# Commit hashes the folders themselves name (HEAD.txt, README, PR.md, REVIEW.md, RESULT.md): the strongest link.
hash_to_folder = {}
for f in folders:
    for name in ('HEAD.txt', 'README.md', 'PR.md', 'REVIEW.md', 'RESULT.md', 'README-final.md'):
        path = os.path.join(a.pending, f, name)
        if os.path.exists(path):
            for h in re.findall(r'\b[0-9a-f]{7,40}\b', open(path, encoding='utf-8', errors='replace').read()):
                hash_to_folder.setdefault(h[:7], f)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
parse_re_f = re.compile(r'[A-Za-z0-9._-]+|\?|-'); parse_re_s = re.compile(r'env\.[A-Za-z0-9_]+|[a-z0-9][a-z0-9.-]*|none|\?')

def git(*args):
    r = subprocess.run(['git', '-C', a.repo, *args], capture_output=True, text=True, errors='replace')
    return r.stdout if r.returncode == 0 else None

cache = {}
def commit_info(c):
    if c not in cache:
        msg = git('log', '-1', '--format=%s%n%b', c)
        diff = git('show', '--format=', '--unified=0', c) if msg is not None else None
        added = '\n'.join(l for l in (diff or '').splitlines() if l.startswith('+') and not l.startswith('+++'))
        cache[c] = (msg, added)
    return cache[c]

def word_in(name, text):
    return re.search(r'(?<![A-Za-z0-9-])' + re.escape(name) + r'(?![A-Za-z0-9-])', text) is not None

def find_folder(text, msg, commit=''):
    if commit[:7] in hash_to_folder:
        return hash_to_folder[commit[:7]]
    for f in folders:
        if f'[{f}]' in text or re.search(r'rev=' + re.escape(f) + r'-\d', text):
            return f
    for f in folders:
        if msg and word_in(f, msg):
            return f
    return '?'

def find_switch(text, folder, msg, added):
    named = [envkeys[n] for n in re.findall(r'\b((?:MADEIRA|DXMT|FEX)_[A-Z0-9_]+)', text) if n in envkeys]
    if named:
        return named[0]
    if msg is None:
        return '?'
    reads = set(envkeys[n] for n in re.findall(r'"((?:MADEIRA|DXMT|FEX)_[A-Z0-9_]+)"', added) if n in envkeys)
    reads |= set(k for k in re.findall(r'(?:madeira_cfg_(?:get|int|bool)|MadeiraConfig\.(?:get|bool))\(\s*"([a-z0-9][a-z0-9.-]*)"', added) if k in keys)
    reads |= set(envkeys[k[4:]] for k in re.findall(r'"(env\.[A-Z0-9_]+)"', added) if k[4:] in envkeys)
    if len(reads) == 1:
        return reads.pop()
    if not reads:
        return 'none'
    words = set(re.split(r'[-_.]', folder.upper())) - {'', 'FIX', 'MADEIRA'}
    best = [k for k in reads if words & set(re.split(r'[-_.]', k.upper()))]
    return best[0] if len(best) == 1 else '?'

out, unfilled, stats = [], [], dict(kept=0, filled=0, folder_q=0, switch_q=0)
for raw in open(a.markers, encoding='utf-8', errors='replace'):
    line = raw.rstrip('\r\n')
    if not line.strip() or line.lstrip().startswith('#'):
        out.append(line); continue
    parts = line.split('|')
    if len(parts) < 3:
        out.append(line); continue
    rest = parts[2:]
    if len(rest) >= 3 and parse_re_f.fullmatch(rest[-2].strip()) and parse_re_s.fullmatch(rest[-1].strip()):
        stats['kept'] += 1; out.append(line); continue
    commit, text = parts[0].strip(), '|'.join(rest).strip()
    msg, added = commit_info(commit)
    folder = find_folder(text, msg, commit)
    switch = find_switch(text, folder, msg, added)
    stats['filled'] += 1
    stats['folder_q'] += folder == '?'; stats['switch_q'] += switch == '?'
    if folder == '?' or switch == '?':
        unfilled.append(f'{commit} folder={folder} switch={switch} ({"not in repo" if msg is None else (msg.splitlines() or [""])[0][:70]})')
    out.append(f'{line.rstrip()} | {folder} | {switch}')

text = '\n'.join(out) + '\n'
if a.out:
    open(a.out, 'w', encoding='utf-8').write(text)
else:
    sys.stdout.write(text)
print(f'fill-marker-columns: {stats["kept"]} lines already had columns, {stats["filled"]} filled; folder unknown on {stats["folder_q"]}, '
      f'switch unknown on {stats["switch_q"]}', file=sys.stderr)
for u in unfilled:
    print('  ? ' + u, file=sys.stderr)
