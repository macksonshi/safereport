# SafeReport 0.6: evidence-linked incident preparation
Fictional data only. The design supports journalists and civil society documenting
human rights abuses in conflict settings, mining and communities.

1. Use offline privacy review, choose masking or generalization, edit and recheck
   the exact text. Acknowledge residual risks. Incident creation requires zero
   detected direct identifiers (not proof of anonymity).
2. Create an evidence-linked draft. Select exact statements and confirm source
   attribution (firsthand, secondhand, document, mixed, unclear). Uncheck
   identifying or irrelevant statements, including self-description. Sentences
   containing redaction markers are omitted; if needed edit the proposed testimony
   above to restore only approved non-identifying facts, then recheck and restart.
3. Review automatic date, affected-person and needs suggestions with evidence IDs.
   Use the cited suggestion or leave fields blank. Location and actor values are
   permitted only when they occur in included statements. Never infer a count,
   identity, affiliation or geography. Exact-word linkage is not semantic proof.
4. Explicitly confirm categories; multiple categories may apply. Keywords can
   match false positives or miss paraphrases. Determine whether the source really
   reports the category. Do not conflate a mining-site mention with abuse.
5. Optionally compare a local AI narrative via the separately provisioned writer.
   It is never directly exported. AI may mistranslate, distort or invent claims.
   Use review and exact evidence instead of trusting generated prose.
6. Recheck incident fields, confirm each claim and safeguarding. Never include
   survivor or child identifiers, precise safe locations, or unneeded source clues.
   Direct findings or unsupported evidence block export. Remaining context
   requires judgment. Output still retains language of each original statement.
7. Export JSON v2, CSV, Markdown, TXT, native Word or branded PDF. Files are not
   encrypted, and PDF may contain tool metadata. Copying or saving can leave traces.
8. Explicitly opt into HTTPS transfer only to configured, authorized intake.
   No automatic background transmission; no real endpoint is preconfigured.

## Vijana Africa review and response
Private SQLite demo intake validates payload consistency and assigns a receipt.
Identical payloads deduplicate; similar reports become candidates (token Jaccard
>=0.65 with shared category, recent 1,000 records, at least eight unique tokens).
This is a heuristic with both misses and spurious matches, not a unique-event
counter. Resolve candidate links manually; no automatic merges or deletions.
The reviewer accepts a report, checks source attribution and evidence,
safeguarding, privacy and unsupported allegations, then explicitly completes
the editorial check. Request correction or reject when appropriate. Even after
editorial check the incident is unverified. No alert or staging while newer
duplicate links are unresolved. A scoped alert contains only category, urgency,
timestamp, random alert ID and fictional/unverified marker. Revocation removes
it from future feed results, not copies. Feed polls every five seconds while
connected; no push delivery, external dispatch or emergency response.

Congo Evidence receives a private staging export after editorial check and
duplicate resolution; production ingestion and publication are NOT implemented.
A real adapter, authorization and provenance policy require the actual platform
schema and authorized hosting. Never upload synthetic records to the live corpus.

Production blockers: independent security and multilingual evaluation,
actual writer evaluation, encrypted data lifecycle, per-person auth/MFA,
retention and access governance, independent safeguarding review, vetted
stakeholder identities and transport threat model, live deployment and
production integration. Do not deploy the demo for real vulnerable reporters.
