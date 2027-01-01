# SafeReport

An open-source privacy-review project developed by Vijana Africa, intended to help journalists, whistleblowers and human rights defenders reduce identity exposure before sharing reports.

**Experimental prototype — fictional data only. Not audited. Not a guarantee of anonymity.**

## Current functionality
- Local rule-based detection of email addresses, phone-like strings and explicit self-identification phrases.
- Editable redaction suggestions and English, French and Swahili interface.
- No application accounts, telemetry, external dependencies or report submission.

## Run locally
Clone this repository, then from its root run:

```sh
python3 -m http.server 8000 --bind 127.0.0.1
```
Open http://127.0.0.1:8000 in a modern browser. Use fictional examples only. The application can operate without internet access once obtained locally.

## Tests
With Node.js 20 or newer, run `node --test tests/review.test.mjs`.

## Roadmap
Local multilingual AI integration is planned, not implemented. Future work includes contextual identifier detection, synthetic evaluation datasets, accessibility review, independent security assessment and controlled consultations. No live testimony before appropriate safeguards and review.

See [Security](SECURITY.md), [Privacy](PRIVACY.md) and [Threat model](THREAT_MODEL.md).

## License
Apache-2.0. See LICENSE.
