# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""The shop's list in one SQLite file on the shop's computer.

Two views of the same rows exist and they never mix:
  public_items()  what a customer may hear: name, price, shelf, available or not. No quantity, no reorder level.
  owner_rows()    everything, for the signed-in owner only.
A list is replaced as a whole inside one transaction, the list before it is kept, and one step back is possible.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

from . import alerts

FIELDS = ("sku", "name_ar", "name_fr", "name_en", "price", "currency", "qty", "reorder_at", "shelf")
KEPT_SNAPSHOTS = 5
MAX_QTY = 999_999

_SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
  sku TEXT PRIMARY KEY, name_ar TEXT NOT NULL, name_fr TEXT NOT NULL, name_en TEXT NOT NULL,
  price_minor INTEGER NOT NULL, currency TEXT NOT NULL, qty INTEGER NOT NULL, reorder_at INTEGER NOT NULL, shelf TEXT NOT NULL,
  position INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS snapshots (id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL, reason TEXT NOT NULL, rows_json TEXT NOT NULL, content_hash TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS alerts (id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL, kind TEXT NOT NULL, sku TEXT NOT NULL, message TEXT NOT NULL, acknowledged INTEGER NOT NULL DEFAULT 0);
"""


def price_text(minor: int) -> str:
    """1500.00 is shown as 1500, 19.90 as 19.90."""
    whole, cents = divmod(int(minor), 100)
    return str(whole) if cents == 0 else f"{whole}.{cents:02d}"


def price_minor(text: str) -> int:
    return int((Decimal(str(text).replace(",", ".")) * 100).to_integral_value())


def content_hash(rows: list[dict]) -> str:
    """One fingerprint of a whole list, so that importing the same file twice changes nothing."""
    plain = [[str(row[f]) if f != "price" else price_text(price_minor(row["price"])) for f in FIELDS] for row in rows]
    return hashlib.sha256(json.dumps(plain, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()


class Catalog:
    def __init__(self, path: Path | str, notices: dict[str, str] | None = None, clock=None):
        self._path = str(path)
        self._lock = threading.RLock()
        self._notices = notices or {}
        self._clock = clock or (lambda: datetime.now(timezone.utc))
        self._db = sqlite3.connect(self._path, check_same_thread=False, isolation_level=None)
        self._db.row_factory = sqlite3.Row
        self._db.executescript(_SCHEMA)

    def close(self) -> None:
        self._db.close()

    # ------------------------------------------------------------------------------------------------ reading
    def _rows(self) -> list[dict]:
        out = []
        for r in self._db.execute("SELECT * FROM products ORDER BY position, sku"):
            out.append({"sku": r["sku"], "name_ar": r["name_ar"], "name_fr": r["name_fr"], "name_en": r["name_en"], "price": price_text(r["price_minor"]),
                        "currency": r["currency"], "qty": r["qty"], "reorder_at": r["reorder_at"], "shelf": r["shelf"]})
        return out

    def owner_rows(self) -> list[dict]:
        with self._lock:
            return [dict(row, state=alerts.stock_state(row["qty"], row["reorder_at"])) for row in self._rows()]

    def public_items(self) -> list[dict]:
        """Only what a customer may hear. The quantity becomes one word: available or not."""
        with self._lock:
            return [{"sku": r["sku"], "name_ar": r["name_ar"], "name_fr": r["name_fr"], "name_en": r["name_en"], "price": r["price"],
                     "currency": r["currency"], "shelf": r["shelf"], "available": r["qty"] > 0} for r in self._rows()]

    def count(self) -> int:
        with self._lock:
            return int(self._db.execute("SELECT COUNT(*) FROM products").fetchone()[0])

    def meta(self, key: str) -> str | None:
        with self._lock:
            row = self._db.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
            return row["value"] if row else None

    def updated_at(self) -> datetime | None:
        value = self.meta("updated_at")
        return datetime.fromisoformat(value) if value else None

    def age_days(self) -> float | None:
        updated = self.updated_at()
        return None if updated is None else max(0.0, (self._clock() - updated).total_seconds() / 86400.0)

    def current_hash(self) -> str:
        with self._lock:
            return content_hash(self._rows())

    # ------------------------------------------------------------------------------------------------ writing
    def _touch(self, when: datetime) -> None:
        self._db.execute("INSERT INTO meta(key, value) VALUES('updated_at', ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value", (when.isoformat(),))

    def _notice(self, kind: str, row: dict | None = None, **extra) -> str:
        template = self._notices.get(kind, kind)
        values = {"name": row["name_ar"], "qty": row["qty"], "reorder": row["reorder_at"], "shelf": row["shelf"]} if row else {}
        values.update(extra)
        try:
            return template.format(**values)
        except (KeyError, IndexError):
            return kind

    def _alert(self, kind: str, sku: str, message: str, when: datetime) -> dict:
        cursor = self._db.execute("INSERT INTO alerts(created_at, kind, sku, message) VALUES(?, ?, ?, ?)", (when.isoformat(), kind, sku, message))
        return {"id": cursor.lastrowid, "created_at": when.isoformat(), "kind": kind, "sku": sku, "message": message, "acknowledged": False}

    def _snapshot(self, reason: str, when: datetime) -> None:
        rows = self._rows()
        self._db.execute("INSERT INTO snapshots(created_at, reason, rows_json, content_hash) VALUES(?, ?, ?, ?)",
                         (when.isoformat(), reason, json.dumps(rows, ensure_ascii=False), content_hash(rows)))
        self._db.execute("DELETE FROM snapshots WHERE id NOT IN (SELECT id FROM snapshots ORDER BY id DESC LIMIT ?)", (KEPT_SNAPSHOTS,))

    def _write_rows(self, rows: list[dict]) -> None:
        self._db.execute("DELETE FROM products")
        for position, row in enumerate(rows):
            self._db.execute("INSERT INTO products(sku, name_ar, name_fr, name_en, price_minor, currency, qty, reorder_at, shelf, position) VALUES(?,?,?,?,?,?,?,?,?,?)",
                             (row["sku"], row["name_ar"], row["name_fr"], row["name_en"], price_minor(row["price"]), row["currency"], int(row["qty"]), int(row["reorder_at"]), row["shelf"], position))

    def replace_all(self, rows: list[dict], reason: str = "import") -> dict:
        """Put a whole new list in place, or change nothing at all. The list before it is kept for one step back."""
        with self._lock:
            if content_hash(rows) == content_hash(self._rows()) and self.count() == len(rows):
                return {"changed": False, "alerts": []}
            when = self._clock()
            self._db.execute("BEGIN IMMEDIATE")
            try:
                self._snapshot(reason, when)
                self._write_rows(rows)
                self._touch(when)
                states = [alerts.stock_state(int(r["qty"]), int(r["reorder_at"])) for r in rows]
                made = []
                if "low" in states or "empty" in states:   # one summary, not one notice per product
                    made.append(self._alert("import-summary", "", self._notice("import-summary", low=states.count("low"), empty=states.count("empty")), when))
                self._db.execute("COMMIT")
            except Exception:
                self._db.execute("ROLLBACK")
                raise
            return {"changed": True, "alerts": made}

    def rollback(self) -> bool:
        """Bring back the list that was there before the last replacement. False when there is none."""
        with self._lock:
            last = self._db.execute("SELECT id, rows_json FROM snapshots ORDER BY id DESC LIMIT 1").fetchone()
            if last is None:
                return False
            when = self._clock()
            self._db.execute("BEGIN IMMEDIATE")
            try:
                self._write_rows(json.loads(last["rows_json"]))
                self._db.execute("DELETE FROM snapshots WHERE id = ?", (last["id"],))
                self._touch(when)
                self._db.execute("COMMIT")
            except Exception:
                self._db.execute("ROLLBACK")
                raise
            return True

    def adjust(self, sku: str, delta: int) -> dict:
        """A sale (-1) or a restock (+n) of one product. Returns the row and the notices this change produced."""
        with self._lock:
            row = next((r for r in self._rows() if r["sku"] == sku), None)
            if row is None:
                raise KeyError(sku)
            qty = row["qty"] + int(delta)
            if qty < 0 or qty > MAX_QTY:
                raise ValueError("quantity out of range")
            before = alerts.stock_state(row["qty"], row["reorder_at"])
            after = alerts.stock_state(qty, row["reorder_at"])
            when = self._clock()
            self._db.execute("BEGIN IMMEDIATE")
            try:
                self._db.execute("UPDATE products SET qty = ? WHERE sku = ?", (qty, sku))
                self._touch(when)
                row["qty"] = qty
                kind = alerts.transition(before, after)
                made = [self._alert(kind, sku, self._notice(kind, row), when)] if kind else []
                self._db.execute("COMMIT")
            except Exception:
                self._db.execute("ROLLBACK")
                raise
            return {"row": dict(row, state=after), "alerts": made}

    def add_notice(self, kind: str, message: str) -> dict:
        """A private notice that is not about one product (a warm reading, lasting vibration of the base)."""
        with self._lock:
            return self._alert(kind, "", message, self._clock())

    def alerts(self, limit: int = 50) -> list[dict]:
        with self._lock:
            return [{"id": r["id"], "created_at": r["created_at"], "kind": r["kind"], "sku": r["sku"], "message": r["message"], "acknowledged": bool(r["acknowledged"])}
                    for r in self._db.execute("SELECT * FROM alerts ORDER BY id DESC LIMIT ?", (int(limit),))]

    def acknowledge(self, alert_id: int | None = None) -> int:
        with self._lock:
            if alert_id is None:
                return self._db.execute("UPDATE alerts SET acknowledged = 1 WHERE acknowledged = 0").rowcount
            return self._db.execute("UPDATE alerts SET acknowledged = 1 WHERE id = ?", (int(alert_id),)).rowcount

    def clear_alerts(self) -> int:
        with self._lock:
            return self._db.execute("DELETE FROM alerts").rowcount
