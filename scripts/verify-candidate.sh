#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
node --test tests/*.test.mjs
node evaluation/benchmark.mjs
node evaluation/performance.mjs
python3 security/test_service.py
python3 security/test_windows.py
python3 security/test_desktop_service.py
python3 security/test_setup_runtime.py
python3 -m py_compile advanced/local_ner.py advanced/server.py advanced/benchmark.py advanced/score.py distribution/package.py distribution/launch.py
node evaluation/compare.mjs
echo "Developer checks only; real model, browser, independent evaluation and OS security gates require separate evidence."
