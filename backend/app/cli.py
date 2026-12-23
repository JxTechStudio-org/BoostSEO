"""Command-line tool for privacy requests (COMPLIANCE: RGT-01 to RGT-05).

Run inside the backend container, for example:

    docker exec boostseo-backend python -m app.cli list

See docs/compliance/requests-runbook.md for the full procedure.
"""
import argparse
import sys
from pathlib import Path

from app.services import privacy_requests as pr
from app.services.comments_store import DEFAULT_DB_PATH, CommentsStore


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m app.cli", description=__doc__.splitlines()[0])
    parser.add_argument("--db", type=Path, default=DEFAULT_DB_PATH, help=argparse.SUPPRESS)
    commands = parser.add_subparsers(dest="command", required=True)

    register = commands.add_parser("register", help="record a request received by email")
    register.add_argument("--type", required=True, choices=pr.REQUEST_TYPES)
    register.add_argument("--comment-id", type=int, help="for --type report: the reported comment")

    commands.add_parser("list", help="open requests and their deadlines")

    verify = commands.add_parser("verify", help="check identity by the comment's text and date")
    verify.add_argument("request_id", type=int)
    verify.add_argument("--text", required=True, help="the exact comment text the person sent")
    verify.add_argument("--date", required=True, help="the comment date, YYYY-MM-DD (Saudi time)")
    verify.add_argument("--comment-id", type=int, help="choose when several comments match")

    for name, text in (
        ("hide", "hide the comment while an objection or report is checked"),
        ("unhide", "show the comment again"),
        ("delete", "delete the comment, log it and close the request"),
        ("export", "print the comment as JSON for the person"),
    ):
        command = commands.add_parser(name, help=text)
        command.add_argument("request_id", type=int)

    correct = commands.add_parser("correct", help="change the comment of a correction request")
    correct.add_argument("request_id", type=int)
    correct.add_argument("--name", help="the corrected name")
    correct.add_argument("--body", help="the corrected comment text")

    close = commands.add_parser("close", help="close a request with its outcome")
    close.add_argument("request_id", type=int)
    close.add_argument("--outcome", required=True, choices=pr.OUTCOMES)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    db = args.db
    CommentsStore(db)       # creates or upgrades the tables if needed
    try:
        if args.command == "register":
            request_id = pr.register(db, args.type, comment_id=args.comment_id)
            if args.type == "report":
                print(f"Report {request_id} recorded. Decide within {pr.REPORT_HOURS} hours;"
                      f" hide the comment now with: hide {request_id}")
            else:
                print(f"Request {request_id} recorded. Reply within {pr.RESPONSE_DAYS} days.")
        elif args.command == "list":
            requests = pr.list_open(db)
            if not requests:
                print("No open requests.")
            for r in requests:
                linked = r["verified_at"] or r["type"] == "report"
                state = f"comment {r['comment_id']}" if linked else "not verified"
                print(f"#{r['id']}  {r['type']:<16} due {r['due_at'][:16]} UTC"
                      f"  ({r['days_left']} days, {r['hours_left']} hours left)  {state}")
        elif args.command == "verify":
            comment_id = pr.verify(
                db, args.request_id, text=args.text, date=args.date, comment_id=args.comment_id
            )
            print(f"Verified: request {args.request_id} is about comment {comment_id}.")
        elif args.command == "hide":
            pr.hide(db, args.request_id)
            print("Comment hidden.")
        elif args.command == "unhide":
            pr.unhide(db, args.request_id)
            print("Comment visible again.")
        elif args.command == "delete":
            pr.delete(db, args.request_id)
            print("Comment deleted, logged and request closed.")
        elif args.command == "export":
            print(pr.export(db, args.request_id))
        elif args.command == "correct":
            pr.correct(db, args.request_id, name=args.name, body=args.body)
            print("Comment corrected and request closed.")
        elif args.command == "close":
            pr.close(db, args.request_id, args.outcome)
            print(f"Request {args.request_id} closed: {args.outcome}.")
    except pr.RequestError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
