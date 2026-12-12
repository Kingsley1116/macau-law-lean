#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ -d .cache/env/bin ]]; then export PATH="$PWD/.cache/env/bin:$PATH"; fi
export PATH="$PWD/.cache/lean/bin:$PATH"
args=()
mode=all
for arg in "$@"; do
 case "$arg" in
  --offline|--proofs) mode="$arg";;
  --partial) args+=("$arg");;
  *) echo "unknown argument $arg" >&2; exit 2;;
 esac
done
if [[ "$mode" != --offline ]]; then
  lean --version | grep 'version 4.36.0,'
  if grep -En '(^|[^[:alnum:]_])(sorry|admit|axiom|native_decide)([^[:alnum:]_]|$)' MacauLaw/*.lean ./*.lean; then exit 1; fi
  lake build MacauLaw
  # Replay the aggregate module and its transitive imports in one empty kernel.
  # Parallel module imports can intermittently crash the checker on macOS.
  lake env leanchecker --fresh MacauLaw
  if [[ "$mode" == --proofs ]]; then exit 0; fi
  lake build moexport mocheck
  export TEST_LEAN=1
else
  unset TEST_LEAN
  args+=(--offline)
fi
python3 -m unittest discover -s tests
node --check site/app.js
python3 scripts/evidence.py ${args[@]+"${args[@]}"}
if [[ "$mode" != --offline ]]; then
  witness=$(mktemp -d)
  trap 'rm -f "$witness/Witness.lean"; rmdir "$witness"' EXIT
  python3 scripts/lookup.py BL --article 46 --lean > "$witness/Witness.lean"
  lake env lean "$witness/Witness.lean"
  .lake/build/bin/moexport | node tests/model.cjs --compare
else
  node tests/model.cjs
fi
