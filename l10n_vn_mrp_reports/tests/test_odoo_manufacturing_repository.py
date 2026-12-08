# -*- coding: utf-8 -*-
# Target: Odoo 15.0 Community Edition
# Test conventions: unittest names (setUpClass), self-describing test
# names, and calls to private helpers under test.
# pylint: disable=missing-class-docstring,missing-function-docstring
# pylint: disable=invalid-name,protected-access
"""The manufacturing repository against a real manufacturing order.

What needs a database is that the material cost is read from the components
Odoo consumed, with the sign the value has on an issue, and that the output
and the overhead add up to the value Odoo put into stock.
"""

from odoo import fields
from odoo.tests import Form, TransactionCase, tagged

from odoo.addons.vn_core.dto.filters import ManufacturingFilter


@tagged("post_install", "-at_install")
class TestOdooManufacturingRepository(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.warehouse = cls.env["stock.warehouse"].search(
            [("company_id", "=", cls.company.id)], limit=1
        )
        category = cls.env["product.category"].create(
            {"name": "VAS average", "property_cost_method": "average"}
        )
        cls.component = cls._product("Ván ép", category)
        cls.finished = cls._product("Bàn gỗ", category)
        bom = cls.env["mrp.bom"].create(
            {
                "product_tmpl_id": cls.finished.product_tmpl_id.id,
                "product_qty": 1.0,
                "bom_line_ids": [
                    (0, 0, {"product_id": cls.component.id, "product_qty": 2.0})
                ],
            }
        )
        cls._receive(cls.component, 10, 50.0)

        cls.done = cls._production(bom, 3, extra_cost=15.0)
        cls.done.action_assign()
        cls.done.qty_producing = 3
        cls.done._set_qty_producing()
        cls.done.button_mark_done()
        cls.open = cls._production(bom, 1)

    @classmethod
    def _product(cls, name, category):
        return cls.env["product.product"].create(
            {"name": name, "type": "product", "categ_id": category.id}
        )

    @classmethod
    def _production(cls, bom, quantity, **values):
        # Up to 15.0 the components come from onchanges, so the order is
        # created through a form.
        form = Form(cls.env["mrp.production"])
        form.product_id = bom.product_tmpl_id.product_variant_id
        form.bom_id = bom
        form.product_qty = quantity
        production = form.save()
        # Odoo copies the BoM's extra cost on create.
        production.write(values)
        production.action_confirm()
        return production

    @classmethod
    def _receive(cls, product, quantity, unit_cost):
        move = cls.env["stock.move"].create(
            {
                "name": product.name,
                "product_id": product.id,
                "product_uom": product.uom_id.id,
                "product_uom_qty": quantity,
                "location_id": cls.env.ref("stock.stock_location_suppliers").id,
                "location_dest_id": cls.warehouse.lot_stock_id.id,
                "picking_type_id": cls.warehouse.in_type_id.id,
                "price_unit": unit_cost,
            }
        )
        move._action_confirm()
        move._action_assign()
        move.quantity_done = quantity
        move._action_done()

    def _compute(self):
        engine = self.env["vn.ledger.provider"].build_manufacturing_engine()
        return engine.compute(
            ManufacturingFilter(
                date_to=fields.Date.today(),
                company_ids=(self.company.id,),
                product_ids=(self.finished.id,),
            )
        )

    # ------------------------------------------------------------------
    def test_finished_order_is_costed_from_its_moves(self):
        result = self._compute()
        self.assertEqual(len(result.orders), 1)
        order = result.orders[0]
        self.assertEqual(order.production.id, self.done.id)
        self.assertEqual(order.material_cost, 300.0)
        self.assertEqual(order.output_quantity, 3.0)
        # What Odoo put into stock: the components plus the extra cost, which
        # this version shows as the variance.
        self.assertEqual(order.output_value, 345.0)
        self.assertEqual(order.variance, 45.0)

    def test_open_order_is_work_in_progress(self):
        result = self._compute()
        self.assertEqual(result.open_order_count, 1)
        # Nothing consumed yet, so no material sits in it.
        self.assertEqual(result.work_in_progress, 0.0)
