# REVIEW bcd-optin-dlls (author's own check, rule 0f; no second review)

Credit: ported from BCD by thebcd69 (https://github.com/thebcd69/bcd-games, commit c3e6e1b, BCD 0.1.1005), one of the
original Madeira devs; rule 5 as changed by Cameron Dec 9 allows direct copying with this credit. The dxdiagn patch
script is by Russell Barton (GPL-3.0-or-later), via BCD. BCD Material is GPL-3.0-only + LICENSE-BCD.md (copied in
files/build/wine-pe/bcd-patches/). A build with this posts full source. No AGPL code.

What it changes: nothing for any game without an env.MADEIRA_OPTIN_DLLS line, except removing a link to a *-optin.dll
that an earlier session left (only links whose target is a -optin file, or dbgcore.dll -> the bundle's dbghelp.dll).
It never deletes a real file: removeItemAtPath only runs on paths that are symlinks to those targets, or on the
<name>.dll path just before relinking it for a listed name (the farm relinks every shipped name each session).

Checked:
- Objective-C syntax of the new function with stub Foundation headers, clang -fsyntax-only -Wall -Wextra: clean.
- apply.py on willfaust/Madeira fbad430: 3 anchors found once, applied, idempotent; same anchors in public 181.
- build-optin-dlls.sh with a mock tree: builds only names not shipped, names them -optin, refuses an unconfigured tree
  for the patched part; bash -n clean.
- BCD's combase and dxdiagn scripts against wine-11.22: apply (2 and 3 edits). setupapi: 0 anchors, dropped (see README).
- Importer v2 gives byte-identical output to v1 when run without the new arguments.
Not checked: a real compile (needs the iOS toolchain: build thread); our own Wine branch's copy of combase/apartment.c
and dxdiagn/provider.c; anything on a device (row 135).
Clash check (cross-check REPORT): no C-row covers OPTIN_DLLS; D4 says port OPTIN_DLLS only and not the *_SRC switches,
done that way. Real 198/199 listings (Dec 11): our own dbgcore-optin.dll (fix dbgcore-optin, 183) ships; the reader
skips that name entirely (never links or removes it) and its dbghelp fallback only acts when neither dbgcore.dll nor
dbgcore-optin.dll ships. gamingtcui is missing from 199/200, so it is built as -optin (skipped where it ships).
