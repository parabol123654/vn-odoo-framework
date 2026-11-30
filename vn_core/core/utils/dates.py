# -*- coding: utf-8 -*-
"""Date helpers, including fiscal-year arithmetic.

The fiscal-year rule matters for opening balances: a P&L account's opening
balance resets at the start of its company's fiscal year, while a balance-sheet
account accumulates from inception. That rule is business logic, so it lives in
the Domain rather than in ``res.company.compute_fiscalyear_dates``.
"""

import calendar
from datetime import date, timedelta


def _clamped(year, month, day):
    """Build a date, clamping ``day`` to the last day of that month."""
    return date(year, month, min(day, calendar.monthrange(year, month)[1]))


def _year_end(year, last_day, last_month):
    """Fiscal year end in ``year``, by Odoo's ``date_utils.get_fiscal_year``
    rule: in February a last day of 28 or 29 means the last day of the month."""
    if last_month == 2 and last_day in (28, 29):
        last_day = 29
    return _clamped(year, last_month, last_day)


def fiscal_year_end(date_ref, last_day=31, last_month=12):
    """Last day of the fiscal year containing ``date_ref``."""
    candidate = _year_end(date_ref.year, last_day, last_month)
    if date_ref <= candidate:
        return candidate
    return _year_end(date_ref.year + 1, last_day, last_month)


def fiscal_year_start(date_ref, last_day=31, last_month=12):
    """First day of the fiscal year containing ``date_ref``."""
    end = fiscal_year_end(date_ref, last_day, last_month)
    previous = _year_end(end.year - 1, last_day, last_month)
    return previous + timedelta(days=1)


def day_before(value):
    return value - timedelta(days=1)
