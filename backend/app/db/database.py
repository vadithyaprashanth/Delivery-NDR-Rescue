"""SQLite connection management with WAL mode and foreign key enforcement."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Generator, Optional

from app.config import get_settings

SCHEMA_FILE = Path(__file__).with_name("schema.sql")


def get_db_path(override_path: Optional[Path] = None) -> Path:
    path = override_path or get_settings().resolved_db_path
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def connect(db_path: Optional[Path] = None) -> sqlite3.Connection:
    path = get_db_path(db_path)
    conn = sqlite3.connect(str(path), timeout=15.0, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.execute("PRAGMA busy_timeout = 5000;")
    return conn


@contextmanager
def get_conn(db_path: Optional[Path] = None) -> Generator[sqlite3.Connection, None, None]:
    conn = connect(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Optional[Path] = None) -> None:
    """Apply schema.sql idempotently and seed default brand config."""
    schema_sql = SCHEMA_FILE.read_text(encoding="utf-8")
    with get_conn(db_path) as conn:
        conn.executescript(schema_sql)
        # Seed default D2C brand configs (G2)
        conn.execute(
            """
            INSERT OR IGNORE INTO brand_configs (brand_id, brand_name, tone, allowed_actions, supported_languages)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                "default",
                "Dellivery Partner Brand",
                "friendly_concise",
                '["reattempt","address_update","switch_prepaid","rto_confirm"]',
                '["en","hi","hinglish","ta"]',
            ),
        )
        conn.execute(
            """
            INSERT OR IGNORE INTO brand_configs (brand_id, brand_name, tone, allowed_actions, supported_languages)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                "aura-skincare",
                "Aura Skincare India",
                "empathetic",
                '["reattempt","address_update","switch_prepaid","rto_confirm"]',
                '["en","hi","hinglish","ta"]',
            ),
        )
        conn.execute(
            """
            INSERT OR IGNORE INTO brand_configs (brand_id, brand_name, tone, allowed_actions, supported_languages)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                "urban-kicks",
                "Urban Kicks D2C",
                "friendly_concise",
                '["reattempt","address_update","rto_confirm"]',
                '["en","hinglish","hi"]',
            ),
        )
