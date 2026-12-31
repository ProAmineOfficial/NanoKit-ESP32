# © 2026 Pro_Amine LLC (https://proamine.tech/) · Created & Developed by Amine Saoud ibn al-Bashir
# SPDX-License-Identifier: AGPL-3.0-only
"""A stock file is untrusted data: what is accepted, what is refused whole, and that nothing is written before the owner agreed."""
from __future__ import annotations

import pytest
from conftest import DEMO, Clock, csv_bytes, xlsx_bytes

from al_bashir_gateway.importer import Importer, StockFileError, parse_csv, read_stock_file

GOOD = "CAR-01,سيارة حمراء,Voiture rouge,Red car,1500,DZD,4,3,A1"
HEADER = ["sku", "name_ar", "name_fr", "name_en", "price", "currency", "qty", "reorder_at", "shelf"]
SHEET = [HEADER, ["CAR-01", "سيارة حمراء", "Voiture rouge", "Red car", 1500, "DZD", 4, 3, "A1"], ["PUZ-02", "لعبة تركيب", "Jeu de construction", "Building set", 1800.5, "DZD", 2, 2, "B2"]]


def refused(filename: str, data: bytes) -> str:
    with pytest.raises(StockFileError) as error:
        read_stock_file(filename, data)
    return error.value.code


def test_the_demonstration_file_is_accepted():
    rows = read_stock_file(DEMO.name, DEMO.read_bytes())
    assert [r["sku"] for r in rows] == ["CAR-01", "PUZ-02", "TRN-03", "ROB-04"]
    assert rows[0] == {"sku": "CAR-01", "name_ar": "سيارة حمراء", "name_fr": "Voiture rouge", "name_en": "Red car", "price": "1500", "currency": "DZD", "qty": 4, "reorder_at": 3, "shelf": "A1"}


@pytest.mark.parametrize("separator", [";", "\t"])
def test_excel_separators_and_quotes(separator):
    line = separator.join(["CAR-01", '"سيارة ""حمراء"""', '"Voiture, rouge"' if separator != "," else "Voiture", "Red car", "1500,50" if separator != "," else "1500", "DZD", "4", "3", "A1"])
    data = ("\ufeff" + separator.join(HEADER) + "\r\n" + line + "\r\n").encode("utf-8")
    row = read_stock_file("stock.csv", data)[0]
    assert row["name_ar"] == 'سيارة "حمراء"' and row["name_fr"] == "Voiture, rouge" and row["price"] == "1500.50"


@pytest.mark.parametrize("cell", ["=1+1", "+33", "@SUM(A1)", "-2", "<script>alert(1)</script>", "a\u202eb", "a\u0007b", "x" * 81])
def test_a_dangerous_or_oversized_cell_refuses_the_whole_file(cell):
    assert refused("stock.csv", csv_bytes(GOOD, f"BAD-02,{cell},Nom,Name,10,DZD,1,1,B1")) == "bad-cell"


def test_other_refusals():
    assert refused("stock.csv", csv_bytes(GOOD, GOOD.replace("CAR-01", "car-01"))) == "bad-sku"            # the same code twice
    assert refused("stock.csv", csv_bytes(GOOD.replace("1500", "15x"))) == "bad-number"
    assert refused("stock.csv", csv_bytes(GOOD.replace("DZD", "dinar"))) == "bad-number"
    assert refused("stock.csv", csv_bytes(GOOD.replace(",4,3,", ",-4,3,"))) == "bad-cell"                  # a leading minus is refused as a cell
    assert refused("stock.csv", csv_bytes(GOOD.replace("A1", ""))) == "bad-cell"                           # an empty cell
    assert refused("stock.csv", csv_bytes()) == "row-count"                                                # a header and nothing else
    assert refused("stock.csv", ("name_ar,sku,name_fr,name_en,price,currency,qty,reorder_at,shelf\r\n" + GOOD).encode()) == "header"
    assert refused("stock.csv", csv_bytes(*[GOOD.replace("CAR-01", f"C-{i}") for i in range(201)])) == "too-many-rows"
    assert refused("stock.csv", b"\xff\xfe" + GOOD.encode("utf-16-le")) == "not-utf8"
    assert refused("stock.csv", b"a" * 1_048_577) == "too-large"
    assert refused("stock.txt", csv_bytes(GOOD)) == "file-type"
    assert refused("stock.csv", csv_bytes(GOOD + ",extra")) == "too-many-columns"
    assert refused("stock.csv", csv_bytes('CAR-01,"open,Nom,Name,10,DZD,1,1,B1')) == "bad-quote"


def test_two_hundred_products_are_accepted():
    assert len(read_stock_file("stock.csv", csv_bytes(*[GOOD.replace("CAR-01", f"C-{i}") for i in range(200)]))) == 200


def test_csv_parser_keeps_cells_apart():
    assert parse_csv(b'a,"b ""c"" d",e\n') == [["a", 'b "c" d', "e"]]


# ------------------------------------------------------------------------------------------------------- Excel
def test_a_plain_workbook_is_read_like_the_csv():
    rows = read_stock_file("stock.xlsx", xlsx_bytes(SHEET))
    assert rows[0]["price"] == "1500" and rows[0]["qty"] == 4 and rows[1]["price"] == "1800.50" and rows[1]["name_ar"] == "لعبة تركيب"


def test_a_workbook_with_anything_but_plain_values_is_refused():
    assert refused("stock.xlsx", xlsx_bytes(SHEET, sheet_extra='<hyperlinks><hyperlink ref="A1"/></hyperlinks>')) == "not-plain-values"
    assert refused("stock.xlsx", xlsx_bytes(SHEET, sheet_extra='<mergeCells><mergeCell ref="A1:B1"/></mergeCells>')) == "not-plain-values"
    assert refused("stock.xlsx", xlsx_bytes(SHEET, extra={"xl/vbaProject.bin": b"macro"})) == "not-plain-values"
    assert refused("stock.xlsx", xlsx_bytes(SHEET, extra={"xl/externalLinks/externalLink1.xml": b"<x/>"})) == "not-plain-values"
    assert refused("stock.xlsx", xlsx_bytes(SHEET, sheets=2)) == "one-sheet-only"
    assert refused("stock.xlsx", xlsx_bytes(SHEET, doctype=True)) == "not-valid"                           # no entity is ever expanded
    assert refused("stock.xlsx", b"PK\x03\x04 not a workbook at all, only its first bytes") == "not-valid"
    with_formula = xlsx_bytes([HEADER, ["CAR-01", "ا", "a", "a", 1, "DZD", 1, 1, "A1"]], sheet_extra="<f>1+1</f>")
    assert refused("stock.xlsx", with_formula) == "not-plain-values"


def test_a_workbook_that_unpacks_too_large_is_refused():
    assert refused("stock.xlsx", xlsx_bytes(SHEET, extra={"xl/media/big.xml": b"0" * 2_500_000})) == "too-large"


def test_a_workbook_written_by_a_spreadsheet_library_is_accepted(tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    book = openpyxl.Workbook()
    for row in SHEET:
        book.active.append(row)
    path = tmp_path / "stock.xlsx"
    book.save(path)
    rows = read_stock_file(path.name, path.read_bytes())
    assert [r["sku"] for r in rows] == ["CAR-01", "PUZ-02"] and rows[1]["price"] == "1800.50"


# ---------------------------------------------------------------------------------------- preview, then commit
def test_nothing_is_written_before_the_owner_confirms(catalog):
    importer = Importer(catalog)
    before = catalog.owner_rows()
    preview = importer.preview("stock.csv", csv_bytes(GOOD.replace(",4,3,", ",9,3,"), "NEW-05,كرة,Ballon,Ball,500,DZD,7,2,E1"))
    assert catalog.owner_rows() == before
    assert preview["added"] == ["NEW-05"] and preview["changed"] == ["CAR-01"] and preview["removed"] == ["PUZ-02", "ROB-04", "TRN-03"]
    assert importer.commit(preview["import_id"])["changed"] is True
    assert [r["sku"] for r in catalog.owner_rows()] == ["CAR-01", "NEW-05"]
    with pytest.raises(StockFileError):
        importer.commit(preview["import_id"])                    # one confirmation, one write
    assert catalog.rollback() and len(catalog.owner_rows()) == 4


def test_the_same_file_again_is_recognised(catalog):
    importer = Importer(catalog)
    preview = importer.preview(DEMO.name, DEMO.read_bytes())
    assert preview["identical"] is True and preview["unchanged"] == 4
    assert importer.commit(preview["import_id"]) == {"changed": False, "alerts": []}
    assert catalog.alerts() == []


def test_a_preview_expires_and_a_refused_file_changes_nothing(catalog):
    clock = Clock()
    importer = Importer(catalog, clock=clock)
    preview = importer.preview("stock.csv", csv_bytes(GOOD))
    clock.forward(601)
    with pytest.raises(StockFileError):
        importer.commit(preview["import_id"])
    with pytest.raises(StockFileError):
        importer.preview("stock.csv", csv_bytes(GOOD, "BAD-02,=cmd,Nom,Name,10,DZD,1,1,B1"))
    assert len(catalog.owner_rows()) == 4
