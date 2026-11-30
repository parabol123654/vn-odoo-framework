# -*- coding: utf-8 -*-
# Test conventions: unittest names (setUpClass), self-describing test
# names, and calls to the wizards' private helpers under test.
# pylint: disable=missing-class-docstring,missing-function-docstring
# pylint: disable=invalid-name,protected-access
"""Who signs on the left of the inventory forms: the S10 stock ledger is a
book, the stock card and the inventory summary keep the form's preparer.
"""

from odoo.tests import TransactionCase, tagged

CIRCULARS = ("TT200", "TT133", "TT99")

#: The S10-DN ledger (S06-DNN) is a book: "Người ghi sổ" under TT200 and TT99,
#: "Người lập biểu" under TT133.
BOOK_PREPARER = {
    "TT200": "Người ghi sổ",
    "TT133": "Người lập biểu",
    "TT99": "Người ghi sổ",
}
#: The stock card (S12-DN) and the summary (S11-DN) keep the form's label.
FORM_PREPARER = {
    "TT200": "Người lập biểu",
    "TT133": "Người lập biểu",
    "TT99": "Người lập",
}
#: layout -> expected preparer per circular.
LAYOUT_PREPARER = {
    "ledger": BOOK_PREPARER,
    "card": FORM_PREPARER,
    "summary": FORM_PREPARER,
}


@tagged("post_install", "-at_install")
class TestStockSignature(TransactionCase):

    def test_only_the_ledger_is_signed_by_the_bookkeeper(self):
        company = self.env.company
        for circular in CIRCULARS:
            company.vn_accounting_circular = circular
            for layout, preparer in LAYOUT_PREPARER.items():
                with self.subTest(layout=layout, circular=circular):
                    wizard = self.env["vn.stock.card.wizard"].new(
                        {"company_id": company.id, "layout": layout}
                    )
                    self.assertEqual(wizard._form_preparer(), preparer[circular])
