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
  if grep -En '\b(sorry|admit|axiom|native_decide)\b' MacauLaw/*.lean ./*.lean; then exit 1; fi
  lake build
  if [[ "$mode" == --proofs ]]; then exit 0; fi
  export TEST_LEAN=1
else
  args+=(--offline)
fi
python3 -m unittest discover -s tests
node --check site/app.js
python3 scripts/evidence.py ${args[@]+"${args[@]}"}
if [[ "$mode" != --offline ]]; then
  .lake/build/bin/moexport | node tests/model.cjs --compare
else
  node tests/model.cjs
fi
