import sqlite3
from pathlib import Path


class Database:
    """Gerencia o banco de dados SQLite do bot."""

    def __init__(self, db_path: str):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _get_conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        """Cria as tabelas se não existirem."""
        with self._get_conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS config (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS profiles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    chrome_data_path TEXT NOT NULL,
                    profile_dir TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_configured INTEGER DEFAULT 0
                )
            """)
            conn.commit()

    # ── Config helpers ──────────────────────────────────
    def get_config(self, key: str, default: str | None = None) -> str | None:
        with self._get_conn() as conn:
            row = conn.execute(
                "SELECT value FROM config WHERE key = ?", (key,)
            ).fetchone()
            return row["value"] if row else default

    def set_config(self, key: str, value: str):
        with self._get_conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO config (key, value) VALUES (?, ?)",
                (key, value),
            )
            conn.commit()

    # ── Profile helpers ─────────────────────────────────
    def add_profile(self, name: str, chrome_data_path: str, profile_dir: str) -> int:
        with self._get_conn() as conn:
            cursor = conn.execute(
                """INSERT OR REPLACE INTO profiles (name, chrome_data_path, profile_dir)
                   VALUES (?, ?, ?)""",
                (name, chrome_data_path, profile_dir),
            )
            conn.commit()
            return cursor.lastrowid  # type: ignore

    def get_profile(self, name: str) -> dict | None:
        with self._get_conn() as conn:
            row = conn.execute(
                "SELECT * FROM profiles WHERE name = ?", (name,)
            ).fetchone()
            return dict(row) if row else None

    def list_profiles(self) -> list[dict]:
        with self._get_conn() as conn:
            rows = conn.execute("SELECT * FROM profiles ORDER BY created_at DESC").fetchall()
            return [dict(r) for r in rows]

    def mark_profile_configured(self, name: str):
        with self._get_conn() as conn:
            conn.execute(
                "UPDATE profiles SET is_configured = 1 WHERE name = ?", (name,)
            )
            conn.commit()

    def delete_profile(self, name: str):
        with self._get_conn() as conn:
            conn.execute("DELETE FROM profiles WHERE name = ?", (name,))
            conn.commit()
