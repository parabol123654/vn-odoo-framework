# -*- coding: utf-8 -*-
# Target: Odoo 20.0 Community Edition
"""Foreign-currency ledger (S32-DN) and period-end revaluation."""

from datetime import date

from odoo.exceptions import UserError, ValidationError
from odoo.fields import Command
from odoo.tests import tagged
from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged('post_install', '-at_install')
class TestFx(AccountTestInvoicingCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # 1 EUR = 2 company units in January, 4 from mid-June.
        cls.eur = cls.env.ref('base.EUR')
        cls.eur.active = True
        cls.eur.rate_ids.unlink()
        cls.env['res.currency.rate'].create([
            {'name': day, 'rate': rate, 'currency_id': cls.eur.id,
             'company_id': cls.env.company.id}
            for day, rate in (('2026-01-01', 0.5), ('2026-06-15', 0.25))])
        cls.invoice = cls.init_invoice(
            'out_invoice', amounts=[100.0], currency=cls.eur,
            invoice_date='2026-01-15', post=True)
        cls.receivable = cls.company_data['default_account_receivable']
        # init_invoice adds the default sales tax on this version.
        cls.total = cls.invoice.amount_total
        cls.account_413 = cls.env['account.account'].create({
            'code': '413100', 'name': 'Chênh lệch tỷ giá',
            'user_type_id': cls.env.ref(
                'account.data_account_type_current_liabilities').id})

    def _receivable_balance(self, at):
        lines = self.env['account.move.line'].search([
            ('account_id', '=', self.receivable.id),
            ('parent_state', '=', 'posted'), ('date', '<=', at)])
        return sum(lines.mapped('balance'))

    def _fx_entry(self, account, amount_currency, when):
        """Post ``amount_currency`` EUR on ``account`` at January's rate."""
        balance = 2 * amount_currency
        move = self.env['account.move'].create({
            'move_type': 'entry', 'date': when,
            'journal_id': self.company_data['default_journal_misc'].id,
            'line_ids': [
                Command.create({
                    'account_id': account.id, 'name': 'test',
                    'currency_id': self.eur.id,
                    'amount_currency': amount_currency,
                    'debit': max(balance, 0.0),
                    'credit': max(-balance, 0.0)}),
                Command.create({
                    'account_id':
                        self.company_data['default_account_revenue'].id,
                    'name': 'test',
                    'debit': max(-balance, 0.0),
                    'credit': max(balance, 0.0)}),
            ]})
        move.action_post()
        return move

    def _other_receivable(self):
        return self.env['account.account'].create({
            'code': '131200', 'name': 'Phải thu khách hàng ngoại tệ',
            'user_type_id': self.env.ref(
                'account.data_account_type_receivable').id,
            'reconcile': True})

    def _revaluation_wizard(self):
        wizard = self.env['vn.fx.revaluation.wizard'].create({
            'date': '2026-06-30',
            'revaluation_account_id': self.account_413.id})
        wizard.action_load_rates()
        return wizard

    def test_currency_ledger_shows_both_amounts(self):
        wizard = self.env['vn.currency.ledger.wizard'].create({
            'date_from': '2026-01-01', 'date_to': '2026-03-31',
            'foreign_currency_id': self.eur.id})
        group = wizard._build_report().groups[0]
        self.assertEqual(group.closing_currency, self.total)
        self.assertEqual(group.group.closing.balance, 2 * self.total)
        self.assertEqual(group.lines[0].rate, 2.0)
        self.assertIn('S32-DN', wizard.get_report_html())

    def test_revaluation_books_the_gain_and_reverses_next_day(self):
        wizard = self.env['vn.fx.revaluation.wizard'].create({
            'date': '2026-06-30', 'account_ids': [(6, 0, self.receivable.ids)],
            'revaluation_account_id': self.account_413.id})
        wizard.action_load_rates()
        self.assertEqual(wizard.rate_ids.rate, 4.0)

        move = self.env['account.move'].browse(wizard.action_post()['res_id'])
        gain = self.env.company.income_currency_exchange_account_id
        self.assertEqual(move.state, 'posted')
        self.assertEqual(sum(move.line_ids.filtered(
            lambda l: l.account_id == gain).mapped('balance')), -2 * self.total)
        self.assertEqual(sum(move.line_ids.filtered(
            lambda l: l.account_id == self.account_413).mapped('balance')), 0.0)

        self.assertEqual(self._receivable_balance(date(2026, 6, 30)), 4 * self.total)
        self.assertEqual(self._receivable_balance(date(2026, 7, 1)), 2 * self.total)
        reversal = self.env['account.move'].search(
            [('reversed_entry_id', '=', move.id)])
        self.assertEqual(reversal.date, date(2026, 7, 1))

    def test_revaluation_follows_the_chosen_company(self):
        other = self.company_data_2
        company = other['company']
        wizard = self.env['vn.fx.revaluation.wizard'].create({
            'company_id': company.id,
            'revaluation_account_id': self.env['account.account'].create({
                'code': '413100', 'name': 'Chênh lệch tỷ giá',
                'user_type_id': self.env.ref(
                    'account.data_account_type_current_liabilities').id,
                'company_id': company.id}).id})
        self.assertEqual(wizard.journal_id,
                         company.currency_exchange_journal_id)
        self.assertEqual(wizard.gain_account_id,
                         company.income_currency_exchange_account_id)
        self.assertEqual(wizard.loss_account_id,
                         company.expense_currency_exchange_account_id)
        self.assertIn(other['default_account_receivable'], wizard.account_ids)
        self.assertNotIn(self.receivable, wizard.account_ids)

    def test_revaluation_refuses_a_zero_rate(self):
        wizard = self._revaluation_wizard()
        with self.assertRaises(ValidationError):
            wizard.rate_ids.rate = 0.0

    def test_revaluation_proposes_loan_accounts(self):
        # Foreign-currency loans (341) are monetary items under VAS. l10n_vn
        # types 3411x as payable on 18+, the other 341 accounts (and all of
        # them before 18) as plain liabilities: cover both.
        Account = self.env['account.account']
        loan = Account.create({
            'code': '341200', 'name': 'Vay ngoại tệ dài hạn',
            'user_type_id': self.env.ref(
                'account.data_account_type_non_current_liabilities').id})
        payable_loan = Account.create({
            'code': '341100', 'name': 'Vay ngoại tệ ngắn hạn',
            'user_type_id': self.env.ref(
                'account.data_account_type_payable').id,
            'reconcile': True})
        Wizard = self.env['vn.fx.revaluation.wizard']
        wizard = Wizard.create({'revaluation_account_id': self.account_413.id})
        self.assertIn(loan, wizard.account_ids)
        self.assertIn(payable_loan, wizard.account_ids)
        self.assertIn(self.receivable, wizard.account_ids)
        self.assertNotIn(self.account_413, wizard.account_ids)

        explicit = Wizard.create({
            'account_ids': [Command.set(self.receivable.ids)],
            'revaluation_account_id': self.account_413.id})
        self.assertEqual(explicit.account_ids, self.receivable)

    def test_revaluation_refuses_deprecated_account_with_a_foreign_balance(self):
        # Refused up front with every account named: Odoo's own
        # deprecated-account error names one account only.
        account = self._other_receivable()
        self._fx_entry(account, 50.0, '2026-02-01')
        account.deprecated = True
        wizard = self._revaluation_wizard()
        with self.assertRaisesRegex(UserError, 'Deprecated accounts .*131200'):
            wizard.action_post()

    def test_revaluation_ignores_deprecated_account_at_zero(self):
        account = self._other_receivable()
        self._fx_entry(account, 50.0, '2026-02-01')
        self._fx_entry(account, -50.0, '2026-02-02')
        account.deprecated = True
        wizard = self._revaluation_wizard()
        move = self.env['account.move'].browse(wizard.action_post()['res_id'])
        self.assertEqual(move.state, 'posted')

    def test_revaluation_ignores_deprecated_advance(self):
        # A credit on a receivable is an advance, which is not revalued.
        account = self._other_receivable()
        self._fx_entry(account, -50.0, '2026-02-01')
        account.deprecated = True
        wizard = self._revaluation_wizard()
        move = self.env['account.move'].browse(wizard.action_post()['res_id'])
        self.assertEqual(move.state, 'posted')
