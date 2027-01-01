# SafeReport technical evidence — v0.2.0-alpha candidate
Repository: https://github.com/macksonshi/safereport

## Observed evidence
On macOS ARM64, Node 22.23.2, commit e06d6c9: 32/32 regression tests, 300 repetitive template-generated reports, 450 correct annotated detections, baseline p50 0.0433 ms, p95 0.0667 ms, RSS 48,513,024 bytes. Source ZIP SHA-256 50bd1f0326458186ef30fb7187a637eeb9fe294da2b07c69a5cadfd4edc01c7b. Previous baseline browser smoke check passed twice (application request monitoring, initial export restriction and storage checks, not OS isolation).

User-reported January 1, 2027: candidate masakhane/afroxlmr-large-ner-masakhaner-1.0_2.0 at revision d15d8ba541b2ddf439dc116b50c8a5fa8ace2c48 loaded from disk and processed four fictional cases with Wi-Fi on and then off. Same three findings both runs: French LOC, mixed ORG and LOC, no English or Swahili findings. No PER findings in those cases. Offline load 669 ms; four inference times 97.37, 38.47, 38.72 and 38.73 ms. This is a CLI demonstration, not integrated browser verification. Local manifest verification is not independent authentication. Candidate license declared AFL-3.0; redistribution and dependency license review pending.

Integrated candidate: 40 JS regression tests and 7 local HTTP/security unit tests passed in development workspace (synthetic injection, no real weights). 42 non-repetitive developer-authored synthetic reports across English, French, Swahili and mixed text: Standard direct exact-span TP 23, FP 0, FN 4 (precision 100%, recall 85.2%, F1 92.0%); contextual one-to-one overlap TP 12, FP 7, FN 13 (precision 63.2%, recall 48.0%, F1 54.5%). Small non-independent sample; not an accuracy estimate for field deployment. Separate real-model comparative results must be generated using the same cases, without changing annotations after seeing predictions. Chromium launch unavailable in the development workspace: integrated browser test not yet passed.

## Architecture and remaining evidence
Same-origin loopback inference, local file-verified weights, three modes, model readiness/failure status, output recheck and acknowledgment, qualitative combined-clue warnings. The advanced mode keeps structured identifier rules; hybrid adds person heuristics and baseline contextual classifier. No fallback without explicit user selection. Reports longer than the token limit are refused. No real reports should be entered. No model weights in GitHub. Source package and native wheelhouse build path are provided; fully standalone installers, independently reviewed multilingual gold, integrated offline verification, OS-level network isolation, security audit and signed reproducible artifacts are pending. 

## User-reported v0.2 verification and comparative evaluation (January 1, 2027)
Actual browser Chromium advanced flow: 6 successful local inference requests, zero observed external application requests, zero local/session storage/IndexedDB entries and no cookies, pass. Screenshot of mixed-language fictional review shows seven direct identifiers and four contextual review findings. This is not OS isolation or independent evaluation.

42 developer-authored fictional cases, exact direct span and greedy contextual overlap:
| Mode | Direct TP/FP/FN | Direct recall | Context TP/FP/FN | Context recall |
|---|---:|---:|---:|---:|
| Standard | 23/0/4 | 85.2% | 12/7/13 | 48.0% |
| Advanced | 25/5/2 | 92.6% | 15/0/10 | 60.0% |
| Hybrid | 25/5/2 | 92.6% | 23/7/2 | 92.0% |
Two v0.2 hybrid direct span misses (dev-02, dev-26) were adjacent fragments covering the annotated name. Exact-span metrics do not prove residual exposure. Hybrid direct precision 83.3%, F1 87.7%; contextual precision 76.7%, F1 83.6%. Developer-authored, not independent. Two 126-inference runs on macOS ARM64 Python 3.12.16 measured p50 37.72/37.66 ms, p95 39.70/38.85 ms, peak process RSS 2,034,253,824/2,034,188,288 bytes; load 650/672 ms. These are short-report benchmark measurements, not desktop or long-text latency.

## v0.3 desktop candidate
Added native Swift/AppKit launcher, ephemeral WebKit view, launcher-scoped random local endpoint and capability, parent pipe shutdown, local ad-hoc bundle builder, CI build workflow, native approved-export save and copy bridge, conservative name-fragment merge, overlapping bounded token windows, retained contextual clue detail, and span-coverage metrics. Development checks: 46 JS and 12 Python synthetic tests. macOS compile, signature verification, GUI behavior, actual model long-window smoke, benchmark re-run, network isolation and independent evaluation remain pending on the target Mac/CI. No public Developer ID/notarized or self-contained app, no model redistribution.
