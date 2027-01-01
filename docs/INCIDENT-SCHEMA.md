# Incident export schema v2
Identifier: `org.vijanaafrica.safereport.incident.v2`. Fictional only.
The wire object is strictly validated at export and intake. Required fields:
`schema, synthetic, status, requires_editorial_review, source_type, urgency,
categories, language, safeguarding_review_required, title, narrative, date,
location, affected, actors, needs, evidence, field_evidence, category_evidence`.
Synthetic must be true, status unverified, review required true. Title is a
localized controlled label. Unknown data fields are null (not guessed).
Categories use the existing sixteen stable codes (see src/reporting.mjs).

`evidence` is a nonempty ordered array of exact selected statements, each
`{id:"E1", text:"...", attribution:"firsthand"|"secondhand"|"document"|"mixed"|"unclear"}`.
Narrative must equal the selected texts separated by two newlines. Source type
is derived from attribution. Suggested attribution must be verified by the
reporter. Field values are exact substrings of selected evidence; multiple
values can be separated by "; ". `field_evidence` maps each of the five optional
fields to all supporting statement IDs (empty when null). `category_evidence`
maps selected codes to matching cue evidence IDs. Keyword matching does not
prove the classification is correct (negation, ambiguity, sarcasm and context
can defeat it). Same for substring linking, which does not prove entailment.
Neither the client nor server has a trusted copy of the original testimony;
intake validates internal consistency, not source authenticity or truth.
No original report or hidden masks are required by the server. Recheck residual
privacy findings and review every claim before export.

v1 exports are incompatible: re-review source testimony in v0.6 and re-export.
Legacy records already in SQLite remain visible but cannot be approved, staged
or alerted through v2 transitions. Use a separate v2 private demonstration DB.
Congo Evidence staging is a private candidate contract, not the public ingestion
schema. Every candidate is synthetic, unverified and publication_eligible:false.
