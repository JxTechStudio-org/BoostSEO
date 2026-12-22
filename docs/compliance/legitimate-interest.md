# Legitimate Interest Assessment: Rate Limiting by IP Address

**Status: DRAFT, not approved** · Rule: CON-06 · Last updated: 2026-12-16

| Item | Assessment |
|---|---|
| Purpose | Stop one client from flooding the comments, analysis, analysis progress and PDF endpoints. |
| Data | IP address and request times. No sensitive data. |
| Necessity | The service has no accounts, so the IP address is the only available way to tell clients apart. |
| Reasonable expectation | Visitors can expect a public site to limit abuse. Network security is an example named in the guideline. |
| Retention | Memory only, never saved to the database. 30 seconds for comments and 60 seconds for analysis, analysis progress and PDF. An expired entry stays until the next request to the same endpoint, or a restart. |
| Possible harm | Low. People who share one IP address may be limited together for up to a minute. |
| Safeguards | Short window, no link to a name or email, not used for any other purpose. |
| Balance | The proposed conclusion is that the interest does not override visitors' rights. |

## Still open
- Approval of this assessment: to_confirm
- The privacy policy should mention this use of the IP address (NOT-02, NOT-03).
