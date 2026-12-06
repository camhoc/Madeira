#!/usr/bin/env python3
"""Manifest rows for builds/<N>/manifest.tsv (spec fixes/build-manifest-spec-2026-12-06.md, part A1).
Input: the rows fix-markers.sh collected (folder, commit, in_ipa, switch per checked marker), the app's
ConfigCatalog.generated.swift (defaults, test defaults, test games) and optionally the build's steps.tsv.
    fix-markers-manifest.py <collected.tsv> <ConfigCatalog.generated.swift> [steps.tsv]
Output (stdout): header `fix step commit in_ipa switch default_internal default_public kind`, one row per fix folder
(markers of one folder merged: in_ipa = no if any is missing, src if all are src, else yes), then one `unmarked` row
for every step in steps.tsv whose fix has no marker line."""
import collections, csv, re, sys

collected, catalog_path = sys.argv[1], sys.argv[2]
steps_path = sys.argv[3] if len(sys.argv) > 3 else ''
cat = {}
for m in re.finditer(r'ConfigOption\(key: "((?:[^"\\]|\\.)*)", title: "(?:[^"\\]|\\.)*", kind: \.(\w+), defaultValue: "((?:[^"\\]|\\.)*)", '
                     r'category: "(?:[^"\\]|\\.)*", note: "((?:[^"\\]|\\.)*)"[^\n]*?(?:testDefault: "([^"]*)")?(?:, testGames: "([^"]*)")?\),?\n',
                     open(catalog_path, encoding='utf-8').read()):
    cat[m.group(1)] = dict(kind=m.group(2), default=m.group(3), note=m.group(4), test=m.group(5) or '', games=m.group(6) or '')

steps = []   # (number, name, off text)
if steps_path:
    for row in csv.reader(open(steps_path, encoding='utf-8'), delimiter='\t'):
        if len(row) >= 4 and row[0].strip().isdigit():
            steps.append((row[0].strip(), re.split(r'[ (:]', row[2].strip(), 1)[0], row[3]))

def step_of(folder):
    for n, name, _ in steps:
        if name == folder or name.startswith(folder + '-') and name[len(folder) + 1:].isdigit():
            return n
    return '-'

def defaults(switch):
    o = cat.get(switch)
    if switch in ('', 'none', '?') or not o:
        return ('-', '-') if switch in ('', 'none') else ('?', '?')
    public = o['default'] or '0'
    internal = o['test'] or public
    if o['games']:
        internal = f'{o["test"]} ({o["games"]})'
    return internal, public

def kind(folder, switch):
    o = cat.get(switch)
    if o and (o['games'] or re.search(r'\b(log only|diagnostic|trace)\b', o['note'], re.I)):
        return 'trace?'
    if re.search(r'trace|probe|log|census|diag', folder):
        return 'trace?'
    if switch in ('', 'none'):
        return 'feature?'
    return 'fix?'

by = collections.OrderedDict()
for row in csv.reader(open(collected, encoding='utf-8'), delimiter='\t'):
    if len(row) < 4:
        continue
    folder, commit, in_ipa, switch = row[:4]
    key = folder if folder not in ('', '?', '-') else commit
    e = by.setdefault(key, dict(commits=[], ipa=[], switch=''))
    e['commits'].append(commit); e['ipa'].append(in_ipa)
    if switch and not e['switch']:
        e['switch'] = switch

print('fix\tstep\tcommit\tin_ipa\tswitch\tdefault_internal\tdefault_public\tkind')
for fix, e in by.items():
    ipa = 'no' if 'no' in e['ipa'] else 'src' if all(x == 'src' for x in e['ipa']) else 'yes'
    sw = e['switch'] or '?'
    di, dp = defaults(sw)
    commits = ','.join(dict.fromkeys(e['commits']))
    print('\t'.join([fix, step_of(fix), commits, ipa, sw, di, dp, kind(fix, sw)]))
marked = set(by)
for n, name, off in steps:
    if name in marked or any(name.startswith(f + '-') and name[len(f) + 1:].isdigit() for f in marked):
        continue
    m = re.search(r'env\.[A-Z0-9_]+', off)
    sw = m.group(0) if m else '?'
    di, dp = defaults(sw)
    print('\t'.join([name, n, '-', 'unmarked', sw, di, dp, kind(name, sw)]))
