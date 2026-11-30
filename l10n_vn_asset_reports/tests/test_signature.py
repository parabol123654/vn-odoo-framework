# -*- coding: utf-8 -*-
# Test conventions: unittest names (setUpClass), self-describing test
# names, and calls to the wizards' private helpers under test.
# pylint: disable=missing-class-docstring,missing-function-docstring
# pylint: disable=invalid-name,protected-access
"""Who signs on the left of the fixed-asset forms: the S21 asset register is
a book, the asset card and the depreciation allocation sheet keep the form's
preparer.
"""

from odoo.tests import TransactionCase, tagged

CIRCULARS = ("TT200", "TT133", "TT99")

#: The S21-DN register (S09-DNN) is a book: "Người ghi sổ" under TT200 and
#: TT99, "Người lập biểu" under TT133.
BOOK_PREPARER = {
    "TT200": "Người ghi sổ",
    "TT133": "Người lập biểu",
    "TT99": "Người ghi sổ",
}
#: The asset card (S23-DN) and the allocation sheet (06-TSCĐ) keep the form's
#: label.
FORM_PREPARER = {
    "TT200": "Người lập biểu",
    "TT133": "Người lập biểu",
    "TT99": "Người lập",
}
#: layout -> expected preparer per circular.
LAYOUT_PREPARER = {
    "register": BOOK_PREPARER,
    "card": FORM_PREPARER,
    "allocation": FORM_PREPARER,
}


@tagged("post_install", "-at_install")
class TestAssetSignature(TransactionCase):

    def test_only_the_register_is_signed_by_the_bookkeeper(self):
        company = self.env.company
        for circular in CIRCULARS:
            company.vn_accounting_circular = circular
            for layout, preparer in LAYOUT_PREPARER.items():
                with self.subTest(layout=layout, circular=circular):
                    wizard = self.env["vn.asset.report.wizard"].new(
                        {"company_id": company.id, "layout": layout}
                    )
                    self.assertEqual(wizard._form_preparer(), preparer[circular])
