#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
node --test tests/*.test.mjs
node evaluation/benchmark.mjs
node evaluation/performance.mjs
python3 -m py_compile advanced/local_ner.py advanced/score.py
echo "Baseline and syntax checks only. Advanced model, browser security and offline release gates require separate evidence."
