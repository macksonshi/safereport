# SafeReport experimental model card
Current system: deterministic identifier patterns plus lightweight multilingual contextual classifiers and rules. English, French and Swahili are experimental. Language hints are heuristic.
Intended use: fictional-data privacy review demonstrations. Not validated for real testimony or anonymity.
Evaluation: run node evaluation/benchmark.mjs. The 300 generated cases are template-based developer smoke tests, not independent or representative. Exact-span metrics are reported separately for direct and contextual findings.
Advanced multilingual NER: not integrated. Candidate models must be evaluated for Swahili coverage, license, provenance, memory, latency and offline inference before adoption.
Known limitations: implicit identity, code switching, aliases, combined clues, spelling variation, incomplete redaction, false positives. Human review required.
