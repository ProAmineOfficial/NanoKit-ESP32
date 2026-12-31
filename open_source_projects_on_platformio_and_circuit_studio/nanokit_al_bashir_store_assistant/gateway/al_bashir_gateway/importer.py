# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""Reading a stock file (CSV or one Excel sheet) as untrusted data.

The rules are the ones of the demonstration in Web Control: nine columns in a fixed order, at most 200 products and
1 MB, plain values only. A file with a formula, a link, a macro, a control character or a second sheet is refused
as a whole. Nothing from a file is ever executed, and nothing is written until the owner confirmed the preview.
"""
from __future__ import annotations

import io
import re
import secrets
import time
import zipfile
import zlib
from decimal import Decimal, InvalidOperation
from xml.etree import ElementTree

from .catalog import FIELDS, Catalog, content_hash, price_minor, price_text

MAX_BYTES = 1_048_576
MAX_PRODUCTS = 200
MAX_UNPACKED = 4_194_304
MAX_MEMBER = 2_097_152
PENDING_SECONDS = 600

_BAD_TEXT = re.compile(r"^[=+@-]|[\u0000-\u001f\u007f\u202a-\u202e\u2066-\u2069<>]")
_SKU = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$")
_PRICE = re.compile(r"^\d{1,8}([.,]\d{1,2})?$")
_CURRENCY = re.compile(r"^[A-Z]{3}$")
_COUNT = re.compile(r"^\d{1,6}$")
_FORBIDDEN_MEMBER = re.compile(r"vba|macrosheet|activeX|externalLink|embedding|calcChain|\.bin$|connections\.xml", re.I)
_SHEET = re.compile(r"^xl/worksheets/sheet\d+\.xml$", re.I)
_CELL = re.compile(r"^([A-I])([1-9]\d*)$")


class StockFileError(ValueError):
    """A file that is not accepted. `code` is a short name for the reason, `row` the data row when one is at fault."""

    def __init__(self, code: str, row: int | None = None):
        super().__init__(code if row is None else f"{code} (data row {row})")
        self.code, self.row = code, row


def _need(condition: bool, code: str = "not-valid", row: int | None = None) -> None:
    if not condition:
        raise StockFileError(code, row)


# ------------------------------------------------------------------------------------------------------- CSV
def parse_csv(data: bytes) -> list[list[str]]:
    _need(len(data) <= MAX_BYTES, "too-large")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise StockFileError("not-utf8") from None
    text = text.lstrip("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    first = text.split("\n", 1)[0]
    separator = ";" if ";" in first else "\t" if "\t" in first else ","
    rows: list[list[str]] = []
    row: list[str] = []
    cell, quoted, closed = "", False, False
    for ch in text + "\n":
        if quoted:
            if ch == '"':
                quoted, closed = False, True     # a doubled quote reopens the cell below
            else:
                cell += ch
            continue
        if ch == '"' and closed:
            cell += '"'
            quoted, closed = True, False
            continue
        if ch == separator or ch == "\n":
            row.append(cell.strip())
            cell, closed = "", False
            _need(len(row) <= len(FIELDS), "too-many-columns")
            if ch == "\n":
                if any(row):
                    rows.append(row)
                row = []
                _need(len(rows) <= MAX_PRODUCTS + 1, "too-many-rows")
        elif ch == '"' and not cell:
            quoted = True
        else:
            _need(ch != '"' and not closed, "bad-quote")
            cell += ch
    _need(not quoted, "bad-quote")
    return rows


# ------------------------------------------------------------------------------------------------------ XLSX
def _xml(archive: zipfile.ZipFile, name: str) -> ElementTree.Element:
    info = archive.getinfo(name)
    _need(info.file_size <= MAX_MEMBER, "too-large")
    try:
        raw = archive.read(name)
    except (zipfile.BadZipFile, zlib.error, RuntimeError, NotImplementedError):
        raise StockFileError("not-valid") from None
    _need(len(raw) == info.file_size, "not-valid")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise StockFileError("not-valid") from None
    # No document type and no entity: the parser never expands or fetches anything.
    _need(not re.search(r"<!DOCTYPE|<!ENTITY|<\?xml-stylesheet", text, re.I), "not-valid")
    try:
        return ElementTree.fromstring(text)
    except ElementTree.ParseError:
        raise StockFileError("not-valid") from None


def _tags(element: ElementTree.Element, name: str) -> list[ElementTree.Element]:
    return [e for e in element.iter() if e.tag.rsplit("}", 1)[-1] == name]


def _number_text(value: str) -> str:
    """A number cell as the text a person would type: 4.0 is 4, 19.899999999999999 is 19.9."""
    try:
        number = Decimal(value)
    except InvalidOperation:
        raise StockFileError("not-valid") from None
    _need(number.is_finite(), "not-valid")
    if number == number.to_integral_value():
        return str(int(number))
    return format(number.quantize(Decimal("0.01")).normalize(), "f")


def parse_xlsx(data: bytes) -> list[list[str]]:
    _need(22 < len(data) <= MAX_BYTES, "too-large")
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise StockFileError("not-valid") from None
    with archive:
        members = archive.infolist()
        _need(0 < len(members) <= 80, "not-valid")
        names = [m.filename for m in members]
        _need(len(set(names)) == len(names), "not-valid")
        total = 0
        for member in members:
            _need(".." not in member.filename and not _FORBIDDEN_MEMBER.search(member.filename), "not-plain-values")
            _need(member.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED) and not member.flag_bits & 1, "not-valid")
            total += member.file_size
            _need(total <= MAX_UNPACKED and member.file_size <= MAX_MEMBER, "too-large")
        sheets = [n for n in names if _SHEET.match(n)]
        _need(sheets == ["xl/worksheets/sheet1.xml"], "one-sheet-only")
        strings: list[str] = []
        if "xl/sharedStrings.xml" in names:
            strings = ["".join(t.text or "" for t in _tags(si, "t")) for si in _tags(_xml(archive, "xl/sharedStrings.xml"), "si")]
        sheet = _xml(archive, "xl/worksheets/sheet1.xml")
        _need(not _tags(sheet, "f") and not _tags(sheet, "hyperlink") and not _tags(sheet, "mergeCell"), "not-plain-values")
        rows: list[list[str]] = []
        for row in _tags(sheet, "row"):
            out = [""] * len(FIELDS)
            seen: set[int] = set()
            for cell in _tags(row, "c"):
                match = _CELL.match(cell.get("r") or "")
                kind = cell.get("t") or "n"
                _need(bool(match) and kind in ("s", "n", "str", "inlineStr"), "not-plain-values")
                column = ord(match.group(1)) - 65
                _need(column not in seen, "not-valid")
                seen.add(column)
                values = [v for v in cell if v.tag.rsplit("}", 1)[-1] == "v"]
                value = (values[0].text or "") if values else ""
                if kind == "s":
                    _need(value.isdigit() and int(value) < len(strings), "not-valid")
                    out[column] = strings[int(value)]
                elif kind == "inlineStr":
                    out[column] = "".join(t.text or "" for t in _tags(cell, "t"))
                elif kind == "n":
                    out[column] = _number_text(value) if value else ""
                else:
                    out[column] = value
            if any(out):
                rows.append([c.strip() for c in out])
            _need(len(rows) <= MAX_PRODUCTS + 1, "too-many-rows")
        return rows


# -------------------------------------------------------------------------------------------------- validation
def validate(rows: list[list[str]]) -> list[dict]:
    _need(2 <= len(rows) <= MAX_PRODUCTS + 1, "row-count")
    _need("|".join(c.strip().lower() for c in rows[0]) == "|".join(FIELDS), "header")
    seen: set[str] = set()
    products = []
    for number, raw in enumerate(rows[1:], start=1):
        cells = [str(c if c is not None else "").strip() for c in raw]
        _need(len(cells) == len(FIELDS) and all(0 < len(c) <= 80 and not _BAD_TEXT.search(c) for c in cells), "bad-cell", number)
        sku = cells[0]
        _need(bool(_SKU.match(sku)) and sku.upper() not in seen, "bad-sku", number)
        seen.add(sku.upper())
        _need(bool(_PRICE.match(cells[4]) and _CURRENCY.match(cells[5]) and _COUNT.match(cells[6]) and _COUNT.match(cells[7])), "bad-number", number)
        products.append({"sku": sku, "name_ar": cells[1], "name_fr": cells[2], "name_en": cells[3], "price": price_text(price_minor(cells[4])),
                         "currency": cells[5], "qty": int(cells[6]), "reorder_at": int(cells[7]), "shelf": cells[8]})
    return products


def read_stock_file(filename: str, data: bytes) -> list[dict]:
    name = (filename or "").lower()
    _need(name.endswith((".csv", ".xlsx")), "file-type")
    return validate(parse_csv(data) if name.endswith(".csv") else parse_xlsx(data))


class Importer:
    """Preview first, write only on the owner's confirmation. A preview that was not confirmed expires."""

    def __init__(self, catalog: Catalog, clock=time.monotonic):
        self._catalog, self._clock = catalog, clock
        self._pending: dict[str, tuple[float, list[dict]]] = {}

    def preview(self, filename: str, data: bytes) -> dict:
        rows = read_stock_file(filename, data)
        current = {r["sku"]: r for r in self._catalog.owner_rows()}
        new = {r["sku"]: r for r in rows}
        same = lambda a, b: all(str(a[f]) == str(b[f]) for f in FIELDS)  # noqa: E731
        summary = {
            "products": len(rows),
            "added": sorted(s for s in new if s not in current),
            "removed": sorted(s for s in current if s not in new),
            "changed": sorted(s for s in new if s in current and not same(new[s], current[s])),
            "unchanged": sum(1 for s in new if s in current and same(new[s], current[s])),
            "identical": content_hash(rows) == self._catalog.current_hash() and len(rows) == len(current),
            "first": {"name_ar": rows[0]["name_ar"], "qty": rows[0]["qty"]},
        }
        now = self._clock()
        self._pending = {k: v for k, v in self._pending.items() if now - v[0] < PENDING_SECONDS}
        token = secrets.token_urlsafe(16)
        self._pending[token] = (now, rows)
        return {"import_id": token, **summary}

    def commit(self, import_id: str) -> dict:
        entry = self._pending.pop(import_id, None)
        if entry is None or self._clock() - entry[0] >= PENDING_SECONDS:
            raise StockFileError("preview-expired")
        return self._catalog.replace_all(entry[1], reason="import")

    def discard(self, import_id: str) -> None:
        self._pending.pop(import_id, None)
