# -*- coding: utf-8 -*-
# Test conventions: unittest names (setUpClass), self-describing test
# names, and calls to the wizards' private helpers under test.
# pylint: disable=missing-class-docstring,missing-function-docstring
# pylint: disable=invalid-name,protected-access
"""Excel layout of the foreign-currency ledger (S32-DN). No Odoo.

The layouts live in ``l10n_vn_vas_reports/report/xlsx_layouts.py``, a module
with no imports at all, but that addon's ``__init__`` imports Odoo. The file is
therefore loaded by path, the ledger it lays out comes from the real engine
over the fake repository, and the test runs in the domain suite.
"""

import importlib.util
import pathlib
import unittest
from datetime import date

from ..domain.ledger.engine import LedgerEngine
from ..dto.filters import LedgerFilter
from . import test_currency
from .fakes import FakeLedgerRepository
from .test_ledger_engine import ACCOUNTS, ACME, PARTNERS, USD

LAYOUTS_FILE = (
    pathlib.Path(__file__).resolve().parents[2]
    / "l10n_vn_vas_reports"
    / "report"
    / "xlsx_layouts.py"
)

#: Columns A-E, 1-10 of the printed S32-DN form.
FORM_COLUMNS = ["A", "B", "C", "D", "E"] + list(range(1, 11))


def _load_layouts():
    spec = importlib.util.spec_from_file_location("vn_xlsx_layouts", LAYOUTS_FILE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.LAYOUTS


def _ledger(lines):
    repo = FakeLedgerRepository(
        companies=(ACME,), accounts=ACCOUNTS, lines=lines, partners=PARTNERS
    )
    return LedgerEngine(repo).compute_currency_ledger(
        LedgerFilter(
            date_from=date(2026, 4, 1),
            date_to=date(2026, 4, 30),
            company_ids=(1,),
            currency_id=USD.id,
        )
    )


class TestCurrencyLedgerLayout(unittest.TestCase):

    doc = {"form_title": "SỔ CHI TIẾT", "company": "ACME", "foreign_currency": "USD"}

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.layouts = _load_layouts()

    def _sheet(self, lines):
        (sheet,) = self.layouts["currency_ledger"](_ledger(lines), self.doc, [])
        return sheet

    def setUp(self):
        super().setUp()
        # One USD opening of 100 (2,500,000), a debit of 200 (5,100,000) and a
        # credit of 50 (1,300,000) in April; see test_currency.
        self.sheet = self._sheet(test_currency.TestCurrencyLedger.lines)
        self.rows = self.sheet["rows"]

    def test_columns_follow_the_form(self):
        self.assertEqual(len(self.sheet["columns"]), 15)
        self.assertEqual(self.sheet["column_letters"], FORM_COLUMNS)
        self.assertEqual(self.sheet["title"], "SỔ CHI TIẾT")
        self.assertIn("Loại ngoại tệ: USD", self.sheet["heading"])

    def test_opening_lines_total_and_closing_per_group(self):
        self.assertEqual(
            [style for style, _cells in self.rows],
            ["group", "italic", "", "", "total", "total"],
        )
        self.assertTrue(self.rows[0][1][3])
        self.assertEqual(
            [cells[3] for _style, cells in self.rows[1:2] + self.rows[4:]],
            ["Số dư đầu kỳ", "Cộng số phát sinh", "Số dư cuối kỳ"],
        )

    def test_currency_amount_beside_its_vnd_value(self):
        opening, first, second = (cells for _style, cells in self.rows[1:4])
        # Columns 7-10: Số dư Nợ (ngoại tệ, VNĐ), then Số dư Có.
        self.assertEqual(opening[11:], [100.0, 2500000.0, None, None])
        # Column 1 the rate; 3-4 Nợ in currency and VNĐ; 5-6 Có.
        self.assertEqual(first[5], 25500.0)
        self.assertEqual(first[7:11], [200.0, 5100000.0, None, None])
        self.assertEqual(first[11:], [300.0, 7600000.0, None, None])
        self.assertEqual(second[7:11], [None, None, 50.0, 1300000.0])

    def test_total_and_closing_rows(self):
        total, closing = self.rows[4][1], self.rows[5][1]
        self.assertEqual(total[4:7], ["x"] * 3)
        self.assertEqual(total[7:11], [200.0, 5100000.0, 50.0, 1300000.0])
        self.assertEqual(total[11:], ["x"] * 4)
        self.assertEqual(closing[4:11], ["x"] * 7)
        self.assertEqual(closing[11:], [250.0, 6300000.0, None, None])

    def test_credit_balance_lands_in_the_co_columns(self):
        # A customer who paid ahead: the balance is a credit from the first
        # line on, so it belongs in columns 9-10 (Số dư Có), never 7-8.
        lines = (
            test_currency._line(11, date(2026, 4, 5), -100.0, -2600000.0),
            test_currency._line(12, date(2026, 4, 20), 40.0, 1040000.0),
        )
        rows = self._sheet(lines)["rows"]
        self.assertEqual(rows[-1][1][3], "Số dư cuối kỳ")
        closing, first = rows[-1][1], rows[2][1]
        self.assertEqual(closing[11:13], [None, None])
        self.assertEqual(closing[13:15], [60.0, 1560000.0])
        self.assertEqual(first[11:15], [None, None, 100.0, 2600000.0])

    def test_every_row_spans_the_form(self):
        for _style, cells in self.rows:
            self.assertEqual(len(cells), 15)

    def test_empty_ledger_says_so(self):
        sheet = self._sheet(())
        self.assertEqual(len(sheet["rows"]), 1)
        self.assertIn("Không có", sheet["rows"][0][1][3])
