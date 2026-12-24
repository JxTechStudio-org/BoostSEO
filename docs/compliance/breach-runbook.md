# Breach Response Runbook

Rules: BRE-01 to BRE-06 · Last updated: 2026-12-24

## Contacts

| Role | Name and contact |
|---|---|
| Incident lead | Data Protection Officer, info@jxtechstudio.com |
| Person who can access the server | Data Protection Officer, info@jxtechstudio.com |
| Person who notifies SDAIA | Data Protection Officer, info@jxtechstudio.com |
| Data protection officer | Data Protection Officer, info@jxtechstudio.com |
| Account on dgp.sdaia.gov.sa | Not registered yet: needs a commercial register, and is required before launch. Without it we cannot submit a notification (BRE-01, DOC-03). |

## What could be exposed
- The `comments` table: names, comment text, dates and consent records. Emails are no longer stored once the release without them is deployed, but backups made before that deploy still contain them until they expire, 7 days after the deploy (`old_backups` in data-map.yaml).
- The `data_subject_requests` and `deletion_log` tables: request types, dates and comment ids.
- Server logs, and audit results held in memory. The nginx logs hold full IP addresses with the audited URLs: 14 days on the server, about 3 to 4 days in the frontend container.
- See [data-map.yaml](data-map.yaml) for the full list.

## Steps
1. **Record the time we became aware.** The 72-hour deadline starts here.
2. **Contain.** Cut off the affected access, or stop the service if needed. Save the logs and a copy of the database before changing anything.
3. **Change what can be changed:** server passwords, SSH keys, Jenkins and GitHub credentials, and any API keys.
4. **Identify** who is affected, how many people, and which data.
5. **Notify SDAIA within 72 hours** through the National Data Governance Platform if the breach harms the data or the people it belongs to (BRE-02). Include:
   - what happened, when, how, and when it was discovered
   - the categories and number of people affected, and the type of data
   - the risks, the actions taken and the future measures
   - whether the affected people were notified
   - our contact details, or those of the data protection officer
6. **Notify affected people without delay** if harm is likely (BRE-03). In plain language: what happened, the risks, what we did, how to reach us, and how they can protect themselves.
7. **Keep copies** of every notification and corrective action (BRE-06).
8. **Review** what went wrong, and record the lessons and follow-up tasks.

## If a vendor reports the breach
Under the Standard Contractual Clauses the vendor must tell us within 24 hours, and we then have 48 hours to notify SDAIA (BRE-05). Hostinger's DPA only promises notice "without undue delay", with no hour limit, and Google's terms say "promptly and without undue delay" (see [transfer-risk.md](transfer-risk.md)). Getting a 24-hour commitment: to_confirm.
