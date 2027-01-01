#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
node --test tests/*.test.mjs
python security/test_service.py
python security/test_windows.py
python security/test_desktop_service.py
python security/test_setup_runtime.py
python security/test_intake.py
mkdir -p reports
run_dir=$(mktemp -d reports/candidate-XXXXXXXX)
python advanced/benchmark.py --predictions "$run_dir/predictions.jsonl" > "$run_dir/performance.json"
cat "$run_dir/performance.json"
node evaluation/compare.mjs "$run_dir/predictions.jsonl" > "$run_dir/comparison.json"
echo "Synthetic evaluation evidence: $run_dir (not independent or a security audit)."
