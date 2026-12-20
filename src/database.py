"""SQLite prediction history (all queries are parameterised)."""
from __future__ import annotations

import csv
import logging
import sqlite3
from contextlib import closing
from pathlib import Path

from .config import DB_PATH

logger = logging.getLogger(__name__)

COLUMNS = ["id", "timestamp", "temperature", "humidity", "moisture", "soil_type", "crop_type",
           "nitrogen", "phosphorus", "potassium", "fertilizer", "model_name", "confidence"]


class HistoryError(Exception):
    """Raised for any database problem, with a user-readable message."""


class HistoryDB:
    def __init__(self, path: Path | str = DB_PATH):
        self.path = Path(path)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        return conn

    def _run(self, sql: str, params: tuple = (), *, fetch: bool = False, many: bool = False):
        try:
            with closing(self._connect()) as conn:
                with conn:  # commits or rolls back
                    cur = conn.execute(sql, params)
                    if fetch:
                        return [dict(r) for r in cur.fetchall()]
                    return cur
        except sqlite3.Error as exc:
            logger.exception("Database error")
            raise HistoryError(f"Database error: {exc}") from exc

    def _init_schema(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise HistoryError(f"Cannot create database folder: {exc}") from exc
        self._run(
            """CREATE TABLE IF NOT EXISTS predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                temperature REAL, humidity REAL, moisture REAL,
                soil_type TEXT, crop_type TEXT,
                nitrogen REAL, phosphorus REAL, potassium REAL,
                fertilizer TEXT NOT NULL, model_name TEXT, confidence REAL)"""
        )

    def add(self, record: dict) -> int:
        cols = COLUMNS[1:]
        sql = f"INSERT INTO predictions ({', '.join(cols)}) VALUES ({', '.join('?' * len(cols))})"
        cur = self._run(sql, tuple(record.get(c) for c in cols))
        return int(cur.lastrowid)

    def list(self, search: str = "", crop: str = "", fertilizer: str = "", limit: int | None = None) -> list[dict]:
        sql, params = "SELECT * FROM predictions WHERE 1=1", []
        if crop:
            sql += " AND crop_type = ?"
            params.append(crop)
        if fertilizer:
            sql += " AND fertilizer = ?"
            params.append(fertilizer)
        if search.strip():
            like = f"%{search.strip()}%"
            sql += (" AND (fertilizer LIKE ? OR crop_type LIKE ? OR soil_type LIKE ? "
                    "OR model_name LIKE ? OR timestamp LIKE ?)")
            params += [like] * 5
        sql += " ORDER BY id DESC"
        if limit:
            sql += " LIMIT ?"
            params.append(int(limit))
        return self._run(sql, tuple(params), fetch=True)

    def get(self, record_id: int) -> dict | None:
        rows = self._run("SELECT * FROM predictions WHERE id = ?", (int(record_id),), fetch=True)
        return rows[0] if rows else None

    def count(self) -> int:
        return int(self._run("SELECT COUNT(*) AS n FROM predictions", fetch=True)[0]["n"])

    def delete(self, record_id: int) -> None:
        self._run("DELETE FROM predictions WHERE id = ?", (int(record_id),))

    def clear(self) -> None:
        self._run("DELETE FROM predictions")

    def distinct(self, column: str) -> list[str]:
        if column not in ("crop_type", "fertilizer"):
            raise ValueError("Unsupported column")
        rows = self._run(f"SELECT DISTINCT {column} AS v FROM predictions ORDER BY v", fetch=True)
        return [r["v"] for r in rows if r["v"]]

    def export_csv(self, path: Path | str, **filters) -> int:
        """Write (filtered) history to CSV; returns the number of rows written."""
        rows = self.list(**filters)
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as handle:
                writer = csv.DictWriter(handle, fieldnames=COLUMNS)
                writer.writeheader()
                writer.writerows(rows)
        except OSError as exc:
            raise HistoryError(f"Could not write CSV file: {exc}") from exc
        return len(rows)
