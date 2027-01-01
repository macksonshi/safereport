# Offline baseline demonstration
Download the repository source archive from GitHub or clone it on a connected trusted device. Record the commit SHA. Transfer the extracted source to the demonstration device. Python 3 is required; Node.js is needed for tests.
From repository root run:
    python3 -m http.server 8000 --bind 127.0.0.1
Open http://127.0.0.1:8000 in a clean browser profile. Disconnect external networking and reload. Use fictional examples only. Inspect browser network requests; all application requests should be loopback. This is a manual verification procedure, not a certified isolation result.
Run node --test tests/*.test.mjs and node evaluation/benchmark.mjs.
Stop server with Ctrl+C. Clear browser data and clipboard as appropriate. Source archive does not include Python, Node or an advanced model.
