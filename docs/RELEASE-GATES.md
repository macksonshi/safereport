# v0.2.0-alpha release gates
Do not release as validated. Record commit SHA and evidence for each gate.
- [ ] Run advanced local NER with reviewed model and verify license, provenance and hashes.
- [ ] Integrate model findings into browser review with offset conversion and explicit failure states.
- [ ] Independently annotate diverse held-out English, French, Swahili and mixed-language reports; report per-category errors.
- [ ] Verify disconnected operation and automated browser network/storage tests.
- [ ] Run complete regression suite and record baseline and advanced latency/memory.
- [ ] Build and test offline packages on target platforms.
- [ ] Review threat model and publish limitations.
Existing 26 passing tests and 300 template reports are baseline evidence only.
