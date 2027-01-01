# Vijana Africa incident intake — experimental demonstration

Separate from the offline SafeReport app, this local example implements a centralized
SQLite intake, authenticated submission/review/alert APIs, and a web review portal.
It deliberately accepts **fictional test records only**. It does not connect to a live
Congo Evidence database, publish allegations, contact authorities, deliver SMS/email,
or provide emergency response. No real victims, sources or reporters should use it.

## Run a fictional local demonstration

On a trusted test machine with Python 3.12, create a private folder outside the
repository. Generate three distinct cryptographically random access tokens; share
only the appropriate role token with each test operator. Do not paste them into
GitHub, chat, logs, command history, or a public website.

```sh
umask 077
mkdir -p "$HOME/.safereport-intake-demo"
export SAFEREPORT_SUBMIT_TOKEN="$(python3 -c 'import secrets;print(secrets.token_urlsafe(48))')"
export SAFEREPORT_REVIEW_TOKEN="$(python3 -c 'import secrets;print(secrets.token_urlsafe(48))')"
export SAFEREPORT_STAKEHOLDER_TOKEN="$(python3 -c 'import secrets;print(secrets.token_urlsafe(48))')"
python3 intake/server.py --db "$HOME/.safereport-intake-demo/intake.sqlite" --port 8870
```

Open http://127.0.0.1:8870/ on that test machine. Retrieve the relevant token
privately from the environment of the launching shell (stop the service or use
a separately protected configuration process; do not commit or share credentials).
Use Submit reviewed report to choose an exported fictional SafeReport JSON, inspect
its exact content, and authorize transfer. A receipt is returned; identical canonical
payloads deduplicate. Review role sees pending records, urgent records first, counts
and overlapping categories. Accept into editorial review or reject. A second
explicit action approves at most one category-only alert. Stakeholder role sees only
approved alerts, their category, reporter-selected urgency, generated alert ID and
alert timestamp. Views poll every five seconds while connected.

The optional native desktop **Submit reviewed JSON online** action requires an
operator-provided exact HTTPS endpoint ending in /api/incidents and submission token.
It sends only a human-approved structured snapshot, refuses redirects, uses default TLS
certificate validation, and does not remember credentials. The offline web view itself
still has no third-party network access. For the HTTP loopback demonstration use the
portal upload, not native HTTPS transfer. No default Vijana Africa URL is embedded.
The service has basic optional TLS arguments but binds loopback; do not expose this
demo to an untrusted network.

## API summary

| Method/path | Token role | Result |
| --- | --- | --- |
| POST /api/incidents | submit | Exact-schema JSON, receipt, deduplication |
| GET /api/incidents | review | Latest 100 private records; urgent pending first |
| GET /api/summary | review | Aggregate counts of all submitted records, not verified events |
| POST /api/review | review | accept_for_review, reject, approve_alert |
| GET /api/alerts | stakeholder | Latest 100 category-only approved alerts |
| GET /api/congo-evidence/staging | review | Private, non-publication-eligible staging candidates |

Use Authorization: Bearer <role token>. POST JSON with Content-Type: application/json;
browser requests require same origin when an Origin header is present. For review,
send exact keys id, action, category (null except for an alert), confirmed (true).
Transport does not retry automatically; a missing receipt means unknown outcome.
The database records transition timestamps and receipt IDs, not reporter accounts.

## Before any live deployment (mandatory)

- Independent abuse, security, privacy and safeguarding review; a threat model for
  conflict and mining settings, especially children, sexual violence and retaliation.
- Organizational data protection and consent/transfer policies, lawful access,
  least-privilege named accounts, MFA, revocation, audit and retention/deletion.
- Review of hosting jurisdiction, TLS, DNS, trusted endpoint distribution and metadata
  risks. SQLite here is **not encrypted**; use reviewed encrypted storage and backups.
- Proper production web service, per-user isolation/roles, rate limiting, abuse
  controls, monitoring, incident response and safe credential management.
- Validated direct/indirect identifier detection and editorial verification; a
  synthetic flag is not proof the content is fictional. No central public publishing.
- Establish referral and escalation protocols with trusted, vetted stakeholders:
  never automatically contact a named party, security force, employer or alleged
  perpetrator; do not assume an alert is safe merely because it omits names.
- Integration contracts, acknowledgement and delivery systems for stakeholders,
  with human authorization and suppression when categories/timestamps could
  identify a person. No claim of real-time external delivery; this demo produces
  an authenticated polling feed while online. Disconnected reports stay local.

See ../docs/REPORTING-WORKFLOW.md and ../docs/INCIDENT-SCHEMA.md.
