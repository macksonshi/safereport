#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
test -z "$(git status --porcelain)" || { echo "Commit or remove local changes first"; exit 1; }
node --test tests/*.test.mjs
sha=$(git rev-parse --short HEAD)
out="../safereport-baseline-$sha.zip"
git archive --format=zip --prefix=safereport/ --output="$out" HEAD
python3 -c 'import hashlib,sys; p=sys.argv[1]; print(hashlib.sha256(open(p,"rb").read()).hexdigest(),p)' "$out"
echo "Source archive only; no runtimes or model weights bundled."
