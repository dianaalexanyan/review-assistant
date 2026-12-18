"""Where drafts wait for a decision. Only approved replies can be exported."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from .models import Draft, Review

SCHEMA = """
CREATE TABLE IF NOT EXISTS replies (
    review_id  TEXT PRIMARY KEY,
    review     TEXT NOT NULL,
    topic      TEXT,
    reply      TEXT NOT NULL DEFAULT '',
    reasons    TEXT NOT NULL,
    status     TEXT NOT NULL CHECK (status IN ('waiting', 'approved', 'skipped')),
    decided_by TEXT,
    edited     INTEGER NOT NULL DEFAULT 0
)
"""


class Store:
    def __init__(self, path: str | Path) -> None:
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute(SCHEMA)

    def has(self, review_id: str) -> bool:
        row = self.conn.execute("SELECT 1 FROM replies WHERE review_id = ?", (review_id,))
        return row.fetchone() is not None

    def add(self, review: Review, draft: Draft | None, reasons: list[str]) -> None:
        """Save a draft. With no reasons for a person, it is approved by the rules."""
        automatic = draft is not None and not reasons
        with self.conn:
            self.conn.execute(
                "INSERT INTO replies (review_id, review, topic, reply, reasons, status, decided_by)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    review.id,
                    review.model_dump_json(),
                    draft.topic if draft else None,
                    draft.reply if draft else "",
                    json.dumps(reasons, ensure_ascii=False),
                    "approved" if automatic else "waiting",
                    "rules" if automatic else None,
                ),
            )

    def with_status(self, status: str) -> list[dict]:
        rows = self.conn.execute(
            "SELECT * FROM replies WHERE status = ? ORDER BY rowid", (status,)
        )
        return [
            {
                **dict(row),
                "review": Review.model_validate_json(row["review"]),
                "reasons": json.loads(row["reasons"]),
            }
            for row in rows
        ]

    def approve(self, review_id: str, reply: str, person: str) -> None:
        if not reply.strip():
            raise ValueError("an empty reply can't be approved")
        self._decide(review_id, "approved", person, reply.strip())

    def skip(self, review_id: str, person: str) -> None:
        self._decide(review_id, "skipped", person, None)

    def _decide(self, review_id: str, status: str, person: str, reply: str | None) -> None:
        with self.conn:
            changed = self.conn.execute(
                "UPDATE replies SET status = ?, decided_by = ?,"
                " edited = (? IS NOT NULL AND ? <> reply), reply = coalesce(?, reply)"
                " WHERE review_id = ? AND status = 'waiting'",
                (status, person, reply, reply, reply, review_id),
            ).rowcount
        if not changed:
            raise ValueError(f"{review_id} is not waiting for a decision")
