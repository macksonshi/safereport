# Evaluation protocol

Current evidence: seven developer-authored smoke cases matched expected classifier outputs in a JavaScript execution environment. GitHub Actions is configured but its results are not yet verified. Training consists of 24 synthetic sentences. Neither smoke checks nor training data support population-level accuracy claims.

Before real-data testing: build independent held-out multilingual datasets with native-language reviewers; measure span-level precision/recall for direct identifiers and sentence-level precision/recall for contextual flags; report false negatives by language and risk category; test code switching, spelling variation, indirect identifiers, browser behavior and offline network isolation. Document failures and model provenance. Obtain independent security review and informed consent. No live testimony in this prototype.

## Alpha direct identifier stress test
300 developer-authored template cases (100 per language; 50 positive and 50 negative each) executed against the committed direct detection engine in JavaScript. EN, FR and SW each: TP 50, FP 0, TN 50, FN 0; report-level precision, recall and F1 each 1.0 on this narrow set. These are repetitive, rule-aligned templates, not independent samples, span-level validation or contextual AI evaluation. They do not establish real-world accuracy. Run `node tests/evaluate.mjs` to reproduce. The French regression example preserved the introductory phrase and returned three typed redactions. Browser regression and full CI remain unverified.
