import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Tests can override this value directly. In normal runs the environment is read
# when a connection is opened, after python-dotenv has loaded the local .env file.
DB_PATH: str | Path | None = None


class DailySignalLimitReached(RuntimeError):
    pass


class SignalAlreadyResolved(RuntimeError):
    pass


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def connect() -> sqlite3.Connection:
    db_path = DB_PATH or os.getenv("SIGNAL_DATABASE_PATH", "/data/signal_bot.db")
    if db_path != ":memory:":
        Path(db_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path, timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def init_db() -> None:
    with connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS vip_users (
                telegram_id INTEGER PRIMARY KEY,
                username TEXT,
                full_name TEXT NOT NULL,
                expert_account_id TEXT,
                proof_file_id TEXT,
                proof_type TEXT,
                status TEXT NOT NULL DEFAULT 'new'
                    CHECK(status IN ('new', 'pending', 'approved', 'rejected', 'banned')),
                created_at TEXT NOT NULL,
                submitted_at TEXT,
                reviewed_at TEXT,
                reviewed_by INTEGER,
                vip_invite_created_at TEXT
            );

            CREATE INDEX IF NOT EXISTS idx_vip_users_status
                ON vip_users(status, submitted_at);

            CREATE TABLE IF NOT EXISTS signals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                signal_date TEXT NOT NULL,
                sequence_no INTEGER NOT NULL,
                asset TEXT NOT NULL,
                timeframe_minutes INTEGER NOT NULL
                    CHECK(timeframe_minutes BETWEEN 1 AND 5),
                direction TEXT NOT NULL CHECK(direction IN ('BUY', 'SELL')),
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK(status IN ('pending', 'win', 'lose', 'cancelled')),
                opened_at TEXT NOT NULL,
                closes_at TEXT NOT NULL,
                created_by INTEGER NOT NULL,
                setup_message_id INTEGER,
                signal_message_id INTEGER,
                result_message_id INTEGER,
                proof_file_id TEXT,
                proof_type TEXT,
                resolved_at TEXT,
                created_at TEXT NOT NULL,
                UNIQUE(signal_date, sequence_no)
            );

            CREATE INDEX IF NOT EXISTS idx_signals_date_status
                ON signals(signal_date, status);
            """
        )


def submit_vip_request(
    telegram_id: int,
    username: str | None,
    full_name: str,
    expert_account_id: str,
    proof_file_id: str,
    proof_type: str,
) -> None:
    now = utc_now()
    with connect() as conn:
        conn.execute(
            """
            INSERT INTO vip_users (
                telegram_id, username, full_name, expert_account_id,
                proof_file_id, proof_type, status, created_at, submitted_at
            ) VALUES (?, ?, ?, ?, ?, ?, 'pending', ?, ?)
            ON CONFLICT(telegram_id) DO UPDATE SET
                username = excluded.username,
                full_name = excluded.full_name,
                expert_account_id = excluded.expert_account_id,
                proof_file_id = excluded.proof_file_id,
                proof_type = excluded.proof_type,
                status = 'pending',
                submitted_at = excluded.submitted_at,
                reviewed_at = NULL,
                reviewed_by = NULL,
                vip_invite_created_at = NULL
            """,
            (
                telegram_id,
                username,
                full_name,
                expert_account_id,
                proof_file_id,
                proof_type,
                now,
                now,
            ),
        )


def get_vip_user(telegram_id: int) -> sqlite3.Row | None:
    with connect() as conn:
        return conn.execute(
            "SELECT * FROM vip_users WHERE telegram_id = ?", (telegram_id,)
        ).fetchone()


def set_vip_status(telegram_id: int, status: str, reviewed_by: int) -> bool:
    if status not in {"approved", "rejected", "banned"}:
        raise ValueError("Unsupported VIP status")
    with connect() as conn:
        cursor = conn.execute(
            """
            UPDATE vip_users
            SET status = ?, reviewed_at = ?, reviewed_by = ?
            WHERE telegram_id = ? AND status = 'pending'
            """,
            (status, utc_now(), reviewed_by, telegram_id),
        )
        return cursor.rowcount == 1


def mark_vip_invite_created(telegram_id: int) -> None:
    with connect() as conn:
        conn.execute(
            "UPDATE vip_users SET vip_invite_created_at = ? WHERE telegram_id = ?",
            (utc_now(), telegram_id),
        )


def list_pending_vip_requests(limit: int = 25) -> list[sqlite3.Row]:
    with connect() as conn:
        return list(
            conn.execute(
                """
                SELECT * FROM vip_users
                WHERE status = 'pending'
                ORDER BY submitted_at ASC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        )


def vip_counts() -> dict[str, int]:
    result = {"pending": 0, "approved": 0, "rejected": 0, "banned": 0}
    with connect() as conn:
        rows = conn.execute(
            "SELECT status, COUNT(*) AS count FROM vip_users GROUP BY status"
        ).fetchall()
    for row in rows:
        if row["status"] in result:
            result[row["status"]] = row["count"]
    return result


def count_signals_for_date(signal_date: str) -> int:
    with connect() as conn:
        row = conn.execute(
            """
            SELECT COUNT(*) AS count FROM signals
            WHERE signal_date = ? AND status != 'cancelled'
            """,
            (signal_date,),
        ).fetchone()
        return int(row["count"])


def create_signal(
    *,
    signal_date: str,
    asset: str,
    timeframe_minutes: int,
    direction: str,
    opened_at: str,
    closes_at: str,
    created_by: int,
    daily_limit: int,
    setup_message_id: int | None = None,
) -> int:
    if not 1 <= timeframe_minutes <= 5:
        raise ValueError("Timeframe must be between 1 and 5 minutes")
    if direction not in {"BUY", "SELL"}:
        raise ValueError("Direction must be BUY or SELL")

    conn = connect()
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            """
            SELECT COUNT(*) AS count FROM signals
            WHERE signal_date = ? AND status != 'cancelled'
            """,
            (signal_date,),
        ).fetchone()
        sequence_no = int(row["count"]) + 1
        if sequence_no > daily_limit:
            raise DailySignalLimitReached(
                f"Daily signal limit of {daily_limit} has been reached"
            )
        cursor = conn.execute(
            """
            INSERT INTO signals (
                signal_date, sequence_no, asset, timeframe_minutes, direction,
                status, opened_at, closes_at, created_by, setup_message_id,
                created_at
            ) VALUES (?, ?, ?, ?, ?, 'pending', ?, ?, ?, ?, ?)
            """,
            (
                signal_date,
                sequence_no,
                asset,
                timeframe_minutes,
                direction,
                opened_at,
                closes_at,
                created_by,
                setup_message_id,
                utc_now(),
            ),
        )
        conn.commit()
        return int(cursor.lastrowid)
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_signal(signal_id: int) -> sqlite3.Row | None:
    with connect() as conn:
        return conn.execute(
            "SELECT * FROM signals WHERE id = ?", (signal_id,)
        ).fetchone()


def set_signal_message(signal_id: int, message_id: int) -> None:
    with connect() as conn:
        conn.execute(
            "UPDATE signals SET signal_message_id = ? WHERE id = ?",
            (message_id, signal_id),
        )


def cancel_signal(signal_id: int) -> bool:
    with connect() as conn:
        cursor = conn.execute(
            """
            DELETE FROM signals
            WHERE id = ? AND status = 'pending' AND signal_message_id IS NULL
            """,
            (signal_id,),
        )
        return cursor.rowcount == 1


def resolve_signal(
    signal_id: int,
    result: str,
    proof_file_id: str,
    proof_type: str,
    result_message_id: int,
) -> None:
    if result not in {"win", "lose"}:
        raise ValueError("Result must be win or lose")
    with connect() as conn:
        cursor = conn.execute(
            """
            UPDATE signals
            SET status = ?, proof_file_id = ?, proof_type = ?,
                result_message_id = ?, resolved_at = ?
            WHERE id = ? AND status = 'pending'
            """,
            (
                result,
                proof_file_id,
                proof_type,
                result_message_id,
                utc_now(),
                signal_id,
            ),
        )
        if cursor.rowcount != 1:
            raise SignalAlreadyResolved(f"Signal {signal_id} is not pending")


def list_open_signals(limit: int = 10) -> list[sqlite3.Row]:
    with connect() as conn:
        return list(
            conn.execute(
                """
                SELECT * FROM signals
                WHERE status = 'pending'
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        )


def stats_for_date(signal_date: str) -> dict[str, Any]:
    with connect() as conn:
        row = conn.execute(
            """
            SELECT
                SUM(CASE WHEN status != 'cancelled' THEN 1 ELSE 0 END) AS total,
                SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) AS pending,
                SUM(CASE WHEN status = 'win' THEN 1 ELSE 0 END) AS win,
                SUM(CASE WHEN status = 'lose' THEN 1 ELSE 0 END) AS lose
            FROM signals WHERE signal_date = ?
            """,
            (signal_date,),
        ).fetchone()
    result = {
        "total": int(row["total"] or 0),
        "pending": int(row["pending"] or 0),
        "win": int(row["win"] or 0),
        "lose": int(row["lose"] or 0),
    }
    resolved = result["win"] + result["lose"]
    result["accuracy"] = round(result["win"] * 100 / resolved) if resolved else 0
    return result


def overall_signal_stats() -> dict[str, Any]:
    with connect() as conn:
        row = conn.execute(
            """
            SELECT
                SUM(CASE WHEN status != 'cancelled' THEN 1 ELSE 0 END) AS total,
                SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) AS pending,
                SUM(CASE WHEN status = 'win' THEN 1 ELSE 0 END) AS win,
                SUM(CASE WHEN status = 'lose' THEN 1 ELSE 0 END) AS lose
            FROM signals
            """
        ).fetchone()
    result = {
        "total": int(row["total"] or 0),
        "pending": int(row["pending"] or 0),
        "win": int(row["win"] or 0),
        "lose": int(row["lose"] or 0),
    }
    resolved = result["win"] + result["lose"]
    result["accuracy"] = round(result["win"] * 100 / resolved) if resolved else 0
    return result
