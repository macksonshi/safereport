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
