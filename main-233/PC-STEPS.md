# Make 0.2.233 Will's main, then release it (PC, gh signed in as camhoc)
Run ONLY after the maintainer's own typed words name the step: open, merge, publish. One step at a time, in this order. STOP and report on any mismatch or failure. No force-push, no other branch, no other release.
MAIN=fbad430410b4075192166172447c859714726de9   HEAD=7ca79cfe5d15b793785918b29bb2091f58deabf7   (P = this folder; sha256 of each bundle is at the end)

## 0. Look first (changes nothing)
   gh api repos/willfaust/Madeira -q .permissions.push                      -> true
   gh api repos/willfaust/Madeira/git/ref/heads/main -q .object.sha         -> $MAIN
   git ls-remote https://github.com/willfaust/Madeira.git refs/heads/madeira-0.2.233 refs/tags/v0.2.233   -> nothing
   gh release view v0.2.0 -R willfaust/Madeira --json name,tagName,assets,body    -> write down title, file name and note style (step 3 follows them)
   gh pr list -R willfaust/Madeira --state open --limit 5 --json number,statusCheckRollup    -> did GitHub's build start and finish on recent PRs? If none ever ran, say so before going on.

## 1. Open
a. Engine branches, one new branch `madeira-0.2.233` on each camhoc fork. For r in FEX dxmt madeira-dock: fresh clone of https://github.com/camhoc/$r.git, then
   git fetch $P/$r.bundle madeira-0.2.233:madeira-0.2.233 ; git rev-parse madeira-0.2.233 -> must be
     FEX e0acf508298e6cab4ee3f9ab330ef7e8c8ece068   dxmt 48acab1d80fdb2243aae698c4faebcb5384e88af   madeira-dock 0a8e88bc5c54e946bf9e2d27ddd72dad76de2fe8
   git push origin madeira-0.2.233:madeira-0.2.233
   wine: same name, on the commit that is already public as test/wine-233:
   gh api -X POST repos/camhoc/wine/git/refs -f ref=refs/heads/madeira-0.2.233 -f sha=3d627c83cfc7da77aa50b97aad4a752023bc9eb0
b. Main branch: fresh clone of willfaust/Madeira, git fetch $P/main.bundle madeira-0.2.233:madeira-0.2.233 ; rev-parse must be $HEAD ; git push origin madeira-0.2.233:madeira-0.2.233
c. Test that a clean copy finds every engine commit: git clone -b madeira-0.2.233 https://github.com/willfaust/Madeira.git t && cd t && . tools/build/rpmalloc-mirror.sh && git submodule update --init --recursive     -> no error. If it fails, do not open the PR.
d. gh pr create -R willfaust/Madeira --base main --head madeira-0.2.233 --title "$(cat $P/pr-title.txt)" --body-file $P/pr-body.md
   Report the link and the number N.
Undo: gh pr close N -R willfaust/Madeira --delete-branch ; delete the four madeira-0.2.233 fork branches (on the maintainer's word).

## 2. Merge (only when GitHub's build is green)
   gh pr checks N -R willfaust/Madeira      -> every check passes. The first build compiles LLVM, Wine and FEX, so it can take hours; look again later, don't loop.
   No checks at all, waiting for a runner, or any failure: STOP. Send the failing step's name and its last 60 log lines to the thread "Make our PRs easy for Will". Never skip a check, never merge red.
   main is still $MAIN and the PR head is still the commit that was built green (HEAD, or a later fix from that thread):
   gh pr merge N -R willfaust/Madeira --merge --match-head-commit <green head>      (merge commit, not squash)
   Write down the merge commit M:  gh pr view N -R willfaust/Madeira --json mergeCommit -q .mergeCommit.oid
Undo: gh pr revert N -R willfaust/Madeira (opens a revert PR; merging it gives $MAIN's files back, tested). Old main = $MAIN.

## 3. Publish 0.2.233
   gh release download 0.2.233-og -R camhoc/Madeira -D w233 ; sha256sum w233/*
     29508970425f1699cd232a2b7141ad5e4e4382757660f35748e9d33e3274263e  Madeira.Nightly.233.og.ipa            (397513957 bytes)
     f541c5c00299b100bc912bf2718084512cb67aad8c5373f66b096b6c1f181244  Madeira.Nightly.0.2.233.og.source.zip (208487041 bytes)
   Rename the two files to v0.2.0's file name style with 0.2.233 (default: Madeira-0.2.233.ipa and Madeira-0.2.233-source.zip).
   Tag like v0.2.0 (annotated, on main), from a clone of willfaust/Madeira:
     git tag -a v0.2.233 -m "Madeira 0.2.233" <M> && git push origin v0.2.233
   gh release create v0.2.233 -R willfaust/Madeira --verify-tag --draft --title "<v0.2.0's title style, default: Madeira 0.2.233>" --notes-file $P/release-notes.md w233/<ipa> w233/<zip>
   gh release view v0.2.233 -R willfaust/Madeira --json assets,isDraft    -> 2 files, sizes and digests as above
   gh release edit v0.2.233 -R willfaust/Madeira --draft=false --latest
   Check: releases/latest gives v0.2.233, both files download with the hashes above, v0.2.0 is still there.
   The released IPA is the tested 0.2.233 file, not the one GitHub built.
Undo: gh release edit v0.2.0 -R willfaust/Madeira --latest ; gh release delete v0.2.233 -R willfaust/Madeira --cleanup-tag

## 4. After the merge, if the maintainer's typed words include it
   Close our 15 app PRs (685, 687-697, 700-702), each with: "In main through #N." Leave wine 80, 81 and dxmt 59 open. Undo: gh pr reopen.

Bundles (sha256):
fe82dfbeca0bb889ad951038666b992ce0b6775aa9b7d3a0b1b59d6fb82c1e90  FEX.bundle
29f9786f08b60a99125c9d19c509a37210960df52d747c98e72d1dc0889786a5  dxmt.bundle
dcf1bac5d48d8c77e30230abb5707c1f9f703194ba715e820b448e5bf264c328  madeira-dock.bundle
3bee33a9c5cf908ad5ab1bd5cca89bc36c448057e57abec14857e1ac677265b4  main.bundle
