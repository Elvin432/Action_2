import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone

from . import config

_SCHEMA = """
CREATE TABLE IF NOT EXISTS setups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol TEXT NOT NULL,
    direction TEXT NOT NULL,
    status TEXT NOT NULL,
    box_top REAL NOT NULL,
    box_bottom REAL NOT NULL,
    structure_high REAL NOT NULL,
    structure_low REAL NOT NULL,
    entry REAL,
    sl REAL,
    tp REAL,
    pattern_end_ts INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(symbol, pattern_end_ts)
);

CREATE TABLE IF NOT EXISTS symbol_state (
    symbol TEXT PRIMARY KEY,
    last_candle_ts INTEGER NOT NULL
);
"""


def _now():
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def connect():
    os.makedirs(os.path.dirname(config.DB_PATH), exist_ok=True)
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with connect() as conn:
        conn.executescript(_SCHEMA)


def get_last_candle_ts(symbol):
    with connect() as conn:
        row = conn.execute(
            "SELECT last_candle_ts FROM symbol_state WHERE symbol = ?", (symbol,)
        ).fetchone()
        return row["last_candle_ts"] if row else None


def set_last_candle_ts(symbol, ts):
    with connect() as conn:
        conn.execute(
            """INSERT INTO symbol_state (symbol, last_candle_ts) VALUES (?, ?)
               ON CONFLICT(symbol) DO UPDATE SET last_candle_ts = excluded.last_candle_ts""",
            (symbol, ts),
        )


def get_open_setups(symbol):
    with connect() as conn:
        rows = conn.execute(
            """SELECT * FROM setups WHERE symbol = ?
               AND status IN ('PENDING', 'ARMED', 'ACTIVE')
               ORDER BY pattern_end_ts ASC""",
            (symbol,),
        ).fetchall()
        return [dict(r) for r in rows]


def pattern_exists(symbol, pattern_end_ts):
    with connect() as conn:
        row = conn.execute(
            "SELECT 1 FROM setups WHERE symbol = ? AND pattern_end_ts = ?",
            (symbol, pattern_end_ts),
        ).fetchone()
        return row is not None


def create_setup(symbol, pattern):
    with connect() as conn:
        cur = conn.execute(
            """INSERT INTO setups
               (symbol, direction, status, box_top, box_bottom, structure_high,
                structure_low, pattern_end_ts, created_at, updated_at)
               VALUES (?, ?, 'PENDING', ?, ?, ?, ?, ?, ?, ?)""",
            (
                symbol,
                pattern["direction"],
                pattern["box_top"],
                pattern["box_bottom"],
                pattern["structure_high"],
                pattern["structure_low"],
                pattern["end_ts"],
                _now(),
                _now(),
            ),
        )
        return cur.lastrowid


def update_setup(setup_id, status, fields):
    fields = dict(fields)
    fields["status"] = status
    fields["updated_at"] = _now()
    columns = ", ".join(f"{k} = ?" for k in fields)
    with connect() as conn:
        conn.execute(
            f"UPDATE setups SET {columns} WHERE id = ?",
            (*fields.values(), setup_id),
        )


def symbol_stats(symbol):
    with connect() as conn:
        rows = conn.execute(
            """SELECT status, COUNT(*) as n FROM setups
               WHERE symbol = ? AND status IN ('TP', 'SL')
               GROUP BY status""",
            (symbol,),
        ).fetchall()
        return {r["status"]: r["n"] for r in rows}


def all_symbols_stats():
    with connect() as conn:
        rows = conn.execute(
            """SELECT symbol, status, COUNT(*) as n FROM setups
               WHERE status IN ('TP', 'SL')
               GROUP BY symbol, status
               ORDER BY symbol"""
        ).fetchall()
        stats = {}
        for r in rows:
            stats.setdefault(r["symbol"], {"TP": 0, "SL": 0})[r["status"]] = r["n"]
        return stats
