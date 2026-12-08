# -*- coding: utf-8 -*-
# Target: Odoo 14.0 Community Edition
# Test conventions: unittest names (setUpClass), self-describing test
# names, and calls to private helpers under test.
# pylint: disable=missing-class-docstring,missing-function-docstring
# pylint: disable=invalid-name,protected-access
"""The asset repository against a real asset subledger.

What needs a database is that posted depreciation is told apart from the
forecast, that draft assets stay off the books, and that the expense account
is read from the posted entry rather than from today's profile.
"""

from datetime import date

from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.addons.vn_core.dto.filters import AssetFilter


@tagged("post_install", "-at_install")
class TestOdooAssetRepository(AccountTestInvoicingCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.provider = cls.env["vn.ledger.provider"]
        cls.expense = cls.company_data["default_account_expense"]
        cls.profile = cls.env["account.asset.profile"].create(
            {
                "name": "Máy móc thiết bị",
                "account_asset_id": cls.company_data["default_account_assets"].id,
                "account_depreciation_id": cls.company_data[
                    "default_account_assets"
                ].id,
                "account_expense_depreciation_id": cls.expense.id,
                "journal_id": cls.company_data["default_journal_purchase"].id,
                "method_time": "year",
                "method_number": 1,
                "method_period": "month",
            }
        )
        cls.asset = cls._asset("Máy cắt", 1200.0)
        cls.asset.validate()
        cls.depreciation = cls.asset.depreciation_line_ids.filtered(
            lambda line: line.type == "depreciate"
        ).sorted("line_date")
        for line in cls.depreciation[:3]:
            line.create_move()
        # Never confirmed: not in the books.
        cls.draft = cls._asset("Máy hàn", 600.0)

    @classmethod
    def _asset(cls, name, value):
        asset = cls.env["account.asset"].create(
            {
                "name": name,
                "profile_id": cls.profile.id,
                "purchase_value": value,
                "date_start": "2026-01-01",
                "method_time": "year",
                "method_number": 1,
                "method_period": "month",
            }
        )
        asset.compute_depreciation_board()
        return asset

    def _filter(self, **values):
        return AssetFilter(
            date_from=date(2026, 1, 1),
            date_to=date(2026, 12, 31),
            company_ids=(self.env.company.id,),
            **values,
        )

    # ------------------------------------------------------------------
    def test_register_counts_only_posted_depreciation(self):
        register = self.provider.build_asset_engine().compute_register(self._filter())
        rows = [row for group in register.groups for row in group.rows]
        self.assertEqual([row.asset.id for row in rows], [self.asset.id])
        self.assertEqual((rows[0].accumulated, rows[0].residual), (300.0, 900.0))

    def test_register_with_the_plan(self):
        register = self.provider.build_asset_engine().compute_register(
            self._filter(include_unposted=True)
        )
        self.assertEqual(register.total_accumulated, 1200.0)

    def test_expense_account_comes_from_the_posted_entry(self):
        other = self.expense.copy({"code": "642999"})
        self.profile.account_expense_depreciation_id = other
        lines = self.provider.build_asset_repository().get_lines((self.asset.id,))
        posted = [line for line in lines if line.posted]
        self.assertEqual(len(posted), 3)
        self.assertEqual({line.expense_code for line in posted}, {self.expense.code})
        self.assertEqual(
            {line.expense_code for line in lines if not line.posted and not line.init},
            {"642999"},
        )
