# Privacy Requests Runbook

Rules: RGT-01 to RGT-05, CON-05, DIS-04, RET-03, RET-05 · Last updated: 2026-12-24

Requests arrive by email to **info@jxtechstudio.com**. There is no public endpoint: the team handles them with a command-line tool inside the backend container. Exercising rights is free.

## The tool

Run every command on the server, as shown:

```bash
docker exec boostseo-backend python -m app.cli <command>
```

Never add `-u 0`: files written as root would stop the app from writing to the database.

| Command | What it does |
|---|---|
| `register --type TYPE` | Records a request and sets the 30-day deadline. Types: `deletion`, `withdraw_consent`, `objection`, `access`, `correction` |
| `register --type report --comment-id N` | Records a report about comment N, due in 72 hours |
| `list` | Open requests, the closest deadline first, with days and hours left |
| `verify ID --text "..." --date YYYY-MM-DD` | Checks identity and links the request to the comment |
| `hide ID` / `unhide ID` | Hides the comment from the site, or shows it again |
| `delete ID` | Deletes the comment, writes deletion_log and closes the request |
| `export ID` | Prints the comment as JSON, to send to the person |
| `correct ID --name "..." --body "..."` | Changes the name, the text or both, then closes the request. Same rules as a new comment |
| `close ID --outcome OUTCOME` | Closes the request. Outcomes: `deleted`, `hidden`, `unhidden`, `access_provided`, `corrected`, `rejected_unverified`, `no_data`, `not_upheld` |

The database stores no email address or name for a request, only its type, dates, status and the comment id. Keep the email thread in the info mailbox.

## Steps for every request

1. **Register it the day it arrives** (RGT-04):
   `docker exec boostseo-backend python -m app.cli register --type deletion`
2. **Check identity** (RGT-03). Ask the person for the **exact text** of their comment and the **date** they posted it (Saudi time), then:
   `docker exec boostseo-backend python -m app.cli verify 1 --text "the exact text" --date 2026-12-01`
   - No match: ask again. If identity still cannot be shown, close with `rejected_unverified` and tell the person why.
   - Several matches: ask which one, then add `--comment-id N`.
3. **Act** on the request (table below).
4. **Reply by email** within 30 days of receiving it (RGT-02). The deadline can be extended once by 30 days with a reasoned notice to the person. The tool does not record extensions yet: note it in the email thread.
5. **Check** `list` at least weekly.

## By request type

| Type | Action |
|---|---|
| `deletion` | `delete ID` |
| `withdraw_consent` | `delete ID`. Withdrawing consent means deleting the comment (CON-05) |
| `objection` | `hide ID` at once (RGT-05). If the objection is upheld, `delete ID`; if not, `unhide ID`, then `close ID --outcome unhidden` |
| `access` | `export ID`, email the JSON to the person, then `close ID --outcome access_provided` |
| `correction` | `correct ID --body "the new text"` (or `--name`). It refuses empty text, too long text and contact details |

## Reported comments (DIS-04)

Anyone can report a comment to info@jxtechstudio.com, for example because it contains someone's phone number. The reporter is not the author, so there is no identity check and the reporter never receives the comment's data. Reported comments are handled within **72 hours**.

1. Find the comment id. `GET /comments` returns it with each comment.
2. Register and hide it at once:
   `docker exec boostseo-backend python -m app.cli register --type report --comment-id 12`
   `docker exec boostseo-backend python -m app.cli hide 3`
3. Decide within 72 hours:
   - Upheld: `delete 3`. The deletion is logged with the reason `reported_content`.
   - Not upheld: `unhide 3`, then `close 3 --outcome not_upheld`. For an old comment without consent, skip `unhide` (see below).
4. Reply to the reporter by email. Do not send them the comment's data.

## Old comments

Comments posted before the site recorded consent have no proof of it, so the upgrade hid them all and wrote the number in `data_actions_log`. **Decision (Jana, 2026-12-23): they stay hidden.** `GET /comments` never returns them, and `unhide` refuses them. They are kept, not deleted. A commenter can still ask for theirs to be deleted or exported through the usual steps.

## How long records are kept

Closed requests, `deletion_log` and `data_actions_log` are kept for 5 years and then deleted automatically, at start-up and once a day. Open requests are never deleted.

## What deletion covers

`delete` removes the row with SQLite's secure delete and logs it in `deletion_log`: a reference such as `comment:12`, the category, the reason and the time, never the content. The log is kept for 5 years and then deleted automatically.

Backups on the server are **not** changed: a deleted comment stays in older backups until they expire on their own. Backups are made daily and kept for 7 days (Jana, 2026-12-23), so the last copy is gone within 7 days of the deletion (RET-04, SEC-07). Say this when you reply to a deletion request.
