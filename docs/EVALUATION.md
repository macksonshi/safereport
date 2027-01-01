# Evaluation protocol

Current evidence: seven developer-authored smoke cases matched expected classifier outputs in a JavaScript execution environment. GitHub Actions is configured but its results are not yet verified. Training consists of 24 synthetic sentences. Neither smoke checks nor training data support population-level accuracy claims.

Before real-data testing: build independent held-out multilingual datasets with native-language reviewers; measure span-level precision/recall for direct identifiers and sentence-level precision/recall for contextual flags; report false negatives by language and risk category; test code switching, spelling variation, indirect identifiers, browser behavior and offline network isolation. Document failures and model provenance. Obtain independent security review and informed consent. No live testimony in this prototype.
