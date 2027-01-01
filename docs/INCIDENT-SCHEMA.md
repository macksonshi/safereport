# Open incident interchange v1 (fictional candidate)

Schema identifier: org.vijanaafrica.safereport.incident.v1
The JSON object contains the following exact keys. Do not append original testimony,
private notes, hidden identifiers, attachments, GPS coordinates, reporter identity,
or automatically extracted EXIF/file metadata.

- schema, synthetic (true), status ("unverified"), requires_editorial_review (true)
- categories: explicit human-confirmed values from the app taxonomy
- source_type: witness, secondhand, document, unspecified
- urgency: urgent, routine, unspecified (reporter's selection, not validated severity)
- language: en, fr, sw, mixed, unspecified
- title, narrative (required, human-edited, max 400 / 6500 characters)
- date, location, affected, actors, needs (nullable, max 400 characters, no inferred facts)
- safeguarding_review_required: true for child labor, sexual violence, forced labor,
  armed conflict, physical violence, human trafficking, abduction, intimidation,
  hazardous mining

Categories: forced_displacement, child_labor, forced_labor, sexual_violence,
physical_violence, armed_conflict, smuggling, mining_abuse, property_seizure,
humanitarian_need, human_trafficking, abduction, intimidation, hazardous_mining,
environmental_harm, other. Category proposals from keyword matching are not evidence;
users must confirm. Sexual violence and child abuse require privacy and safeguarding
considerations beyond named-entity detection.

CSV uses the same fields with spreadsheet-formula neutralization. Narrative exports
label the record fictional and unverified. JSON is the interoperable transfer format.
The intake receiver rejects extra keys, non-fiction, invalid categories/metadata,
oversize records, and some obvious direct contact/location patterns. Validation is
not a privacy or authenticity guarantee.

Congo Evidence staging envelope: candidate_id (random intake receipt), source_type
("safe_report_testimony"), verification ("unverified"), publication_eligible (false),
synthetic (true), editorial_state, reported_incident (exact report).
No automatic import or publication. Eligible routing to a private reviewer queue only.
