from pathlib import Path

from app.services import database

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "comments.db"

# COMPLIANCE: CON-03 - every comment records which consent text the visitor agreed to.
# Never change a text in place: add a new version and point CONSENT_VERSION at it.
CONSENT_TEXTS = {
    "comment-publish-v1": {
        "ar": "أوافق على نشر اسمي وتعليقي",
        "en": "I agree to publish my name and comment.",
    },
}
CONSENT_VERSION = "comment-publish-v1"

NAME_MAX_LENGTH = 100
BODY_MAX_LENGTH = 2000


class CommentsStore:
    def __init__(self, db_path: Path = DEFAULT_DB_PATH):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        database.prepare(self.db_path)

    def insert_comment(self, name: str, body: str, *, consent_version: str) -> dict:
        if consent_version not in CONSENT_TEXTS:
            raise ValueError(f"Unknown consent version: {consent_version}")
        created_at = database.now_iso()
        conn = database.connect(self.db_path)
        try:
            with database.transaction(conn):
                cursor = conn.execute(
                    "INSERT INTO comments (name, body, created_at, consent_version, consent_at)"
                    " VALUES (?, ?, ?, ?, ?)",
                    (name, body, created_at, consent_version, created_at),
                )
        finally:
            conn.close()
        return {"id": cursor.lastrowid, "name": name, "body": body, "created_at": created_at}

    def list_comments(self, limit: int = 100) -> list[dict]:
        conn = database.connect(self.db_path)
        try:
            rows = conn.execute(
                # COMPLIANCE: RGT-05 - a hidden comment is not shown while an objection is checked.
                # COMPLIANCE: CON-03 - a comment without recorded consent is never shown.
                "SELECT id, name, body, created_at FROM comments"
                " WHERE hidden = 0 AND consent_version IS NOT NULL"
                " ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        finally:
            conn.close()
        return [dict(row) for row in rows]

    def set_hidden(self, comment_id: int, hidden: bool) -> None:
        conn = database.connect(self.db_path)
        try:
            with database.transaction(conn):
                updated = conn.execute(
                    "UPDATE comments SET hidden = ? WHERE id = ?", (int(hidden), comment_id)
                ).rowcount
        finally:
            conn.close()
        if not updated:
            raise LookupError(f"Comment {comment_id} not found")
