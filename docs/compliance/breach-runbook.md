# Breach Response Runbook

**Status: DRAFT, not approved** · Rules: BRE-01 to BRE-06 · Last updated: 2026-12-16

## Contacts

| Role | Name and contact |
|---|---|
| Incident lead | to_confirm |
| Person who can access the server | to_confirm |
| Person who notifies SDAIA | to_confirm |
| Data protection officer, if any | to_confirm |
| Account on dgp.sdaia.gov.sa | to_confirm. Without it we cannot submit a notification (BRE-01). |

## What could be exposed
- The `comments` table: names, emails and comment text.
- Server logs, and audit results held in memory.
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
Under the Standard Contractual Clauses the vendor must tell us within 24 hours, and we then have 48 hours to notify SDAIA (BRE-05). Whether our contracts include this: to_confirm.
