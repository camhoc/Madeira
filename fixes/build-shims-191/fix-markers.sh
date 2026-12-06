#!/usr/bin/env bash
# After packaging: prove each fix is in the IPA itself, not just on the branch.
# ~/madeira-shims/fix-markers.txt lists, one per line:  <commit> | <file in the .app> | <text only that fix adds> [| <folder> | <switch>]
#   folder = the pending-prs folder name, switch = the off line's key (env.MADEIRA_X, a madeira.cfg key, or none); both
#   optional, read from the right (fix-markers-parse.py), "?" = not known yet.
# A fix whose commit is on this branch must have its text in that file, or the build fails.
# Build manifest (spec fixes/build-manifest-spec-2026-12-06.md, from 191): with MANIFEST=<path> the manifest rows
#   fix step commit in_ipa switch default_internal default_public kind
# are written there (STEPS=<build-0.2.N/steps.tsv> adds the step numbers and an `unmarked` row for every step without a marker).
set -uo pipefail
ROOT="${ROOT:-$HOME/Madeira}"; IPA="${1:-$ROOT/dist/Madeira.ipa}"
LIST="${LIST:-$HOME/madeira-shims/fix-markers.txt}"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
python3 "$HERE/fix-markers-parse.py" "$LIST" > "$D/markers.tsv" || { echo "ERROR: cannot parse $LIST"; exit 1; }
: > "$D/collected.tsv"
fail=0; n=0
while IFS=$'\t' read -r commit file text folder switch; do
  git -C "$ROOT" merge-base --is-ancestor "$commit" HEAD 2>/dev/null || continue
  # MADEIRA_MARKER_SKIP: a file of "<commit> | <text>" lines this one build removed on purpose (not retired for other builds).
  if [ -n "${MADEIRA_MARKER_SKIP:-}" ] && grep -qxF -e "$commit | $text" "$MADEIRA_MARKER_SKIP" 2>/dev/null; then echo "   skipped for this build  $commit  $file: \"$text\""; continue; fi
  n=$((n+1))
  # "src:<path>" checks the branch's source (for fixes that add no text to a binary);
  # text starting with "!" must NOT be there (an older version of the fix).
  if [ "${file#src:}" != "$file" ]; then target="$ROOT/${file#src:}"; where="source"; ipa=src
  else
    [ -f "$D/Payload/Madeira.app/$file" ] || unzip -q -o "$IPA" "Payload/Madeira.app/$file" -d "$D" 2>/dev/null
    target="$D/Payload/Madeira.app/$file"; where="IPA"; ipa=yes
  fi
  if [ "${text:0:1}" = "!" ]; then
    if grep -r -q -a -F -e "${text:1}" "$target" 2>/dev/null; then echo "   OLD VERSION $commit  $file has \"${text:1}\""; fail=1; ipa=no
    else echo "   ok (absent) $commit  $file: \"${text:1}\""; fi
  # -e: a marker may start with "-" ("--- One game run"), which grep would read as an option.
  elif grep -r -q -a -F -e "$text" "$target" 2>/dev/null; then echo "   in $where   $commit  $file: \"$text\""
  else echo "   MISSING  $commit  $file: \"$text\""; fail=1; ipa=no; fi
  printf '%s\t%s\t%s\t%s\n' "${folder:-?}" "$commit" "$ipa" "${switch:-?}" >> "$D/collected.tsv"
done < "$D/markers.tsv"
echo "fix markers checked: $n"
if [ -n "${MANIFEST:-}" ]; then
  python3 "$HERE/fix-markers-manifest.py" "$D/collected.tsv" "$ROOT/app/Madeira/ConfigCatalog.generated.swift" ${STEPS:+"$STEPS"} > "$MANIFEST" \
    && echo "manifest: $(($(wc -l < "$MANIFEST") - 1)) rows -> $MANIFEST" || { echo "ERROR: manifest not written"; fail=1; }
fi
[ $fail = 0 ] || { echo "ERROR: a fix on this branch is not in the IPA"; exit 1; }
