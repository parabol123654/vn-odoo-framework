# -*- coding: utf-8 -*-
# Target: Odoo 14.0 Community Edition
# Test conventions: unittest names (setUpClass), self-describing test
# names, and calls to private helpers under test.
# pylint: disable=missing-class-docstring,missing-function-docstring
# pylint: disable=invalid-name,protected-access
"""The VAT repository against real invoices.

The tax engine and form 01/GTGT are tested with fakes in ``vn_core``; what
only a database can show is that the SQL reads Odoo's tax lines with the right
sign, that 0 % and exempt sales (which have no tax line) still reach the
return, and that record rules keep another company's invoices out.
"""

from datetime import date

from odoo.tests import new_test_user, tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.addons.vn_core.core.enums import TargetMove, TaxDirection
from odoo.addons.vn_core.dto.filters import LedgerFilter

MARCH = (date(2026, 3, 1), date(2026, 3, 31))


@tagged("post_install", "-at_install")
class TestOdooTaxRepository(AccountTestInvoicingCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.provider = cls.env["vn.ledger.provider"]
        cls.vat10 = cls._tax("VAT 10%", 10.0, "sale")
        cls.vat0 = cls._tax("VAT 0%", 0.0, "sale")
        cls.exempt = cls._tax("KCT", 0.0, "sale", vn_vat_exempt=True)
        cls.input10 = cls._tax("Input VAT 10%", 10.0, "purchase")

        cls.sale = cls._invoice("out_invoice", 1000.0, cls.vat10)
        cls._invoice("out_invoice", 500.0, cls.vat0)
        cls._invoice("out_invoice", 300.0, cls.exempt)
        cls.refund = cls._invoice("out_refund", 200.0, cls.vat10)
        cls._invoice("in_invoice", 400.0, cls.input10)
        cls._invoice("in_refund", 100.0, cls.input10)
        # Outside the return: a draft and an invoice of the next month.
        cls._invoice("out_invoice", 999.0, cls.vat10, post=False)
        cls._invoice("out_invoice", 777.0, cls.vat10, when="2026-04-01")

    @classmethod
    def _tax(cls, name, amount, use, **values):
        return cls.env["account.tax"].create(
            dict(
                values,
                name=name,
                amount=amount,
                amount_type="percent",
                type_tax_use=use,
            )
        )

    @classmethod
    def _invoice(cls, move_type, amount, tax, post=True, when="2026-03-15"):
        return cls.init_invoice(
            move_type,
            partner=cls.partner_a,
            invoice_date=when,
            amounts=[amount],
            taxes=tax,
            post=post,
        )

    def _filter(self, company=None, **values):
        company = company or self.env.company
        return LedgerFilter(
            date_from=MARCH[0], date_to=MARCH[1], company_ids=(company.id,), **values
        )

    def _declaration(self, ledger_filter=None):
        engine = self.provider.build_vat_declaration_engine()
        declaration = engine.compute(
            ledger_filter or self._filter(), with_diagnostics=False
        )
        return {line.code: line.amount for line in declaration.lines}

    # ------------------------------------------------------------------
    def test_declaration_items_from_posted_invoices(self):
        items = self._declaration()
        expected = {
            "23": 300.0,
            "24": 30.0,
            "25": 30.0,
            "26": 300.0,
            "29": 500.0,
            "32": 800.0,
            "33": 80.0,
            "27": 1300.0,
            "28": 80.0,
            "34": 1600.0,
            "35": 80.0,
            "36": 50.0,
            "40a": 50.0,
            "40": 50.0,
            "41": 0.0,
        }
        self.assertEqual({code: items[code] for code in expected}, expected)

    def test_sales_listing_rows(self):
        listing = self.provider.build_tax_engine().compute_vat_listing(
            self._filter(), TaxDirection.SALE
        )
        groups = {(group.rate, group.exempt): group for group in listing.groups}
        self.assertEqual(set(groups), {(0.0, True), (0.0, False), (10.0, False)})
        # Exempt sales are listed apart from 0 %, and first.
        self.assertTrue(listing.groups[0].exempt)
        self.assertEqual(groups[0.0, True].base_total, 300.0)
        self.assertEqual(groups[0.0, False].base_total, 500.0)

        rows = {row.move_id: row for row in groups[10.0, False].lines}
        self.assertEqual(
            (rows[self.sale.id].base_amount, rows[self.sale.id].tax_amount),
            (1000.0, 100.0),
        )
        # A credit note reduces the sales it corrects.
        self.assertEqual(
            (rows[self.refund.id].base_amount, rows[self.refund.id].tax_amount),
            (-200.0, -20.0),
        )
        self.assertEqual(rows[self.sale.id].invoice_number, self.sale.name)
        self.assertEqual(rows[self.sale.id].partner_name, self.partner_a.name)
        self.assertEqual(listing.invoice_count, 4)

    def test_drafts_count_only_when_asked(self):
        items = self._declaration(self._filter(target_move=TargetMove.ALL))
        self.assertEqual(items["32"], 1799.0)

    def test_record_rules_keep_other_companies_out(self):
        other = self.company_data_2
        tax = self.env["account.tax"].create(
            {
                "name": "VAT 10%",
                "amount": 10.0,
                "amount_type": "percent",
                "type_tax_use": "sale",
                "company_id": other["company"].id,
            }
        )
        # 14.0's init_invoice has no company argument.
        invoice = (
            self.env["account.move"]
            .with_company(other["company"])
            .create(
                {
                    "move_type": "out_invoice",
                    "partner_id": self.partner_a.id,
                    "invoice_date": "2026-03-15",
                    "invoice_line_ids": [
                        (
                            0,
                            0,
                            {
                                "name": "Bán hàng",
                                "price_unit": 5000.0,
                                "tax_ids": [(6, 0, tax.ids)],
                            },
                        )
                    ],
                }
            )
        )
        invoice.action_post()

        self.assertEqual(self._declaration()["32"], 800.0)
        other_filter = self._filter(other["company"])
        repo = self.provider.build_tax_repository()
        self.assertEqual(
            sum(
                row.base_amount
                for row in repo.get_tax_lines(other_filter, TaxDirection.SALE)
            ),
            -5000.0,
        )

        # Raw SQL still goes through _search, so a user of the first company
        # alone gets nothing even when the filter names the other one.
        user = new_test_user(
            self.env,
            login="vas_vat_user",
            groups="account.group_account_invoice",
            company_id=self.env.company.id,
            company_ids=[(6, 0, self.env.company.ids)],
        )
        repo = (
            self.provider.with_user(user)
            .with_context(allowed_company_ids=self.env.company.ids)
            .build_tax_repository()
        )
        self.assertEqual(repo.get_tax_lines(other_filter, TaxDirection.SALE), ())
