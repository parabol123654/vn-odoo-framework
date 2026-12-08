# -*- coding: utf-8 -*-
# Target: Odoo 15.0 Community Edition
"""The demo data generators post fictitious entries: never over RPC."""

from odoo.exceptions import AccessError
from odoo.models import check_method_name
from odoo.tests import TransactionCase, tagged

GENERATORS = (
    "vn.demo.data.generator",
    "vn.demo.stock.generator",
    "vn.demo.mrp.generator",
    "vn.demo.asset.generator",
)


@tagged("post_install", "-at_install")
class TestDemoGenerators(TransactionCase):
    """Every generator method is private: RPC refuses to call it."""

    def test_no_generator_method_is_callable_remotely(self):
        """Odoo's own RPC check refuses each method named *generate*."""
        installed = [name for name in GENERATORS if name in self.env]
        self.assertIn("vn.demo.data.generator", installed)
        for name in installed:
            for method in dir(type(self.env[name])):
                if "generate" not in method:
                    continue
                with self.subTest(model=name, method=method):
                    with self.assertRaises(AccessError):
                        check_method_name(method)
