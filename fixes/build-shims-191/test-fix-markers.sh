#!/usr/bin/env bash
# Self-test for fix-markers.sh + its manifest (job N). Run: bash test-fix-markers.sh
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
fails=0; ok(){ if eval "$1"; then echo "PASS: $2"; else echo "FAIL: $2"; fails=$((fails+1)); fi; }
R=$T/repo; mkdir -p $R/app/Madeira $R/src; git -C $R init -q; cd $R
cat > app/Madeira/ConfigCatalog.generated.swift <<'C'
extension ConfigCatalog {
    static let generated: [ConfigOption] = [
        ConfigOption(key: "env.MADEIRA_A", title: "", kind: .bool, defaultValue: "0", category: "x", note: "a fix", choices: [], sources: ["a"], testDefault: "1"),
        ConfigOption(key: "env.MADEIRA_T", title: "", kind: .bool, defaultValue: "0", category: "x", note: "log only", choices: [], sources: ["a"], testDefault: "1", testGames: "exe:g.exe"),
        ConfigOption(key: "env.MADEIRA_ON", title: "", kind: .bool, defaultValue: "1", category: "x", note: "on", choices: [], sources: ["a"]),
    ]
}
C
echo "src marker here" > src/f.txt
git add -A; git -c user.name=t -c user.email=t@t commit -qm one; c1=$(git rev-parse --short HEAD)
git -c user.name=t -c user.email=t@t commit -qm two --allow-empty; c2=$(git rev-parse --short HEAD)
mkdir -p $T/ipa/Payload/Madeira.app; printf 'xx alpha-text yy pipe|text zz' > $T/ipa/Payload/Madeira.app/Madeira
(cd $T/ipa && zip -qr $T/M.ipa Payload)
cat > $T/markers.txt <<M
# comment | with | pipes
$c1 | Madeira | alpha-text | fix-a | env.MADEIRA_A
$c1 | Madeira | pipe|text | fix-p | none
$c2 | Madeira | missing-text | fix-m | env.MADEIRA_ON
$c2 | src:src/f.txt | src marker here | trace-t | env.MADEIRA_T
$c2 | Madeira | gmod | Multicore (Garry's Mod)
0000000 | Madeira | not on branch | fix-x | none
M
printf '85\t85-fix-a.patch\tfix-a (job): x\toff = env.MADEIRA_A = 0\n86\t86-new.patch\tnew-fix (job): y\tdefault on; env.MADEIRA_ON = 0\n' > $T/steps.tsv
out=$(ROOT=$R LIST=$T/markers.txt MANIFEST=$T/manifest.tsv STEPS=$T/steps.tsv bash "$HERE/fix-markers.sh" $T/M.ipa 2>&1); rc=$?
echo "$out" | sed 's/^/    /'
ok '[ $rc = 1 ]' 'a missing marker fails the build (exit 1)'
ok 'echo "$out" | grep -q "in IPA .*pipe|text"' 'a marker text with a | and the two columns is matched whole'
ok 'echo "$out" | grep -q "MISSING .*missing-text"' 'missing marker reported'
ok 'echo "$out" | grep -q "fix markers checked: 5"' 'off-branch commit skipped, 4-field line with a | in the text kept (5 checked)'
ok '[ -f $T/manifest.tsv ] && head -1 $T/manifest.tsv | grep -qx "fix	step	commit	in_ipa	switch	default_internal	default_public	kind"' 'manifest header'
row(){ grep "^$1	" $T/manifest.tsv; }
ok 'row fix-a | grep -qx "fix-a	85	$c1	yes	env.MADEIRA_A	1	0	fix?"' "fix-a row: $(row fix-a)"
ok 'row fix-p | grep -qx "fix-p	-	$c1	yes	none	-	-	feature?"' "fix-p row: $(row fix-p)"
ok 'row fix-m | grep -qx "fix-m	-	$c2	no	env.MADEIRA_ON	1	1	fix?"' "fix-m row: $(row fix-m)"
ok 'row trace-t | grep -qx "trace-t	-	$c2	src	env.MADEIRA_T	1 (exe:g.exe)	0	trace?"' "trace-t row: $(row trace-t)"
ok 'row new-fix | grep -qx "new-fix	86	-	unmarked	env.MADEIRA_ON	1	1	fix?"' "unmarked step row: $(row new-fix)"
ok 'grep -q "^$c2	" $T/manifest.tsv' 'a marker without columns gets a row under its commit'
echo "fix-markers self-test: $([ $fails = 0 ] && echo PASS || echo "FAIL ($fails)")"; exit $fails
