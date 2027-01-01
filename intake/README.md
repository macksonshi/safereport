# Vijana Africa private incident intake (v0.6 synthetic candidate)
Use a new private SQLite file. This is a loopback-only demonstration, not a
production service or emergency channel. No actual victim information.

Generate separate high-entropy random tokens for submit, review, and stakeholder
roles, with optional separate safeguarding and monitoring groups:
```sh
export SAFEREPORT_SUBMIT_TOKEN="$(python3 -c 'import secrets;print(secrets.token_urlsafe(32))')"
export SAFEREPORT_REVIEW_TOKEN="$(python3 -c 'import secrets;print(secrets.token_urlsafe(32))')"
export SAFEREPORT_STAKEHOLDER_TOKEN="$(python3 -c 'import secrets;print(secrets.token_urlsafe(32))')"
export SAFEREPORT_STAKEHOLDER_SAFEGUARDING_TOKEN="$(python3 -c 'import secrets;print(secrets.token_urlsafe(32))')"
mkdir -p private
chmod 700 private
python3 intake/server.py --db private/demo-v2.sqlite
```
Open http://127.0.0.1:8870 locally. Enter the corresponding token in the
portal. Do not share reviewer or submit tokens with stakeholders. Optional
`SAFEREPORT_STAKEHOLDER_MONITORING_TOKEN` enables a separate monitoring group.
Submit only reviewed schema v2 JSON. Review queue includes evidence citations,
urgent records, states, category counts, correction/rejection, editorial check,
possible duplicates, scoped alert approvals and revocation. Staging JSON and
monitoring summaries are restricted to reviewers. Alerts are polled by
authorized recipient groups, not sent to phones/email or real organizations.

Optional TLS configuration is for a separately reviewed setup, still loopback.
The database is permission-restricted, not encrypted, and the prototype uses
shared role bearer tokens, not individual identities or MFA. It has no robust
production rate limits, audit identity, backup/retention, secure deletion,
network metadata protection, or independent audit. No live internet deployment.
See docs/REPORTING-WORKFLOW.md and docs/INCIDENT-SCHEMA.md.
