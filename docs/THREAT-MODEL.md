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
