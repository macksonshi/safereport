# Experimental threat model
Fictional data only. No anonymity guarantee.
Assets: original testimony, identifying spans, proposed output, decisions and model files.
Trust boundaries: browser, loopback server, operating system, clipboard, downloaded files, model supply chain.
Threats: malicious extensions, compromised OS, shared device, browser restore, clipboard synchronization, residual identifiers, combined clues, malicious model artifacts, unexpected network requests.
Controls: local static serving, restrictive CSP, no external AI calls in baseline, explicit export acknowledgment. These do not protect against compromised devices or manual copying.
Verification required: clean browser profile, disconnected network, inspect all requests, test reload and storage, test clipboard and export, review dependency hashes and licenses. Never use actual testimony for testing.
Advanced model must be locally provisioned, checksum pinned, licensed and tested without network access. Do not silently fall back or label baseline as advanced AI.


## Local inference boundary
The dedicated server binds IPv4 loopback only, serves an explicit asset allowlist, rejects incorrect Host and POST Origin, requires an application header and JSON body, bounds request sizes, omits CORS, disables cache/request logging, and uses a restrictive CSP. These are application controls, not a sandbox or protection against malicious local processes, extensions, browser/OS diagnostics, memory dumps, swapped memory, compromised model artifacts, or a malicious browser. The static demo is not the advanced service. The process uses local-files-only, offline environment flags, and safetensors without remote code; an OS-level outbound firewall and independent audit are still required. Export rechecks exact output with the selected engine but can miss identifying information; clipboard, exports and manual copies can persist. One server instance is single-threaded; a slow request can deny service. Fictional data only.

## v0.3 desktop candidate
The native shell uses a per-launch ephemeral port and capability in API headers. The capability is passed directly over the child stdout pipe and is not put in URLs or persisted deliberately. Its stdin pipe watchdog reduces orphan-service risk. WebKit nonpersistent storage and exact-origin content rules/navigation filtering are application-layer controls, not an OS sandbox or egress guarantee. The external Python environment remains trusted and outside the ad-hoc signed bundle. Local processes/compromised OS, clipboard and export persistence, OS diagnostics, potential snapshots and memory remain risks. The native bridge accepts messages only from the active top-level origin and the page's verified export path; manual export/copy and reidentification risks remain. A long document is analyzed in overlapping bounded token windows, not by a whole-document model; overlapping results can overmerge or miss cross-window context. Independent native verification is pending.

## v0.4 setup and distribution boundary
Runtime setup performs no deliberate network dependency downloads: official Python.org opens only after user choice; a reviewed wheelhouse is selected locally, pinned/hash-required, binary-only/no-index, with URL/directive/duplicate requirements refused. This limits resolver behavior, not malicious Python/wheel code; local runtime and approved packs remain trusted and external. The manifest must be obtained through a trusted channel; a self-generated hash does not authenticate a publisher. Import verifies model byte equality and rejects symlinks and executable/pickle file types, avoids overwriting existing model files. The DMG is ad-hoc signed unless a maintainer supplies Developer ID credentials; DMG checksums are not publisher authentication. Session exit clears in-memory application state by process termination, but is not secure erasure. Clipboard clear is offered only for tracked unchanged current app copy, not synced clipboard history, external copies or exported files. No sensitive testimony or report data belongs in setup.

## Optional reporting transformation and intake (v0.5)
The local writer sees only the exact privacy-reviewed text after explicit approval;
prompt injection, hallucination, translation errors and omissions remain possible.
Generated drafts are untrusted, editable and rechecked. A human must verify every
claim and residual clue; detection cannot establish safe disclosure. No model code
from the hub, external inference or silent model downloads. Weights are local,
reviewed and manifest-matched, not publisher-authenticated.

A separate explicitly authorized online action transfers the approved structured
JSON to an exact operator-entered HTTPS endpoint; native redirects are rejected.
An IP address, time, device or traffic metadata may still identify someone. Only
fictional test intake is implemented. Role tokens are not named accounts/MFA; DB
is private permissions, not encryption. A shared role token, endpoint compromise,
OS compromise, spoofing, coercion, rare circumstances, compromised host or records
with real data mislabeled synthetic can expose sources. A category-only alert can
still reveal sensitive context or timing, and must be restricted and independently
reviewed. No automatic stakeholder contact or public publication. See intake runbook
for production security and safeguarding requirements.
