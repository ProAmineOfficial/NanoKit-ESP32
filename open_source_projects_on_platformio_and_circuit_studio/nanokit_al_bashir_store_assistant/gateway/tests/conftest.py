# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""Shared pieces of the gateway tests: a catalog with the demonstration list, clocks that the test moves, a server."""
from __future__ import annotations

import io
import sys
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

GATEWAY = Path(__file__).resolve().parents[1]
PROJECT = GATEWAY.parent
sys.path.insert(0, str(GATEWAY))

from al_bashir_gateway.catalog import Catalog  # noqa: E402
from al_bashir_gateway.dialogue import Dialogue, Resources  # noqa: E402
from al_bashir_gateway.importer import read_stock_file  # noqa: E402

DEMO = PROJECT / "resources" / "reviewed" / "demo_catalog.csv"


class Clock:
    """A clock that only moves when the test says so."""

    def __init__(self, start: float = 1000.0):
        self.now = start

    def __call__(self) -> float:
        return self.now

    def forward(self, seconds: float) -> None:
        self.now += seconds


class WallClock:
    def __init__(self):
        self.now = datetime(2026, 12, 31, 9, 0, tzinfo=timezone.utc)

    def __call__(self) -> datetime:
        return self.now

    def forward(self, **kwargs) -> None:
        self.now += timedelta(**kwargs)


@pytest.fixture(scope="session")
def resources() -> Resources:
    return Resources(PROJECT / "resources")


@pytest.fixture()
def wall() -> WallClock:
    return WallClock()


@pytest.fixture()
def demo_rows() -> list[dict]:
    return read_stock_file(DEMO.name, DEMO.read_bytes())


@pytest.fixture()
def catalog(tmp_path, resources, wall, demo_rows) -> Catalog:
    store = Catalog(tmp_path / "store.sqlite3", notices=resources.owner_notices, clock=wall)
    store.replace_all(demo_rows, reason="test")
    store.clear_alerts()
    yield store
    store.close()


@pytest.fixture()
def clock() -> Clock:
    return Clock()


@pytest.fixture()
def dialogue(catalog, resources, clock) -> Dialogue:
    return Dialogue(catalog, resources, stale_after_days=14, clock=clock)


def csv_bytes(*lines: str, header: bool = True, bom: bool = True) -> bytes:
    head = ["sku,name_ar,name_fr,name_en,price,currency,qty,reorder_at,shelf"] if header else []
    return (("\ufeff" if bom else "") + "\r\n".join(head + list(lines)) + "\r\n").encode("utf-8")


def xlsx_bytes(rows: list[list], extra: dict[str, bytes] | None = None, sheet_extra: str = "", sheets: int = 1, doctype: bool = False) -> bytes:
    """A small workbook written by hand: text cells through shared strings, numbers as numbers, as Excel does."""
    strings: list[str] = []
    body = []
    for r, row in enumerate(rows, start=1):
        cells = []
        for c, value in enumerate(row):
            ref = f"{chr(65 + c)}{r}"
            if isinstance(value, (int, float)):
                cells.append(f'<c r="{ref}"><v>{value}</v></c>')
            else:
                if value not in strings:
                    strings.append(value)
                cells.append(f'<c r="{ref}" t="s"><v>{strings.index(value)}</v></c>')
        body.append(f'<row r="{r}">{"".join(cells)}</row>')
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    escape = lambda t: t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")  # noqa: E731
    sheet = ('<?xml version="1.0" encoding="UTF-8"?>' + ('<!DOCTYPE x [<!ENTITY a "b">]>' if doctype else "") + f'<worksheet {ns}><sheetData>{"".join(body)}</sheetData>{sheet_extra}</worksheet>')
    shared = f'<?xml version="1.0" encoding="UTF-8"?><sst {ns}>{"".join(f"<si><t>{escape(s)}</t></si>" for s in strings)}</sst>'
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
        archive.writestr("xl/workbook.xml", f'<?xml version="1.0"?><workbook {ns}/>')
        archive.writestr("xl/sharedStrings.xml", shared)
        for number in range(1, sheets + 1):
            archive.writestr(f"xl/worksheets/sheet{number}.xml", sheet)
        for name, data in (extra or {}).items():
            archive.writestr(name, data)
    return out.getvalue()
