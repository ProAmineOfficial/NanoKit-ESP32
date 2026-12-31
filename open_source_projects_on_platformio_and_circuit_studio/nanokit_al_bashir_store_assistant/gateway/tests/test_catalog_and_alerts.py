# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""The shop's list: what a customer may see, what the owner is told, and that a list is replaced whole or not at all."""
from __future__ import annotations

import json

import pytest

from al_bashir_gateway import alerts
from al_bashir_gateway.catalog import content_hash, price_minor, price_text

PRIVATE_KEYS = ("qty", "reorder_at", "state", "alerts")


def test_states_and_transitions():
    assert [alerts.stock_state(q, 3) for q in (4, 3, 2, 0)] == ["ok", "low", "low", "empty"]
    assert alerts.transition("ok", "low") == "low"
    assert alerts.transition("low", "low") is None
    assert alerts.transition("low", "empty") == "empty"
    assert alerts.transition("empty", "ok") == "restocked"
    assert alerts.transition("empty", "low") == "still-low"


def test_the_sequence_of_the_brief_gives_low_empty_and_low_again(catalog):
    # CAR-01 starts at 4 with a reorder level of 3:  4 -> 3 -> 2 -> 0 -> 5 -> 3
    made = []
    for delta in (-1, -1, -2, +5, -2):
        made += catalog.adjust("CAR-01", delta)["alerts"]
    kinds = [a["kind"] for a in made]
    assert kinds == ["low", "empty", "restocked", "low"]
    assert [k for k in kinds if k in alerts.OWNER_ALERTS] == ["low", "empty", "low"]
    assert "سيارة حمراء" in made[0]["message"] and "3" in made[0]["message"]   # the owner's notice names the product and what is left
    assert [a["kind"] for a in reversed(catalog.alerts())] == kinds                # and the history keeps them in order


def test_no_notice_while_the_state_stays_the_same(catalog):
    assert catalog.adjust("ROB-04", -1)["alerts"] == []       # 6 -> 5, reorder level 2: still ok
    assert catalog.adjust("PUZ-02", -1)["alerts"] == []       # 2 -> 1: it was low already


def test_a_customer_never_sees_a_quantity(catalog):
    public = catalog.public_items()
    assert len(public) == 4
    for item in public:
        assert not set(item) & set(PRIVATE_KEYS)
    assert [i["available"] for i in public] == [True, True, False, True]          # the quantity became one word
    assert all(key in json.dumps(catalog.owner_rows()) for key in ("qty", "reorder_at"))


def test_quantity_limits_and_unknown_product(catalog):
    with pytest.raises(ValueError):
        catalog.adjust("TRN-03", -1)                           # nothing to sell
    with pytest.raises(KeyError):
        catalog.adjust("NOPE-99", 1)
    assert catalog.owner_rows()[2]["qty"] == 0


def test_a_list_is_replaced_whole_or_not_at_all(catalog, demo_rows):
    before = catalog.owner_rows()
    broken = [dict(demo_rows[0], qty=9), {"sku": "BAD-01"}]    # the second row lacks everything
    with pytest.raises(Exception):
        catalog.replace_all(broken)
    assert catalog.owner_rows() == before                      # the first row was not written either
    assert catalog.rollback() is True                          # only the snapshot of the fixture's own import exists


def test_one_step_back_and_the_same_file_twice(catalog, demo_rows):
    changed = [dict(r) for r in demo_rows]
    changed[0]["qty"] = 40
    first = catalog.replace_all(changed)
    assert first["changed"] is True and catalog.owner_rows()[0]["qty"] == 40
    again = catalog.replace_all(changed)                       # the same list again changes nothing
    assert again == {"changed": False, "alerts": []}
    assert catalog.rollback() is True and catalog.owner_rows()[0]["qty"] == 4
    assert catalog.count() == 4


def test_an_import_gives_one_summary_not_one_notice_per_product(catalog, demo_rows):
    changed = [dict(r, qty=0) for r in demo_rows]
    made = catalog.replace_all(changed)["alerts"]
    assert [a["kind"] for a in made] == ["import-summary"]
    assert "4" in made[0]["message"]


def test_prices_are_kept_exactly():
    assert price_text(price_minor("1500")) == "1500"
    assert price_text(price_minor("19,9")) == "19.90"
    assert price_text(price_minor("0.05")) == "0.05"
    rows = [{"sku": "A", "name_ar": "ا", "name_fr": "a", "name_en": "a", "price": "10", "currency": "DZD", "qty": 1, "reorder_at": 1, "shelf": "A1"}]
    assert content_hash(rows) == content_hash([dict(rows[0], price="10.00")])


def test_age_of_the_list(catalog, wall):
    assert catalog.age_days() == 0
    wall.forward(days=3)
    assert round(catalog.age_days(), 3) == 3
    catalog.adjust("ROB-04", -1)
    assert catalog.age_days() == 0                             # a sale is a sign that the list is in use
