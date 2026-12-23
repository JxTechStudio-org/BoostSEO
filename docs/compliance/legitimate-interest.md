# Legitimate Interest Assessments: Rate Limiting and Server Logs

**Status: Approved by Jana** · Rule: CON-06 · Last updated: 2026-12-20

| Item | Assessment |
|---|---|
| Purpose | Stop one client from flooding the comments, analysis, analysis progress and PDF endpoints. |
| Data | IP address and request times. No sensitive data. |
| Necessity | The service has no accounts, so the IP address is the only available way to tell clients apart. |
| Reasonable expectation | Visitors can expect a public site to limit abuse. Network security is an example named in the guideline. |
| Retention | Memory only, never saved to the database. 30 seconds for comments and 60 seconds for analysis, analysis progress and PDF. An expired entry stays until the next request to the same endpoint, or a restart. |
| Possible harm | Low. People who share one IP address may be limited together for up to a minute. |
| Safeguards | Short window, no link to a name or email, not used for any other purpose. |
| Balance | The interest does not override visitors' rights. |

## Server logs

**Added 2026-12-20; approval: to_confirm** (the legal basis was chosen by the team; this assessment is new).

| Item | Assessment |
|---|---|
| Purpose | Run the service and investigate errors and attacks. |
| Data | Address of the connecting client or proxy, method, path without the query string, status, and exception type and location. No exception messages, URLs from the query string or comment content (SEC-06). |
| Necessity | Without logs the team cannot see failures or abuse. |
| Reasonable expectation | Visitors can expect a public site to keep basic access and error logs. |
| Retention | to_confirm: depends on the Docker log settings on the server. |
| Possible harm | Low: no names, contents or contact details. |
| Safeguards | Redaction in `backend/app/core/log_redaction.py`, tested in CI. |
| Balance | The interest does not override visitors' rights, if the retention is kept short. |

## Notice
The privacy policy states this use of the IP address and its legal basis ([privacy-policy.md](privacy-policy.md), sections 4 and 7).
