#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
case "$(uname -sm)" in
'Darwin arm64') os=darwin_aarch64; sha=49acada8749ad1343eff1224a3d2510ac61ed53363d37b5e738e8c587e7deabd;;
'Darwin x86_64') os=darwin; sha=476f9dcf7bee6a070e39a6b15cab7ada48b0086bd91d6e61aa1a454d3da409ce;;
'Linux x86_64') os=linux; sha=2b7ab1ed8b92d2e6abfaf41344823b510064dbc9c0260cac73eb496ab2dea6eb;;
'Linux aarch64') os=linux_aarch64; sha=35471998152191ef809418ce5bf61f8fc5f209e5e3be05b48bdc4949fdb3e726;;
*) exit 2;;
esac
mkdir -p .cache
cd .cache
name=lean-4.36.0-$os.tar.zst
if [[ ! -x lean/bin/lean ]]; then
  curl -fsSL --retry 3 -C - "https://github.com/leanprover/lean4/releases/download/v4.36.0/$name" -o "$name"
  echo "$sha  $name" | shasum -a 256 -c -
  mkdir -p lean.tmp
  zstd -dc "$name" | tar -xf - -C lean.tmp --strip-components=1
  mv lean.tmp lean
fi
lean/bin/lean --version
