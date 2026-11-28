from contextlib import contextmanager
from datetime import datetime, timezone
import json
from pathlib import Path
from uuid import uuid4

from sqlalchemy import create_engine, event

SCHEMA = """
CREATE TABLE IF NOT EXISTS transactions (
    id TEXT PRIMARY KEY, state TEXT NOT NULL, locale TEXT NOT NULL,
    mode TEXT NOT NULL, created_at TEXT NOT NULL, confirmed_at TEXT,
    current_revision INTEGER NOT NULL DEFAULT 0, confirmed_revision INTEGER,
    replaces_id TEXT REFERENCES transactions(id), payload TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS revisions (
    transaction_id TEXT NOT NULL REFERENCES transactions(id) ON DELETE CASCADE,
    number INTEGER NOT NULL, created_at TEXT NOT NULL, payload TEXT NOT NULL,
    PRIMARY KEY (transaction_id, number)
);
CREATE TABLE IF NOT EXISTS confirmation_events (
    transaction_id TEXT PRIMARY KEY REFERENCES transactions(id) ON DELETE CASCADE,
    revision INTEGER NOT NULL, source TEXT NOT NULL, created_at TEXT NOT NULL,
    FOREIGN KEY (transaction_id, revision) REFERENCES revisions(transaction_id, number)
);
CREATE TABLE IF NOT EXISTS speech_turns (
    id TEXT PRIMARY KEY, transaction_id TEXT NOT NULL REFERENCES transactions(id) ON DELETE CASCADE,
    revision INTEGER NOT NULL, created_at TEXT NOT NULL, agreement TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS tx_history ON transactions(state, mode, confirmed_at);
CREATE UNIQUE INDEX IF NOT EXISTS one_replacement
ON transactions(replaces_id) WHERE state = 'CONFIRMED' AND replaces_id IS NOT NULL;
CREATE TRIGGER IF NOT EXISTS confirmed_transaction_immutable
BEFORE UPDATE ON transactions WHEN OLD.state = 'CONFIRMED'
BEGIN SELECT RAISE(ABORT, 'Confirmed transaction is immutable'); END;
CREATE TRIGGER IF NOT EXISTS confirmed_revision_immutable
BEFORE UPDATE ON revisions
WHEN (SELECT state FROM transactions WHERE id = OLD.transaction_id) = 'CONFIRMED'
BEGIN SELECT RAISE(ABORT, 'Confirmed revision is immutable'); END;
CREATE TRIGGER IF NOT EXISTS confirmation_immutable BEFORE UPDATE ON confirmation_events
BEGIN SELECT RAISE(ABORT, 'Confirmation is immutable'); END;
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def identifier() -> str:
    return uuid4().hex


def json_text(data) -> str:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"))


class Problem(Exception):
    def __init__(self, status: int, code: str, message: str, recovery: str = ""):
        self.status = status
        self.body = {"code": code, "message": message, "recovery": recovery}


class Store:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.engine = create_engine("sqlite:///" + path.as_posix())

        @event.listens_for(self.engine, "connect")
        def configure(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")
            connection.execute("PRAGMA busy_timeout=5000")

        connection = self.engine.raw_connection()
        try:
            connection.execute("PRAGMA journal_mode=WAL")
            connection.executescript(SCHEMA)
            connection.commit()
        finally:
            connection.close()

    @contextmanager
    def transaction(self, *, write: bool = True):
        connection = self.engine.raw_connection()
        try:
            connection.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield connection
            connection.commit()
        except BaseException:
            connection.rollback()
            raise
        finally:
            connection.close()

    @staticmethod
    def get(connection, ident: str) -> dict:
        row = connection.execute(
            "SELECT payload FROM transactions WHERE id = ?", (ident,)
        ).fetchone()
        if not row:
            raise Problem(404, "NOT_FOUND", "Transaction not found.", "Start a new transaction.")
        return json.loads(row[0])

    @staticmethod
    def save(connection, tx: dict):
        connection.execute(
            """UPDATE transactions SET payload=?, state=?, confirmed_at=?,
            current_revision=?, confirmed_revision=? WHERE id=?""",
            (json_text(tx), tx["state"], tx.get("confirmed_at"), tx["revision"], tx.get("confirmed_revision"), tx["id"]),
        )

    @staticmethod
    def insert(connection, tx: dict):
        connection.execute(
            "INSERT INTO transactions (id,state,locale,mode,created_at,replaces_id,payload) VALUES (?,?,?,?,?,?,?)",
            (tx["id"], tx["state"], tx["locale"], tx["mode"], tx["created_at"], tx.get("replaces_id"), json_text(tx)),
        )

    @staticmethod
    def revision(connection, tx: dict, revision: dict):
        connection.execute(
            "INSERT INTO revisions VALUES (?,?,?,?)",
            (tx["id"], tx["revision"], revision["created_at"], json_text(revision)),
        )

    @staticmethod
    def revisions(connection, ident: str) -> list[dict]:
        return [json.loads(row[0]) for row in connection.execute(
            "SELECT payload FROM revisions WHERE transaction_id=? ORDER BY number", (ident,)
        )]

    @staticmethod
    def setting(connection, key: str, fallback: bool = False) -> bool:
        row = connection.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return bool(json.loads(row[0])) if row else fallback

