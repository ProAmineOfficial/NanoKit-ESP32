# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""The owner's sign-in on the shop's computer.

The password is set at the keyboard of that computer (`python -m al_bashir_gateway owner set-password`) and only a
salted PBKDF2 hash of it is kept, in the data folder, outside the repository. A session lasts 15 minutes without
use. Five wrong passwords lock the sign-in for one minute.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import time
from pathlib import Path

ITERATIONS = 600_000
SESSION_SECONDS = 15 * 60
MAX_FAILURES = 5
LOCK_SECONDS = 60
MIN_LENGTH = 10


class Locked(Exception):
    pass


class Refused(Exception):
    pass


class OwnerAuth:
    def __init__(self, record: Path | str, iterations: int = ITERATIONS, clock=time.monotonic):
        self._record, self._iterations, self._clock = Path(record), iterations, clock
        self._sessions: dict[str, float] = {}     # sha256 of the token -> last use
        self._failures, self._locked_at = 0, None

    def has_password(self) -> bool:
        return self._record.is_file()

    def set_password(self, password: str) -> None:
        if len(password) < MIN_LENGTH:
            raise ValueError(f"the owner's password needs at least {MIN_LENGTH} characters")
        salt = secrets.token_bytes(16)
        digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, self._iterations)
        self._record.parent.mkdir(parents=True, exist_ok=True)
        temporary = self._record.with_suffix(".tmp")
        temporary.write_text(json.dumps({"algorithm": "pbkdf2-sha256", "iterations": self._iterations, "salt": salt.hex(), "hash": digest.hex()}), encoding="utf-8")
        try:
            os.chmod(temporary, 0o600)
        except OSError:
            pass                                     # Windows keeps its own access rules
        os.replace(temporary, self._record)
        self._sessions.clear()

    def login(self, password: str) -> str:
        now = self._clock()
        if self._locked_at is not None:
            if now - self._locked_at < LOCK_SECONDS:
                raise Locked()
            self._failures, self._locked_at = 0, None
        try:
            record = json.loads(self._record.read_text(encoding="utf-8"))
            expected = bytes.fromhex(record["hash"])
            digest = hashlib.pbkdf2_hmac("sha256", str(password).encode("utf-8"), bytes.fromhex(record["salt"]), int(record["iterations"]))
        except (OSError, ValueError, KeyError):
            raise Refused() from None
        if not hmac.compare_digest(digest, expected):
            self._failures += 1
            if self._failures >= MAX_FAILURES:
                self._locked_at = now
            raise Refused()
        self._failures = 0
        token = secrets.token_urlsafe(32)
        self._sessions[hashlib.sha256(token.encode()).hexdigest()] = now
        return token

    def check(self, token: str | None) -> bool:
        if not token:
            return False
        key = hashlib.sha256(token.encode()).hexdigest()
        now = self._clock()
        last = self._sessions.get(key)
        if last is None or now - last > SESSION_SECONDS:
            self._sessions.pop(key, None)
            return False
        self._sessions[key] = now
        return True

    def logout(self, token: str | None) -> None:
        if token:
            self._sessions.pop(hashlib.sha256(token.encode()).hexdigest(), None)
