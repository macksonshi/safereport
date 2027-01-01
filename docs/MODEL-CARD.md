# SafeReport experimental model card
Current system: deterministic identifier patterns plus lightweight multilingual contextual classifiers and rules. English, French and Swahili are experimental. Language hints are heuristic.
Intended use: fictional-data privacy review demonstrations. Not validated for real testimony or anonymity.
Evaluation: run node evaluation/benchmark.mjs. The 300 generated cases are template-based developer smoke tests, not independent or representative. Exact-span metrics are reported separately for direct and contextual findings.
Advanced multilingual NER: not integrated. Candidate models must be evaluated for Swahili coverage, license, provenance, memory, latency and offline inference before adoption.
Known limitations: implicit identity, code switching, aliases, combined clues, spelling variation, incomplete redaction, false positives. Human review required.


## Optional writer candidate (v0.6)
Qwen/Qwen2.5-0.5B-Instruct pinned revision
7ae557604adf67be50417f59c2c2f167def9a775. Upstream pinned model card declares
Apache-2.0; the published weight SHA-256 is
fdf756fa7fcbe7404d5c60e26bff1a0c8b8aa1f72ced49e7dd0210fe288fb7fe.
Sources: https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct/tree/7ae557604adf67be50417f59c2c2f167def9a775
and the model.safetensors file at that revision. About 1 GB download; separate
from NER. A setup-only explicit download verifies the pinned weight checksum
and calculates local manifest hashes; the runtime uses only local safetensors
and disallows remote code. No actual writer test, license audit of training
data, or demonstrated Swahili reliability; generated prose is comparison only.
