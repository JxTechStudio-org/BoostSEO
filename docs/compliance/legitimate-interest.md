# Legitimate Interest Assessments: Rate Limiting and Server Logs

**Status: Approved by Jana** · Rule: CON-06 · Last updated: 2026-12-24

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

**Status: Approved by Jana on 2026-12-23** · Added 2026-12-20

| Item | Assessment |
|---|---|
| Purpose | Run the service and investigate errors and attacks. |
| Data | Address of the connecting client or proxy, method, path without the query string, status, and exception type and location. No exception messages, URLs from the query string or comment content (SEC-06). |
| Necessity | Without logs the team cannot see failures or abuse. |
| Reasonable expectation | Visitors can expect a public site to keep basic access and error logs. |
| Retention | About 3 to 4 days for the container logs (Jana, 2026-12-23). |
| Possible harm | Low: no names, contents or contact details. |
| Safeguards | Redaction in `backend/app/core/log_redaction.py`, tested in CI. |
| Balance | The interest does not override visitors' rights, if the retention is kept short. |

### Note: the nginx logs are outside this assessment (2026-12-24)

This note does not change the decision above. It records a conflict for Jana to review.

According to Jana (2026-12-23), the nginx logs on the server are kept for 14 days and hold the full visitor IP address and the audited URL. The nginx log of the frontend container holds the same two items for about 3 to 4 days. The approved assessment describes only the redacted backend logs:

| Item | Approved assessment | nginx logs |
|---|---|---|
| Data | Path without the query string, no submitted URLs | Full IP address **and** the audited URL in the same line |
| Possible harm | Low | Higher: shows which visitor audited which site and when |
| Safeguards | Redaction, tested in CI | None (SEC-06) |
| Balance | Holds if the retention is kept short | 14 days, not the 3 to 4 days above |

The 14 days alone can be justified for investigating attacks. The main conflict is the data: the approval does not cover a full IP address stored next to the audited URL.

Options: stop logging the query string in both nginx logs (then the 14 days only need a short update here), shorten the period, or assess and approve these logs as they are. Decision: to_confirm (Jana).

## Notice
The privacy policy states this use of the IP address and its legal basis ([privacy-policy.md](privacy-policy.md), sections 4 and 7).
