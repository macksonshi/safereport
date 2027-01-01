# SafeReport 0.5 — safe incident preparation and intake

SafeReport is an experimental open-source, offline-first reporting prototype from
Vijana Africa. The design addresses journalists and civil society documenting human
rights violations in armed conflict, mining areas and communities. Fictional data
only until independent evaluation and security/safeguarding gates are passed.

## Reporter workflow

1. Enter a fictional testimony (English, French, Swahili or mixed). Review direct and
   contextual findings, approve redactions/generalizations, and inspect exact output.
2. Recheck exact output. Optional stricter testimony export blocks any detected direct
   identifiers. The incident preparation path always requires zero detected direct
   identifiers and explicit acknowledgment, not a guarantee of anonymity.
3. Create extractive narrative draft (works without another model) from the exact
   privacy-reviewed testimony. Complete sentences with placeholders are omitted to
   avoid garbled fragments; original approved text is available for comparison.
   Restore needed non-identifying facts manually, preserving first/secondhand
   attribution, uncertainty and meaning. Categories, date and humanitarian-need
   clues are suggestions, not classifications or verified factual claims.
4. Optional local causal instruction model can draft/rephrase/translate the approved
   testimony into the chosen UI language. It is not bundled, cannot be used until a
   reviewed model pack exists, and does not provide automated translation accuracy or
   factual verification. The generation prompt is not a security boundary.
5. Choose categories and reporter-selected urgency. Include only approved coarse
   geography; leave unknown dates, affected people, allegations and actors blank.
   Sensitive category warnings require extra safeguarding review: consent, retaliation,
   survivor/child safety, evidence handling, and whether any transfer is appropriate.
   Do not name survivors, children or sources in the prepared report.
6. Recheck all editable incident fields together using the selected detection mode.
   Direct findings block incident export; contextual findings appear individually.
   Acknowledge factual fidelity and residual risks manually after every change.
7. Export reviewed testimony as TXT or structured incident as JSON, CSV, Markdown,
   TXT, native DOCX or native PDF. PDF/DOCX export uses local native save, not a cloud
   converter. Files are unencrypted, may retain clues, and copies may persist.
8. Offline default: nothing transferred. Explicit native HTTPS transfer or separate
   authenticated portal upload is an optional action for the reviewed JSON only.

## Intake and Congo Evidence

The separate intake prototype stores synthetic submissions in a private SQLite DB,
assigns a receipt and deduplicates identical payloads. Urgent pending records are
prioritized; monitoring summaries count submitted reports, not distinct confirmed
events/victims. Staff can reject or accept for editorial review. Approval of a
category-only alert is a separate action, and the stakeholder feed never contains
the testimony, title, location, incident date, actor or reporter's identity.

Congo Evidence's existing continuous-intake workflow requires provenance, deduplication,
gazetteer/date resolution and editorial/publication gates. The intake exports a private
staging object for those reviewers rather than writing into the live corpus. All
candidate objects are synthetic, unverified, and publication_eligible:false. Do not add
these examples to Congo Evidence's production incidents.json or public research data.
Unknowns and withheld locations must not be inferred or fabricated. Define and test a
real adapter in the private Congo Evidence repository only after authorized reviewers
approve the schema and deployment. Alert relevance and safe recipients require a
human decision; real-time polling does not mean emergency dispatch.

## Operational limitations

Current code does not authenticate a reporter's identity, verify claims independently,
establish anonymity, guarantee delivery while offline, encrypt the exported file or
central DB, guarantee secure erasure, or supply a fully bundled, notarized installer.
Production deployment requires institution-approved infrastructure, licensed models,
clean-machine tests, independent multilingual evaluation, security audit, responsible
disclosure and safeguarding policies. No real-world field use before those gates.
