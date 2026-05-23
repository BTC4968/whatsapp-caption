from __future__ import annotations

import sqlite3
import time
import uuid
from dataclasses import dataclass
from pathlib import Path


@dataclass
class TranscriptRow:
    id: int
    session_id: str
    raw_text: str
    polished_text: str | None
    is_final: bool
    created_at: float

    @property
    def display_text(self) -> str:
        return (self.polished_text or self.raw_text).strip()


class TranscriptStore:
    def __init__(self, db_path: Path) -> None:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self._path = db_path
        self._conn = sqlite3.connect(str(db_path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        self._conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                started_at REAL NOT NULL,
                ended_at REAL,
                source TEXT
            );
            CREATE TABLE IF NOT EXISTS transcripts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                text TEXT NOT NULL,
                is_final INTEGER NOT NULL DEFAULT 1,
                created_at REAL NOT NULL,
                FOREIGN KEY (session_id) REFERENCES sessions(id)
            );
            CREATE INDEX IF NOT EXISTS idx_transcripts_session
                ON transcripts(session_id);
            CREATE INDEX IF NOT EXISTS idx_transcripts_created
                ON transcripts(created_at DESC);
            """
        )
        self._migrate_polish_columns()
        self._conn.commit()

    def _migrate_polish_columns(self) -> None:
        cols = {
            row[1]
            for row in self._conn.execute("PRAGMA table_info(transcripts)").fetchall()
        }
        if "raw_text" not in cols:
            self._conn.execute("ALTER TABLE transcripts ADD COLUMN raw_text TEXT")
        if "polished_text" not in cols:
            self._conn.execute("ALTER TABLE transcripts ADD COLUMN polished_text TEXT")
        # Backfill legacy rows that only had `text`.
        self._conn.execute(
            """
            UPDATE transcripts
            SET raw_text = text
            WHERE raw_text IS NULL OR raw_text = ''
            """
        )

    def start_session(self, source: str = "loopback") -> str:
        sid = str(uuid.uuid4())
        now = time.time()
        self._conn.execute(
            "INSERT INTO sessions (id, started_at, source) VALUES (?, ?, ?)",
            (sid, now, source),
        )
        self._conn.commit()
        return sid

    def end_session(self, session_id: str) -> None:
        self._conn.execute(
            "UPDATE sessions SET ended_at = ? WHERE id = ?",
            (time.time(), session_id),
        )
        self._conn.commit()

    def insert_transcript(
        self,
        session_id: str,
        raw_text: str,
        polished_text: str | None = None,
        is_final: bool = True,
    ) -> int:
        display = (polished_text or raw_text).strip()
        cur = self._conn.execute(
            """
            INSERT INTO transcripts (
                session_id, text, raw_text, polished_text, is_final, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                session_id,
                display,
                raw_text.strip(),
                polished_text.strip() if polished_text else None,
                int(is_final),
                time.time(),
            ),
        )
        self._conn.commit()
        return int(cur.lastrowid)

    def update_polished(self, transcript_id: int, polished_text: str) -> None:
        polished_text = polished_text.strip()
        self._conn.execute(
            """
            UPDATE transcripts
            SET polished_text = ?, text = ?
            WHERE id = ?
            """,
            (polished_text, polished_text, transcript_id),
        )
        self._conn.commit()

    def recent(self, limit: int = 50) -> list[TranscriptRow]:
        rows = self._conn.execute(
            """
            SELECT id, session_id,
                   COALESCE(raw_text, text) AS raw_text,
                   polished_text, is_final, created_at
            FROM transcripts
            WHERE is_final = 1
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [
            TranscriptRow(
                id=r["id"],
                session_id=r["session_id"],
                raw_text=r["raw_text"] or "",
                polished_text=r["polished_text"],
                is_final=bool(r["is_final"]),
                created_at=r["created_at"],
            )
            for r in rows
        ]

    def close(self) -> None:
        self._conn.close()
