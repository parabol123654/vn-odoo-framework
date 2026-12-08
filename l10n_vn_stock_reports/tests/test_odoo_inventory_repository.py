# -*- coding: utf-8 -*-
# Target: Odoo 15.0 Community Edition
# Test conventions: unittest names (setUpClass), self-describing test
# names, and calls to private helpers under test.
# pylint: disable=missing-class-docstring,missing-function-docstring
# pylint: disable=invalid-name,protected-access
"""The inventory repository against real stock moves.

The stock card arithmetic is tested with fakes in ``vn_core``; what needs a
database is that the valuation Odoo stored is read with the right sign and
quantity, and that a movement lands in the period of its date.
"""

from datetime import date

from odoo.tests import TransactionCase, tagged

from odoo.addons.vn_core.dto.filters import InventoryFilter


@tagged("post_install", "-at_install")
class TestOdooInventoryRepository(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.warehouse = cls.env["stock.warehouse"].search(
            [("company_id", "=", cls.company.id)], limit=1
        )
        cls.stock = cls.warehouse.lot_stock_id
        cls.supplier = cls.env.ref("stock.stock_location_suppliers")
        cls.customer = cls.env.ref("stock.stock_location_customers")
        category = cls.env["product.category"].create(
            {"name": "VAS average", "property_cost_method": "average"}
        )
        cls.product = cls.env["product.product"].create(
            {
                "name": "Gỗ sồi",
                "default_code": "GO01",
                "type": "product",
                "categ_id": category.id,
            }
        )

        cls.receipt = cls._move(10, "2026-01-10 09:00:00", unit_cost=100.0)
        cls.delivery = cls._move(-4, "2026-03-05 09:00:00")
        cls.receipt_2 = cls._move(5, "2026-03-20 09:00:00", unit_cost=130.0)
        # After the period: must not reach March.
        cls._move(-1, "2026-04-02 09:00:00")

    @classmethod
    def _move(cls, quantity, when, unit_cost=0.0):
        """A done receipt (quantity > 0) or delivery, dated ``when``."""
        incoming = quantity > 0
        values = {
            "name": cls.product.name,
            "product_id": cls.product.id,
            "product_uom": cls.product.uom_id.id,
            "product_uom_qty": abs(quantity),
            "location_id": (cls.supplier if incoming else cls.stock).id,
            "location_dest_id": (cls.stock if incoming else cls.customer).id,
            "picking_type_id": (
                cls.warehouse.in_type_id if incoming else cls.warehouse.out_type_id
            ).id,
        }
        if incoming:
            values.update(price_unit=unit_cost)
        move = cls.env["stock.move"].create(values)
        move._action_confirm()
        move._action_assign()
        move.quantity_done = abs(quantity)
        move._action_done()
        move.write({"date": when})
        move.move_line_ids.write({"date": when})
        return move

    def _summary(self, date_from, date_to):
        engine = self.env["vn.ledger.provider"].build_inventory_engine()
        card = engine.compute_stock_card(
            InventoryFilter(
                date_from=date_from,
                date_to=date_to,
                company_ids=(self.company.id,),
                product_ids=(self.product.id,),
            )
        )
        self.assertEqual(len(card.groups), 1)
        return card.groups[0]

    @staticmethod
    def _pair(balance):
        return balance.quantity, balance.value

    # ------------------------------------------------------------------
    def test_march_opening_movements_and_closing(self):
        group = self._summary(date(2026, 3, 1), date(2026, 3, 31))
        self.assertEqual(self._pair(group.opening), (10.0, 1000.0))
        self.assertEqual(self._pair(group.incoming), (5.0, 650.0))
        self.assertEqual(self._pair(group.outgoing), (4.0, 400.0))
        self.assertEqual(self._pair(group.closing), (11.0, 1250.0))

    def test_stock_card_lines_follow_the_move_dates(self):
        group = self._summary(date(2026, 3, 1), date(2026, 3, 31))
        # The date is a timestamp on some versions; the day is what prints.
        self.assertEqual(
            [str(line.date)[:10] for line in group.lines], ["2026-03-05", "2026-03-20"]
        )
        self.assertEqual(
            [self._pair(line.running) for line in group.lines],
            [(6.0, 600.0), (11.0, 1250.0)],
        )
        self.assertEqual(group.lines[0].reference, self.delivery.reference)

    def test_a_movement_on_the_last_day_is_in_the_period(self):
        group = self._summary(date(2026, 4, 1), date(2026, 4, 2))
        self.assertEqual(self._pair(group.outgoing), (1.0, 113.64))
