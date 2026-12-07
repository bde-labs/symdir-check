"""Tests for symdir_check. Every file is built in memory from invented symbols."""
import io
import json
import unittest
from typing import Dict, List, Optional, Tuple

from symdir_check.checks import check_files
from symdir_check.cli import FOOTER, USAGE, main
from symdir_check.load import MAX_BYTES, InputError

ML_HEADER = ("Symbol|Security Name|Market Category|Test Issue|Financial Status|"
             "Round Lot Size|ETF|NextShares")
OL_HEADER = ("ACT Symbol|Security Name|Exchange|CQS Symbol|ETF|Round Lot Size|"
             "Test Issue|NASDAQ Symbol")
NT_HEADER = ("Nasdaq Traded|Symbol|Security Name|Listing Exchange|Market Category|ETF|"
             "Round Lot Size|Test Issue|Financial Status|CQS Symbol|NASDAQ Symbol|"
             "NextShares")

# Symbol, Security Name, Market Category, Test Issue, Financial Status, Round Lot Size,
# ETF, NextShares
ML_ROWS = [
    ("QZAA", "Qzaa Widgets Inc. Common Stock", "Q", "N", "N", "100", "N", "N"),
    ("QZAB", "Qzab Pumps Corp. Class A Common Stock", "G", "N", "N", "100", "N", "N"),
    ("QZAC", "Qzac Growth ETF", "G", "N", "N", "100", "Y", "N"),
    ("QZAD", "Qzad Labs Inc. Common Stock", "S", "N", "D", "100", "N", "N"),
    ("QZAE", "Qzae Holdings Ltd. Ordinary Shares", "S", "N", "E", "40", "N", "N"),
    ("QZAF", "Qzaf Bancorp Common Stock", "Q", "N", "N", "100", "N", "N"),
    ("QZAG", "Qzag Rail Inc. Common Stock", "Q", "N", "H", "10", "N", "N"),
    ("QZAH", "Qzah Income ETF", "G", "N", "N", "100", "Y", "N"),
    ("QZAI", "Qzai Foods Inc. Common Stock", "S", "N", "N", "100", "N", "N"),
    ("QZAJ.W", "Qzaj Acquisition Corp. Warrant", "S", "N", "N", "100", "N", "N"),
]
# ACT Symbol, Security Name, Exchange, CQS Symbol, ETF, Round Lot Size, Test Issue,
# NASDAQ Symbol
OL_ROWS = [
    ("QZB", "Qzb Realty Corp. Common Stock", "N", "QZB", "N", "100", "N", "QZB"),
    ("QZB$D", "Qzb Realty Corp. 6.5% Series D Preferred Stock", "N", "QZBpD", "N",
     "100", "N", "QZB-D"),
    ("QZC.U", "Qzc Capital Corp. Units", "N", "QZC.U", "N", "100", "N", "QZC="),
    ("QZC.W", "Qzc Capital Corp. Warrants", "N", "QZC.WS", "N", "100", "N", "QZC+"),
    ("QZD.R", "Qzd Partners Rights", "A", "QZDr", "N", "100", "N", "QZD^"),
    ("QZE.A", "Qze Mutual Corp. Class A Common Stock", "N", "QZE.A", "N", "100",
     "N", "QZE.A"),
    ("QZF", "Qzf Short Bond ETF", "P", "QZF", "Y", "100", "N", "QZF"),
    ("QZG", "Qzg Equal Weight ETF", "Z", "QZG", "Y", "100", "N", "QZG"),
    ("QZH", "Qzh Steel Inc. Common Stock", "V", "QZH", "N", "40", "N", "QZH"),
    ("QZI.A", "Qzi Insurance Co. Class A", "N", "QZI.A", "N", "1", "N", "QZI.A"),
]
STAMP = "File Creation Time: 1204202603:02"


def ml_cells(row: Tuple[str, ...]) -> List[str]:
    return list(row)


def nt_from_ml(row: Tuple[str, ...]) -> List[str]:
    sym, name, cat, test, status, lot, etf, nxt = row
    return ["Y", sym, name, "Q", cat, etf, lot, test, status, "", sym, nxt]


def nt_from_ol(row: Tuple[str, ...]) -> List[str]:
    act, name, exch, cqs, etf, lot, test, nasdaq = row
    return ["Y", act, name, exch, " ", etf, lot, test, "", cqs, nasdaq, "N"]


def build(header: str, rows: List[List[str]], trailer_fields: Optional[int] = None,
          newline: str = "\r\n", trailer: Optional[str] = STAMP) -> bytes:
    width = header.count("|") + 1
    lines = [header] + ["|".join(cells) for cells in rows]
    if trailer is not None:
        count = width if trailer_fields is None else trailer_fields
        lines.append(trailer + "|" * (count - 1))
    return (newline.join(lines) + newline).encode("utf-8")


def ml_file(rows: Optional[List[List[str]]] = None, **kw) -> Tuple[str, bytes]:
    rows = [ml_cells(r) for r in ML_ROWS] if rows is None else rows
    return ("nasdaqlisted.txt", build(ML_HEADER, rows, **kw))


def ol_file(rows: Optional[List[List[str]]] = None, **kw) -> Tuple[str, bytes]:
    rows = [list(r) for r in OL_ROWS] if rows is None else rows
    kw.setdefault("trailer_fields", 7)
    return ("otherlisted.txt", build(OL_HEADER, rows, **kw))


def nt_rows() -> List[List[str]]:
    rows = [nt_from_ml(r) for r in ML_ROWS] + [nt_from_ol(r) for r in OL_ROWS]
    return sorted(rows, key=lambda cells: cells[1])


def nt_file(rows: Optional[List[List[str]]] = None, **kw) -> Tuple[str, bytes]:
    rows = nt_rows() if rows is None else rows
    kw.setdefault("trailer_fields", 6)
    return ("nasdaqtraded.txt", build(NT_HEADER, rows, **kw))


def run(files: List[Tuple[str, bytes]]) -> List[Tuple[str, str, str, str, str]]:
    report = check_files(files)
    return [(f.file, f.line, f.check_id, f.severity, f.message) for f in report.findings]


def ids(files: List[Tuple[str, bytes]], skip_info: bool = True) -> List[Tuple[str, str, str]]:
    return [(f, line, c) for f, line, c, s, _ in run(files)
            if not (skip_info and s == "info")]


def find(files: List[Tuple[str, bytes]], check: str) -> List[Tuple[str, str, str, str, str]]:
    return [f for f in run(files) if f[2] == check]


CLEAN_TRIO = [
    ("nasdaqlisted.txt", "-", "line-endings", "info", "CRLF line endings; ends with a newline"),
    ("nasdaqlisted.txt", "-", "kind", "info", "nasdaqlisted layout, 8 columns"),
    ("nasdaqlisted.txt", "12", "created", "info", "File Creation Time 2026-12-04 03:02"),
    ("nasdaqlisted.txt", "-", "round-lot-mix", "info",
     "round lot sizes: 100 on 8 rows, 10 on 1 row, 40 on 1 row"),
    ("nasdaqlisted.txt", "-", "test-issue", "info",
     "0 of 10 rows are test issues (Test Issue = Y)"),
    ("otherlisted.txt", "-", "line-endings", "info", "CRLF line endings; ends with a newline"),
    ("otherlisted.txt", "-", "kind", "info", "otherlisted layout, 8 columns"),
    ("otherlisted.txt", "12", "created", "info", "File Creation Time 2026-12-04 03:02"),
    ("otherlisted.txt", "12", "trailer-short", "info",
     "the trailer has 7 fields and the header 8; a reader must not require a full-width"
     " last row"),
    ("otherlisted.txt", "-", "round-lot-mix", "info",
     "round lot sizes: 100 on 8 rows, 1 on 1 row, 40 on 1 row"),
    ("otherlisted.txt", "-", "test-issue", "info",
     "0 of 10 rows are test issues (Test Issue = Y)"),
    ("otherlisted.txt", "-", "symbol-spellings", "info",
     "ACT, CQS and NASDAQ symbols are equal on 6 of 10 rows; ACT differs from NASDAQ on 4"
     " and from upper-cased CQS on 3; 2 CQS symbols have lower-case letters, so never"
     " case-fold them"),
    ("nasdaqtraded.txt", "-", "line-endings", "info", "CRLF line endings; ends with a newline"),
    ("nasdaqtraded.txt", "-", "kind", "info", "nasdaqtraded layout, 12 columns"),
    ("nasdaqtraded.txt", "22", "created", "info", "File Creation Time 2026-12-04 03:02"),
    ("nasdaqtraded.txt", "22", "trailer-short", "info",
     "the trailer has 6 fields and the header 12; a reader must not require a full-width"
     " last row"),
    ("nasdaqtraded.txt", "-", "round-lot-mix", "info",
     "round lot sizes: 100 on 16 rows, 40 on 2 rows, 1 on 1 row, 10 on 1 row"),
    ("nasdaqtraded.txt", "-", "test-issue", "info",
     "0 of 20 rows are test issues (Test Issue = Y)"),
    ("nasdaqtraded.txt", "-", "cross", "info", "20 rows matched, 180 fields compared (nine per row)"),
]


class LayoutTests(unittest.TestCase):
    def test_clean_three_files_only_info(self) -> None:
        self.assertEqual(run([ml_file(), ol_file(), nt_file()]), CLEAN_TRIO)

    def test_lf_and_mixed_line_endings(self) -> None:
        name, data = ml_file(newline="\n")
        self.assertEqual(find([(name, data)], "line-endings"),
                         [(name, "-", "line-endings", "info",
                           "LF line endings; ends with a newline")])
        mixed = data.replace(b"\n", b"\r\n", 1).rstrip(b"\n")
        self.assertEqual(find([(name, mixed)], "line-endings"),
                         [(name, "-", "line-endings", "warning",
                           "mixed line endings: 1 CRLF and 10 LF; no newline after the"
                           " last row")])

    def test_unknown_header_stops(self) -> None:
        name, data = ml_file()
        renamed = data.replace(b"Round Lot Size", b"Round Lot", 1)
        self.assertEqual(run([(name, renamed)]), [
            (name, "-", "line-endings", "info", "CRLF line endings; ends with a newline"),
            (name, "1", "layout", "error",
             "header \"Symbol|Security Name|Market Category|Tes\" matches none of the"
             " nasdaqlisted, otherlisted and nasdaqtraded layouts"),
            (name, "-", "cross", "info",
             "cross check not run: it needs exactly one nasdaqlisted, one otherlisted and"
             " one nasdaqtraded file"),
        ])
        repeated = data.replace(b"NextShares", b"ETF", 1)
        self.assertEqual(ids([(name, repeated)]), [(name, "1", "layout")])
        bom = b"\xef\xbb\xbf" + data
        self.assertEqual(ids([(name, bom)]), [(name, "1", "layout")])

    def test_columns_in_other_order_read_by_name(self) -> None:
        header = ("Symbol|ETF|Security Name|Market Category|Test Issue|Financial Status|"
                  "Round Lot Size|NextShares")
        rows = [[r[0], r[6], r[1], r[2], r[3], r[4], r[5], r[7]] for r in ML_ROWS]
        moved = ("nasdaqlisted.txt", build(header, rows))
        self.assertEqual(run([moved, ol_file(), nt_file()]), CLEAN_TRIO)

    def test_row_width(self) -> None:
        rows = [ml_cells(r) for r in ML_ROWS]
        rows[2] = rows[2][:-1]
        rows[5] = rows[5] + ["X"]
        name, data = ml_file(rows)
        self.assertEqual(find([(name, data)], "row-width"), [
            (name, "4", "row-width", "error", "expected 8 fields, found 7"),
            (name, "7", "row-width", "error", "expected 8 fields, found 9"),
        ])
        report = check_files([(name, data)])
        self.assertEqual(report.rows, 10)
        self.assertEqual(find([(name, data)], "test-issue")[0][4],
                         "0 of 8 rows are test issues (Test Issue = Y)")

    def test_trailer_missing(self) -> None:
        name, data = ml_file(trailer=None)
        self.assertEqual(ids([(name, data)]), [(name, "-", "trailer")])
        self.assertEqual(find([(name, data)], "trailer")[0][4],
                         "the last row is not a \"File Creation Time: \" row")
        self.assertEqual(check_files([(name, data)]).rows, 10)

    def test_trailer_bad_stamp_and_extra_fields(self) -> None:
        cases = [
            ("File Creation Time: 120420260302", 8,
             "first field \"File Creation Time: 120420260302\" is not \"File Creation"
             " Time: \" and a time as mmddyyyyhh:mm"),
            ("File Creation Time: 1304202603:02", 8,
             "first field \"File Creation Time: 1304202603:02\" is not \"File Creation"
             " Time: \" and a time as mmddyyyyhh:mm"),
            ("File Creation Time: 1204202624:00", 8,
             "first field \"File Creation Time: 1204202624:00\" is not \"File Creation"
             " Time: \" and a time as mmddyyyyhh:mm"),
            (STAMP, 9, "the trailer has 9 fields, more than the header's 8"),
            (STAMP + "|x", 8, "trailer field 2 is \"x\", not empty"),
        ]
        for trailer, count, message in cases:
            with self.subTest(trailer=trailer, count=count):
                name, data = ml_file(trailer=trailer, trailer_fields=count - trailer.count("|"))
                self.assertEqual(find([(name, data)], "trailer"),
                                 [(name, "12", "trailer", "error", message)])

    def test_trailer_misplaced(self) -> None:
        rows = [ml_cells(r) for r in ML_ROWS]
        rows.insert(3, [STAMP] + [""] * 7)
        name, data = ml_file(rows)
        self.assertEqual(ids([(name, data)]), [(name, "5", "trailer-misplaced")])
        self.assertEqual(find([(name, data)], "trailer-misplaced")[0][4],
                         "a File Creation Time row before the last row; it is not read"
                         " as data")
        self.assertEqual(check_files([(name, data)]).rows, 10)

    def test_empty_file_and_header_only(self) -> None:
        self.assertEqual(ids([("e.txt", b"")]), [("e.txt", "-", "layout")])
        self.assertEqual(find([("e.txt", b"")], "layout")[0][4], "the file is empty")
        self.assertEqual(ids([("e.txt", b"\r\n\r\n")]), [("e.txt", "-", "layout")])
        name, data = ml_file(rows=[])
        self.assertEqual(find([(name, data)], "layout"),
                         [(name, "-", "layout", "error", "the file has no data rows")])
        self.assertEqual(ids([(name, data)]), [(name, "-", "layout")])

    def test_input_errors(self) -> None:
        cases = [
            (b"x" * (MAX_BYTES + 1), "larger than 10000000 bytes"),
            (b"Symbol\xff\r\n", "not UTF-8"),
            (b"Symbol\x00\r\n", "contains a NUL character"),
            (b"Symbol\rX\r\n", "contains a carriage return that does not end a line"),
        ]
        for data, message in cases:
            with self.subTest(message=message):
                with self.assertRaises(InputError) as caught:
                    check_files([("ok.txt", ml_file()[1]), ("bad.txt", data)])
                self.assertEqual(caught.exception.message, message)
                self.assertEqual(caught.exception.file, "bad.txt")


class CodeTests(unittest.TestCase):
    def test_market_category_code(self) -> None:
        rows = [ml_cells(r) for r in ML_ROWS]
        rows[1][2] = "X"
        rows[4][3] = "y"
        rows[6][4] = ""
        name, data = ml_file(rows)
        self.assertEqual(find([(name, data)], "code"), [
            (name, "3", "code", "error",
             "Market Category value \"X\" is not one of \"Q\", \"G\", \"S\""),
            (name, "6", "code", "error", "Test Issue value \"y\" is not one of \"Y\", \"N\""),
            (name, "8", "code", "error",
             "Financial Status value \"\" is not one of \"D\", \"E\", \"Q\", \"N\", \"G\","
             " \"H\", \"J\", \"K\""),
        ])

    def test_traded_blank_codes_allowed(self) -> None:
        rows = nt_rows()
        self.assertEqual(ids([nt_file(rows)]), [])
        rows[0][4] = "  "
        rows[1][8] = " "
        name, data = nt_file(rows)
        self.assertEqual(find([(name, data)], "code"), [
            (name, "2", "code", "error",
             "Market Category value \"  \" is not one of \"Q\", \"G\", \"S\", \" \", \"\""),
            (name, "3", "code", "error",
             "Financial Status value \" \" is not one of \"D\", \"E\", \"Q\", \"N\", \"G\","
             " \"H\", \"J\", \"K\", \"\""),
        ])

    def test_exchange_undocumented_and_bad(self) -> None:
        rows = [list(r) for r in OL_ROWS]
        rows[0][2] = "F"
        rows[6][2] = "F"
        rows[7][2] = "M"
        rows[8][2] = "q"
        rows[9][2] = "NY"
        name, data = ol_file(rows)
        self.assertEqual([f for f in run([(name, data)]) if f[3] != "info"], [
            (name, "10", "code", "error",
             "Exchange value \"q\" is not one of \"A\", \"N\", \"P\", \"Z\", \"V\""),
            (name, "11", "code", "error",
             "Exchange value \"NY\" is not one of \"A\", \"N\", \"P\", \"Z\", \"V\""),
            (name, "-", "exchange-undocumented", "warning",
             "Exchange \"F\" on 2 rows is not on Nasdaq's definitions page; its meaning is"
             " not checked"),
            (name, "-", "exchange-undocumented", "warning",
             "Exchange \"M\" on 1 row is not on Nasdaq's definitions page; its meaning is"
             " not checked"),
        ])
        traded = nt_rows()
        traded[0][3] = "F"
        tname, tdata = nt_file(traded)
        self.assertEqual(find([(tname, tdata)], "exchange-undocumented"), [
            (tname, "-", "exchange-undocumented", "warning",
             "Listing Exchange \"F\" on 1 row is not on Nasdaq's definitions page; its"
             " meaning is not checked"),
        ])

    def test_round_lot_errors_and_mix(self) -> None:
        rows = [ml_cells(r) for r in ML_ROWS]
        rows[0][5] = "1000000"
        rows[1][5] = "0"
        rows[2][5] = "1e2"
        rows[3][5] = ""
        name, data = ml_file(rows)
        self.assertEqual(find([(name, data)], "round-lot"), [
            (name, "2", "round-lot", "error", "Round Lot Size \"1000000\" is not 1 to 6 digits"),
            (name, "3", "round-lot", "error", "Round Lot Size is zero"),
            (name, "4", "round-lot", "error", "Round Lot Size \"1e2\" is not 1 to 6 digits"),
            (name, "5", "round-lot", "error", "Round Lot Size \"\" is not 1 to 6 digits"),
        ])
        self.assertEqual(find([(name, data)], "round-lot-mix")[0][4],
                         "round lot sizes: 100 on 4 rows, 10 on 1 row, 40 on 1 row")


class SymbolTests(unittest.TestCase):
    def test_dup_symbol(self) -> None:
        rows = [ml_cells(r) for r in ML_ROWS]
        rows[7][0] = "QZAB"
        name, data = ml_file(rows)
        self.assertEqual(ids([(name, data)]), [(name, "9", "dup-symbol")])
        self.assertEqual(find([(name, data)], "dup-symbol")[0][4],
                         "Symbol \"QZAB\" is already on line 3")
        traded = nt_rows()
        self.assertEqual(ids([nt_file(traded)]), [])

    def test_symbol_length(self) -> None:
        rows = [list(r) for r in OL_ROWS]
        rows[0][0] = "QZBLONGSYMBOL15"
        rows[1][7] = "QZBLONGSYMBOL1"
        name, data = ol_file(rows)
        self.assertEqual(find([(name, data)], "symbol-length"), [
            (name, "2", "symbol-length", "error",
             "ACT Symbol \"QZBLONGSYMBOL15\" has 15 characters; the definitions allow up"
             " to 14"),
        ])

    def test_symbol_char(self) -> None:
        rows = [list(r) for r in OL_ROWS]
        rows[0][0] = "QZb"
        rows[1][3] = "QZB$D"
        rows[2][7] = "QZC/U"
        rows[3][0] = "QZ C"
        name, data = ol_file(rows)
        self.assertEqual(find([(name, data)], "symbol-char"), [
            (name, "2", "symbol-char", "warning",
             "ACT Symbol \"QZb\" has characters outside A-Z 0-9 . $: \"b\""),
            (name, "3", "symbol-char", "warning",
             "CQS Symbol \"QZB$D\" has characters outside A-Z a-z 0-9 .: \"$\""),
            (name, "4", "symbol-char", "warning",
             "NASDAQ Symbol \"QZC/U\" has characters outside A-Z 0-9 . - + = ^: \"/\""),
            (name, "5", "symbol-char", "warning",
             "ACT Symbol \"QZ C\" has characters outside A-Z 0-9 . $: \" \""),
        ])

    def test_symbol_empty(self) -> None:
        rows = [ml_cells(r) for r in ML_ROWS]
        rows[0][0] = ""
        rows[1][0] = ""
        name, data = ml_file(rows)
        self.assertEqual(ids([(name, data)]), [(name, "2", "symbol-empty"),
                                               (name, "3", "symbol-empty")])
        self.assertEqual(find([(name, data)], "symbol-empty")[0][4], "Symbol is empty")

    def test_symbol_spellings_counts(self) -> None:
        rows = [list(r) for r in OL_ROWS]
        rows[0][3] = "QZb"
        name, data = ol_file(rows)
        self.assertEqual(find([(name, data)], "symbol-spellings")[0][4],
                         "ACT, CQS and NASDAQ symbols are equal on 5 of 10 rows; ACT"
                         " differs from NASDAQ on 4 and from upper-cased CQS on 3; 3 CQS"
                         " symbols have lower-case letters, so never case-fold them")
        self.assertEqual(find([ml_file()], "symbol-spellings"), [])
        self.assertEqual(find([nt_file()], "symbol-spellings"), [])

    def test_name_space(self) -> None:
        rows = [ml_cells(r) for r in ML_ROWS]
        rows[0][1] = rows[0][1] + " "
        rows[1][1] = " " + rows[1][1]
        rows[2][1] = " " + rows[2][1] + "  "
        name, data = ml_file(rows)
        self.assertEqual(find([(name, data)], "name-space"), [
            (name, "2", "name-space", "warning",
             "Security Name \"Qzaa Widgets Inc. Common Stock\" has a trailing space"),
            (name, "3", "name-space", "warning",
             "Security Name \"Qzab Pumps Corp. Class A Common Stock\" has a leading space"),
            (name, "4", "name-space", "warning",
             "Security Name \"Qzac Growth ETF\" has a leading and trailing space"),
        ])

    def test_test_issue_count(self) -> None:
        rows = [ml_cells(r) for r in ML_ROWS]
        rows[8][3] = "Y"
        rows[9][3] = "Y"
        name, data = ml_file(rows)
        self.assertEqual(find([(name, data)], "test-issue"),
                         [(name, "-", "test-issue", "info",
                           "2 of 10 rows are test issues (Test Issue = Y)")])
        self.assertEqual(ids([(name, data)]), [])


class CrossTests(unittest.TestCase):
    def test_cross_field_round_lot(self) -> None:
        traded = nt_rows()
        row = next(i for i, cells in enumerate(traded) if cells[1] == "QZH")
        traded[row][6] = "100"
        name, data = nt_file(traded)
        self.assertEqual(ids([ml_file(), ol_file(), (name, data)]),
                         [(name, str(row + 2), "cross-field")])
        self.assertEqual(find([ml_file(), ol_file(), (name, data)], "cross-field")[0][4],
                         "Round Lot Size is \"100\" here but \"40\" from otherlisted.txt"
                         " line 10")
        traded = nt_rows()
        first = next(i for i, cells in enumerate(traded) if cells[1] == "QZAA")
        traded[first][9] = "QZAA"
        traded[first][2] = traded[first][2] + " "
        name, data = nt_file(traded)
        self.assertEqual(find([ml_file(), ol_file(), (name, data)], "cross-field"), [
            (name, str(first + 2), "cross-field", "error",
             "Security Name is \"Qzaa Widgets Inc. Common Stock \" here but \"Qzaa Widgets"
             " Inc. Common Stock\" from nasdaqlisted.txt line 2"),
            (name, str(first + 2), "cross-field", "error",
             "CQS Symbol is \"QZAA\" here but \"\" from nasdaqlisted.txt line 2"),
        ])

    def test_cross_missing_both_directions(self) -> None:
        traded = nt_rows()
        extra = ["Y", "QZZZ", "Qzzz Only Here Inc. Common Stock", "Q", "G", "N", "100", "N",
                 "N", "", "QZZZ", "N"]
        traded.append(extra)
        dropped = next(i for i, cells in enumerate(traded) if cells[1] == "QZF")
        del traded[dropped]
        name, data = nt_file(traded)
        self.assertEqual([f for f in run([ml_file(), ol_file(), (name, data)])
                          if f[3] != "info" or f[2] == "cross"], [
            (name, "21", "cross-missing", "error",
             "symbol \"QZZZ\" is in neither nasdaqlisted.txt nor otherlisted.txt"),
            ("otherlisted.txt", "8", "cross-missing", "error",
             "symbol \"QZF\" is not in nasdaqtraded.txt"),
            (name, "-", "cross", "info", "19 rows matched, 171 fields compared (nine per row)"),
        ])

    def test_cross_both(self) -> None:
        rows = [list(r) for r in OL_ROWS]
        rows[5][0] = "QZAC"
        name, data = ol_file(rows)
        found = [f for f in run([ml_file(), (name, data), nt_file()]) if f[3] != "info"]
        self.assertEqual(found[0], (name, "7", "cross-both", "error",
                                    "symbol \"QZAC\" is also in nasdaqlisted.txt line 4"))
        self.assertEqual([f[2] for f in found], ["cross-both", "cross-missing"])

    def test_cross_skipped(self) -> None:
        message = ("cross check not run: it needs exactly one nasdaqlisted, one otherlisted"
                   " and one nasdaqtraded file")
        self.assertEqual(find([ml_file(), nt_file()], "cross"),
                         [("nasdaqtraded.txt", "-", "cross", "info", message)])
        twice = ("again.txt", ml_file()[1])
        self.assertEqual(find([ml_file(), twice, nt_file()], "cross")[0][4], message)
        rows = [ml_cells(r) for r in ML_ROWS]
        rows[0] = rows[0][:-1]
        self.assertEqual(find([ml_file(rows), ol_file(), nt_file()], "cross"), [
            ("nasdaqtraded.txt", "-", "cross", "info",
             "cross check not run: layout, row or trailer errors in nasdaqlisted.txt"),
        ])


class CliTests(unittest.TestCase):
    def call(self, argv: List[str], files: Dict[str, bytes]) -> Tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()

        def reader(path: str) -> bytes:
            if path not in files:
                raise InputError("cannot read the file", path)
            return files[path]

        code = main(argv, out, err, reader=reader)
        return code, out.getvalue(), err.getvalue()

    def test_text_output_and_exit_codes(self) -> None:
        files = dict([ml_file(), ol_file(), nt_file()])
        code, out, err = self.call(["nasdaqlisted.txt", "otherlisted.txt",
                                    "nasdaqtraded.txt"], files)
        self.assertEqual((code, err), (0, ""))
        lines = out.splitlines()
        self.assertEqual(lines[0], "nasdaqlisted.txt - line-endings info: CRLF line endings;"
                                   " ends with a newline")
        self.assertEqual(lines[2], "nasdaqlisted.txt 12 created info: File Creation Time"
                                   " 2026-12-04 03:02")
        self.assertEqual(lines[-2], "result files=3 rows=40 errors=0 warnings=0 infos=19")
        self.assertEqual(lines[-1], FOOTER)
        self.assertEqual(len(lines), 21)
        rows = [ml_cells(r) for r in ML_ROWS]
        rows[0][2] = "X"
        bad = {"nasdaqlisted.txt": ml_file(rows)[1]}
        code, out, err = self.call(["nasdaqlisted.txt"], bad)
        self.assertEqual((code, err), (1, ""))
        self.assertIn("nasdaqlisted.txt 2 code error: Market Category value \"X\" is not one"
                      " of \"Q\", \"G\", \"S\"", out.splitlines())
        self.assertEqual(out.splitlines()[-2],
                         "result files=1 rows=10 errors=1 warnings=0 infos=6")
        warn = [ml_cells(r) for r in ML_ROWS]
        warn[0][1] += " "
        code, out, err = self.call(["nasdaqlisted.txt"],
                                   {"nasdaqlisted.txt": ml_file(warn)[1]})
        self.assertEqual((code, err), (0, ""))

    def test_usage_errors(self) -> None:
        cases = [
            ([], "give at least one FILE"),
            (["--json"], "give at least one FILE"),
            (["--json", "--json", "a.txt"], "--json given twice"),
            (["--yaml", "a.txt"], "unknown option --yaml"),
            (["-", "a.txt"], "unknown option -"),
            (["a.txt", "a.txt"], "a.txt is named twice"),
        ]
        for argv, problem in cases:
            with self.subTest(argv=argv):
                code, out, err = self.call(argv, {"a.txt": ml_file()[1]})
                self.assertEqual((code, out), (2, ""))
                self.assertEqual(err, f"error: {problem}\n{USAGE}\n")

    def test_read_errors(self) -> None:
        code, out, err = self.call(["nasdaqlisted.txt", "gone.txt"],
                                   {"nasdaqlisted.txt": ml_file()[1]})
        self.assertEqual((code, out, err), (2, "", "gone.txt: input error: cannot read the file\n"))
        code, out, err = self.call(["x.txt"], {"x.txt": b"\xff"})
        self.assertEqual((code, out, err), (2, "", "x.txt: input error: not UTF-8\n"))

    def test_json_output(self) -> None:
        files = dict([ml_file(), ol_file(), nt_file()])
        code, out, err = self.call(["--json", "nasdaqlisted.txt", "otherlisted.txt",
                                    "nasdaqtraded.txt"], files)
        self.assertEqual((code, err), (0, ""))
        data = json.loads(out)
        self.assertEqual(sorted(data), ["errors", "files", "findings", "infos",
                                        "not_checked", "rows", "warnings"])
        self.assertEqual(data["files"], ["nasdaqlisted.txt", "otherlisted.txt",
                                         "nasdaqtraded.txt"])
        self.assertEqual((data["rows"], data["errors"], data["warnings"], data["infos"]),
                         (40, 0, 0, 19))
        self.assertEqual(data["not_checked"], FOOTER)
        self.assertEqual(data["findings"][0], {
            "file": "nasdaqlisted.txt", "line": "-", "check": "line-endings",
            "severity": "info", "message": "CRLF line endings; ends with a newline"})
        self.assertEqual([tuple(f.values()) for f in data["findings"]], CLEAN_TRIO)


if __name__ == "__main__":
    unittest.main()
