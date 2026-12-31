# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""When a change of stock deserves a private notice to the owner.

A product is `ok`, `low` (at or below its reorder level) or `empty`. A notice is written when the state changes,
never again while it stays the same: 4 -> 3 -> 2 -> 0 -> 5 -> 3 with a reorder level of 3 gives low, empty, and low
again after the restock. The gateway only tells the owner. It never orders anything.
"""
from __future__ import annotations

OWNER_ALERTS = ("low", "empty")          # these ask the owner to act
INFORMATION = ("restocked", "still-low")  # these only say what happened


def stock_state(qty: int, reorder_at: int) -> str:
    return "empty" if qty <= 0 else "low" if qty <= reorder_at else "ok"


def transition(before: str, after: str) -> str | None:
    """The notice for a change of state, or None when nothing is to be said."""
    if before == after:
        return None
    if after == "empty":
        return "empty"
    if after == "low":
        return "low" if before == "ok" else "still-low"
    return "restocked"
