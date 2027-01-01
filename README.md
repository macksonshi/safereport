# SafeReport

An open-source privacy-review project developed by Vijana Africa, intended to help journalists, whistleblowers and human rights defenders reduce identity exposure before sharing reports.

**Experimental prototype — fictional data only. Not audited. Not a guarantee of anonymity.**

## Current functionality
- Local rule-based detection of email addresses, phone-like strings and explicit self-identification phrases.
- Editable redaction suggestions and English, French and Swahili interface.
- No application accounts, telemetry, external runtime dependencies or report submission.

## Run locally
Clone this repository, then from its root run:

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```
Open http://127.0.0.1:8000 in a modern browser. Use fictional examples only. The application can operate without internet access once obtained locally.

## Tests
With Node.js 20 or newer, run `node --test tests/*.test.mjs`.

## Local machine learning
The experimental multinomial naive Bayes classifier learns from 24 synthetic examples across English, French and Swahili. It flags possible contextual identifiers for manual review after deterministic redaction. It is not a large language model, does not generalize reliably, and has not been independently validated. Seven initial classifier smoke checks matched expected outcomes; these are not accuracy estimates. Unknown vocabulary may be missed.

## Demonstration
Select a language, load a fictional example, and click Review. Inspect suggested redactions and contextual flags. Edit the output manually. No real testimony.

## Roadmap
More capable local multilingual AI integration and independent evaluation are planned. Future work includes contextual identifier detection, synthetic evaluation datasets, accessibility review, independent security assessment and controlled consultations. No live testimony before appropriate safeguards and review.

See [Security](SECURITY.md), [Privacy](PRIVACY.md) and [Threat model](THREAT_MODEL.md).

## License
Apache-2.0. See LICENSE.

## Alpha workspace update
Typed localized redactions, initial explicit address and identity-number patterns, and per-finding selection are implemented. Contextual flags are advisory; edit the proposed output manually. Changing a selection regenerates the output. Run `node tests/evaluate.mjs` for 300 repetitive synthetic direct-detection cases; see [evaluation limitations](docs/EVALUATION.md). No formal release or independent validation yet.

## Decision workspace
The alpha development interface highlights direct and contextual findings and supports mask, user-written generalization, or retain decisions. Copy and text download are disabled until flagged contextual decisions are made. This is not a safety gate: undetected identifiers, retained details, manual edits and generalizations can still expose identities. Clipboard and downloaded files may persist. Use fictional data only. Changing decisions regenerates the output. The French demonstration was checked against the committed workflow logic (three direct findings, one contextual flag); browser and CI verification remain pending.

## Multilingual review and export safeguards
Interface and analysis language are separate. Automatic and mixed modes run all three small classifiers; explicit language modes select one classifier while multilingual contextual rules remain active. Language hints are heuristic, not validated language identification. Employment, family, location and unique-role cues supplement the classifier. Before copy/download, output is reanalyzed and residual finding counts shown; users must acknowledge residual risks. Edits and decision changes reset acknowledgment. This does not prevent manual copying or guarantee anonymity. Four developer smoke checks were executed against the committed engine; browser and CI verification remain pending. Fictional data only.

## Alpha refinements
Narrow name-only duplicate suppression, decimal coordinate pairs, selected social profile URLs and handles, explicitly introduced aliases and expanded family cues. These are heuristic patterns, not comprehensive recognition; coordinates may be ordinary numbers and handles may be ambiguous. No independent validation. Export guidance and conditional generalization fields updated.


## v0.2.0-alpha integrated candidate

Start the hardened local service from your existing model environment (default port 8765):
```sh
cd ~/safereport
source ~/.safereport-ai/bin/activate
python advanced/server.py
```
Open http://127.0.0.1:8765/ (not the GitHub Pages demo). Select Standard, Advanced or Hybrid, load a fictional example, review each finding, and recheck the exact proposed output before acknowledging residual risks. Advanced/hybrid require the verified local model; failures disable export instead of silently switching to Standard. Maximum model input is 512 tokens; split or shorten fictional reports deliberately, and note that splitting loses cross-section context. Standard can run without model or Python dependencies using `python advanced/server.py --standard-only`. All modes remain experimental.

Run the full developer regression and real local transformer comparison from the activated environment:
```sh
sh scripts/verify-integrated.sh
```
Detailed synthetic error spans and metrics are written under ignored `reports/`. For the additional browser integration test install Python Playwright and Chromium while connected, then run `python security/integration_browser.py` (uses synthetic model responses, not weights). Test the actual service with Wi-Fi disconnected separately.

See [portable packaging](distribution/README.md), [technical evidence](docs/HRF-TECHNICAL-EVIDENCE.md), [release gates](docs/RELEASE-GATES.md).

For the real-model browser check with the existing Node Playwright installation, keep the service running in one terminal and execute `node security/browser-check.mjs --advanced` in another, preferably with Wi-Fi and other network connections disconnected. It exercises both advanced and hybrid modes, output editing/recheck, a simulated inference connection failure, and application request/storage monitoring. No model quality assertion is inferred from this smoke check.

## macOS desktop v0.3.0-alpha candidate

A native macOS Swift/AppKit launcher and embedded nonpersistent WebKit view have been added. Reuse the installed local Python environment and model; no remote service or automatic download is required.

```sh
cd ~/safereport
git pull origin main
sh distribution/macos/build.sh
open dist/SafeReport.app
```

See [macOS build and verification](distribution/macos/README.md). The application remains fictional-data-only. The launcher build requires Apple Command Line Tools and the existing native Python/model environment; it is not a self-contained signed/notarized installer. The macOS build and real-model regression are pending target-device verification.

The v0.3 candidate also repairs touching name fragments within a Unicode word, retains model clue spans when contextual groups merge, supports overlapping bounded token windows (8,000-character report limit, no silent truncation), and reports annotated direct-span coverage separately from exact-span matching. Re-run the synthetic benchmark after this update; earlier accuracy values do not establish v0.3 results.

## v0.4.0-alpha: macOS DMG candidate
Build on your Mac using `sh distribution/macos/package-dmg.sh` then `open dist-v0.4`. The DMG includes a drag-to-Applications link, local onboarding and original icon. The application can assist with the official Python 3.12 installer, create a local environment, import hash-pinned offline wheelhouse and authorized model packs, display diagnostics, and clear its own most recent clipboard copy. Existing runtime/model files can be reused. No automatic unreviewed model or dependency downloads. See [macOS distribution and setup](distribution/macos/README.md). The DMG excludes the external Python runtime and model weights and requires platform verification; not a self-contained/notarized public installer. GitHub Actions can create a draft prerelease after successful native build.

## v0.5.0-alpha: reporting and Vijana Africa intake candidate
The new reporting workflow prepares an editable extractive narrative and structured
incident record after exact privacy recheck. Optional locally installed generative
model supports draft/translation assistance; it is not bundled or accuracy-validated.
Report abuse in conflict, mining and communities using confirmed categories for child
labor, forced labor, sexual violence, displacement, smuggling and others. Preserve
uncertainty and source attribution; never infer missing facts. Recheck every edited
field, review residual clues, then choose JSON/CSV/Markdown/TXT or macOS PDF/DOCX.
The app remains offline by default. Explicit HTTPS submission or portal upload uses
the separately configured [fictional intake service](intake/README.md) with receipt,
private review queue, monitoring counts and operator-approved category-only alert
feed. [Congo Evidence staging contract](docs/INCIDENT-SCHEMA.md) is not a live import.
Read [the reporting workflow](docs/REPORTING-WORKFLOW.md) and release gates. No real
reports, automatic public publishing or stakeholder notifications.

Existing Mac: quit SafeReport, pull main, run `sh distribution/macos/package-dmg.sh`
and open `dist-v0.5`. Existing reviewed Python and NER model may be reused. Candidate
DMG remains unnotarized and excludes runtime/model files. For an optional reviewed
writer model already obtained locally, prepare a private pack via
`python distribution/macos/prepare-writer-pack.py --model /path/to/local/model --output /path/to/private-pack --license-reviewed`.
Review the model license, source revision and manifest separately; import that pack
using Setup & Diagnostics. Use a compatible safetensors causal instruction model
with chat template, no remote code; no named checkpoint is approved or supplied.

## v0.6.0-alpha evidence-linked reporting candidate

Schema v2 links exported fields and category suggestions to exact approved
statements and source attribution, rejects unsupported fields, and keeps generated
AI drafts separate from export. The native app offers optional setup-only pinned
writer provisioning and branded PDF output. The separate intake prototype supports
editorial review, correction, duplicate review, recipient-scoped alert feeds and
private Congo Evidence staging. All use fictional data only. See
[workflow](docs/REPORTING-WORKFLOW.md), [schema](docs/INCIDENT-SCHEMA.md), and
[intake instructions](intake/README.md). No live deployment, independent factual
verification, signed/notarized distribution or production security validation.
