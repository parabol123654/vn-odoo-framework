# -*- coding: utf-8 -*-
# Test conventions: unittest names (setUpClass), self-describing test
# names, and calls to the wizards' private helpers under test.
# pylint: disable=missing-class-docstring,missing-function-docstring
# pylint: disable=invalid-name,protected-access
"""Fiscal-year helpers checked day by day against Odoo's rule.

``odoo.tools.date_utils.get_fiscal_year`` decides which fiscal year a date
belongs to in Odoo. The domain suite runs without Odoo, so the rule is
re-implemented here, independently of ``vn_core.core.utils.dates``: a fiscal
year ends on ``day``/``month``; for February a day of 28 or 29 means the last
day of February (29 in leap years), any other day is clamped to the length of
the month.
"""

import calendar
import unittest
from datetime import date, timedelta

from ..core.utils.dates import fiscal_year_end, fiscal_year_start

FIRST_DAY = date(2023, 1, 1)
LAST_DAY = date(2030, 12, 31)
YEAR_ENDS = (
    (29, 2),
    (28, 2),
    (30, 2),
    (31, 2),
    (31, 3),
    (30, 6),
    (31, 12),
    (30, 4),
    (31, 1),
)


def _fix_day(year, month, day):
    max_day = calendar.monthrange(year, month)[1]
    if month == 2 and day in (28, max_day):
        return max_day
    return min(day, max_day)


def _shift_years(value, years):
    """``value`` moved by ``years`` years, clamped like ``relativedelta``."""
    year = value.year + years
    max_day = calendar.monthrange(year, value.month)[1]
    return date(year, value.month, min(value.day, max_day))


def odoo_fiscal_year(value, day, month):
    """Re-implementation of Odoo's ``get_fiscal_year(date, day, month)``."""
    date_to = value.replace(month=month, day=_fix_day(value.year, month, day))
    if value <= date_to:
        date_from = _shift_years(date_to, -1)
        date_from = date_from.replace(
            day=_fix_day(date_from.year, date_from.month, date_from.day)
        )
        date_from += timedelta(days=1)
    else:
        date_from = date_to + timedelta(days=1)
        date_to = _shift_years(date_to, 1)
        date_to = date_to.replace(
            day=_fix_day(date_to.year, date_to.month, date_to.day)
        )
    return date_from, date_to


def _days():
    value = FIRST_DAY
    while value <= LAST_DAY:
        yield value
        value += timedelta(days=1)


class TestFiscalYearAgainstOdoo(unittest.TestCase):

    def test_reference_matches_odoo_examples(self):
        """Spot checks of the reference itself (values given by Odoo 20.0)."""
        self.assertEqual(
            odoo_fiscal_year(date(2017, 12, 31), 31, 12),
            (date(2017, 1, 1), date(2017, 12, 31)),
        )
        self.assertEqual(
            odoo_fiscal_year(date(2024, 2, 29), 28, 2),
            (date(2023, 3, 1), date(2024, 2, 29)),
        )
        self.assertEqual(
            odoo_fiscal_year(date(2024, 3, 1), 29, 2),
            (date(2024, 3, 1), date(2025, 2, 28)),
        )

    def test_year_after_a_leap_year_starts_on_1_march(self):
        self.assertEqual(fiscal_year_start(date(2024, 6, 1), 29, 2), date(2024, 3, 1))
        self.assertEqual(fiscal_year_end(date(2024, 6, 1), 29, 2), date(2025, 2, 28))

    def test_29_february_closes_a_year_ending_28_february(self):
        self.assertEqual(fiscal_year_end(date(2024, 2, 29), 28, 2), date(2024, 2, 29))
        self.assertEqual(fiscal_year_start(date(2024, 2, 29), 28, 2), date(2023, 3, 1))
        self.assertEqual(fiscal_year_start(date(2024, 3, 1), 28, 2), date(2024, 3, 1))

    def test_every_day_matches_odoo(self):
        for day, month in YEAR_ENDS:
            with self.subTest(last_day=day, last_month=month):
                mismatches = []
                for value in _days():
                    expected = odoo_fiscal_year(value, day, month)
                    actual = (
                        fiscal_year_start(value, day, month),
                        fiscal_year_end(value, day, month),
                    )
                    if actual != expected:
                        mismatches.append((value, actual, expected))
                if mismatches:
                    self.fail(
                        "%d mismatch(es) (date, got, Odoo), first: %s"
                        % (len(mismatches), mismatches[:3])
                    )

    def test_fiscal_years_tile_without_gap_or_overlap(self):
        for day, month in YEAR_ENDS:
            with self.subTest(last_day=day, last_month=month):
                for value in _days():
                    start = fiscal_year_start(value, day, month)
                    end = fiscal_year_end(value, day, month)
                    self.assertTrue(start <= value <= end, (value, start, end))
                    following = value + timedelta(days=1)
                    if value == end:
                        self.assertEqual(
                            fiscal_year_start(following, day, month), following
                        )
                    else:
                        self.assertEqual(
                            fiscal_year_start(following, day, month), start
                        )
                        self.assertEqual(fiscal_year_end(following, day, month), end)


if __name__ == "__main__":
    unittest.main()
