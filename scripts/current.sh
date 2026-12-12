#!/usr/bin/env bash
# By default continue the last interrupted run. Use --refresh for a new snapshot.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .cache results
from=""
mode=generate
refresh=no
again=""
while (( $# )); do
  case "$1" in
    --from) from="${2:?supply the cache directory}"; shift;;
    --refresh) refresh=yes;;
    --roundtrip) mode=roundtrip;;
    --recheck) again=--recheck;;
    --help|-h) echo 'scripts/current.sh [--refresh | --from DIRECTORY] [--roundtrip [--recheck]]'; exit;;
    *) echo "unknown argument $1" >&2; exit 2;;
  esac
  shift
done
if [[ -n "$again" && "$mode" != roundtrip ]]; then echo '--recheck requires --roundtrip' >&2; exit 2; fi
if [[ -n "$from" && "$refresh" == yes ]]; then echo 'Choose either --from or --refresh.' >&2; exit 2; fi
if ! mkdir .cache/current.lock; then echo 'Another collection is in progress. See .cache/current.lock' >&2; exit 1; fi
trap 'rmdir .cache/current.lock' EXIT
if [[ ! -x .cache/env/bin/python ]]; then python3 -m venv .cache/env; fi
export PATH="$PWD/.cache/env/bin:$PWD/.cache/lean/bin:$PATH"
python -c 'import requests, lxml.html' 2>/dev/null || python -m pip install -r requirements.txt
if [[ ! -x .cache/lean/bin/lake ]]; then scripts/bootstrap-lean.sh; fi
lake build
if [[ -n "$from" ]]; then
  if [[ "$from" -ef .cache ]]; then echo 'Use the current directory without --from.' >&2; exit 2; fi
  for d in list resolved files pdf status; do
    test -d "$from/$d" || { echo "missing $from/$d"; exit 2; }
  done
fi
if [[ "$refresh" == yes || -n "$from" ]]; then
  backup=".cache/snapshots/$(date -u +%Y%m%dT%H%M%SZ)"
  mkdir -p "$backup"
  for d in list resolved files pdf status; do
    if [[ -d .cache/$d ]]; then mv ".cache/$d" "$backup/"; fi
    if [[ -n "$from" ]]; then cp -R "$from/$d" .cache/; fi
  done
fi
if [[ -e results/roundtrip.tsv ]]; then mv results/roundtrip.tsv .cache/previous-roundtrip.tsv; fi
if [[ -z "$from" ]]; then
  python scripts/pipeline.py --"$mode" $again
elif [[ "$mode" == roundtrip ]]; then
  python scripts/roundtrip.py $again
fi
python scripts/publish.py
if [[ "$mode" == roundtrip ]]; then
  python scripts/evidence.py --update --local
else
  python scripts/evidence.py --update
fi
scripts/check.sh
