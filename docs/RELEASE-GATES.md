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


## Integrated candidate update
Implemented: local API, model mode/status, fail-closed output reanalysis, qualitative risk warnings, diverse evaluation and real-model benchmark runner, portable source / optional native wheelhouse packaging workflow. Developer tests passed 40 JS and 7 local API tests. Not yet verified: real model through browser, full comparative metrics and memory, integration browser test, OS-level isolation, independent multilingual review, dependency and model redistribution licensing, reproducible native packages on macOS/Windows/Linux, independent security assessment. Do not tag a field-ready release. Candidate only.

## v0.3 macOS candidate
User-reported v0.2 integrated browser and benchmark results are recorded in HRF technical evidence. The v0.3 Mac launcher and detection refinements are implemented as source with native build automation, not independently validated. Verify Apple Silicon native build/run, actual WebKit limitations, parent shutdown, native text export, real model long windows, and comparative results after the new code. No notarization, sandbox, signed public release or self-contained installers yet.

## v0.4 distribution candidate
Native installer source, original icon, guided setup, offline pack import and diagnostics, session actions, DMG builder and optional draft release workflow implemented. Test the actual DMG on Apple Silicon and Intel if distributing to both; verify an entirely fresh Python-less Mac workflow, native UI exports, offline dependency/model import, actual model load, and all security controls. Public signing/notarization, trusted artifact provenance, redistribution licensing, independent privacy evaluation and a field security audit remain open. No release publication is implied by source changes.

## v0.5 reporting and central intake candidate
Functional gates: synthetic regression of complete ID/address spans, redundant contact
suppression, extractive evidence preservation, editable fields, export locking and
re-analysis, structured schema, native compilation and packaging, role separation,
duplicate receipts, review transitions, monitoring summary and reduced alert payload.
Still open: actual local writer checkpoint/license/latency and multilingual factual
evaluation, native PDF/DOCX/HTTPS runtime tests, independent reconstruction/privacy
review, audited central hosting and safeguarding process, recipient authorization
and delivery monitoring, private Congo Evidence production adapter, Apple Developer
ID notarization, standalone offline runtime and model packaging. No field use.

## v0.6 human-rights reporting gates
Evidence-link consistency tests and synthetic central review/alert tests are
necessary but not independent factual validation. Real use remains blocked by
writer quality evaluation, independent privacy/security assessment, clean-Mac
installation, per-person authentication and hardened private hosting, encrypted
data lifecycle, and operational safeguarding and stakeholder authorization.
The Congo Evidence live adapter requires a verified production schema and
publication review policy. The candidate must never populate the public corpus.
