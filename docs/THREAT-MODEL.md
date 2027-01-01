# Experimental threat model
Fictional data only. No anonymity guarantee.
Assets: original testimony, identifying spans, proposed output, decisions and model files.
Trust boundaries: browser, loopback server, operating system, clipboard, downloaded files, model supply chain.
Threats: malicious extensions, compromised OS, shared device, browser restore, clipboard synchronization, residual identifiers, combined clues, malicious model artifacts, unexpected network requests.
Controls: local static serving, restrictive CSP, no external AI calls in baseline, explicit export acknowledgment. These do not protect against compromised devices or manual copying.
Verification required: clean browser profile, disconnected network, inspect all requests, test reload and storage, test clipboard and export, review dependency hashes and licenses. Never use actual testimony for testing.
Advanced model must be locally provisioned, checksum pinned, licensed and tested without network access. Do not silently fall back or label baseline as advanced AI.
