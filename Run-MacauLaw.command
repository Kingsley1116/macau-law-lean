#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
scripts/current.sh --roundtrip
open site/index.html
