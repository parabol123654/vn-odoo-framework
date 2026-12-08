# -*- coding: utf-8 -*-
# Target: Odoo 20.0 Community Edition
"""Đánh giá lại các khoản mục tiền tệ có gốc ngoại tệ cuối kỳ.

The difference is booked against 413 and its net transferred to 515 (gain)
or 635 (loss) in the same entry, so 413 ends the period at zero. The entry is
reversed the next day: Odoo computes the realised difference of a later
payment from the invoice's own rate, and keeping the revaluation would count
the same difference twice.
"""

from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.fields import Command

from odoo.addons.vn_core.domain.financial_statement.expression import (
    AccountExpression,
)
from odoo.addons.vn_core.domain.ledger.calculators.revaluation import (
    PAYABLE, RECEIVABLE, RevaluationCalculator,
)

SIDES = {'asset_receivable': RECEIVABLE, 'liability_payable': PAYABLE}
# Vay và nợ thuê tài chính (TK 341): foreign-currency loans.
LOAN_EXPRESSION = '341*'
ACCOUNT_DOMAIN = "[('company_id', '=', company_id)]"


class VnFxRevaluationWizard(models.TransientModel):
    _name = 'vn.fx.revaluation.wizard'
    _description = 'Foreign Currency Revaluation'
    _check_company_auto = True

    company_id = fields.Many2one(
        'res.company', required=True, default=lambda self: self.env.company)
    date = fields.Date(required=True, default=fields.Date.context_today)
    # Everything below follows company_id: picking another company on the
    # form must not post its balances with this company's journal and
    # accounts. One compute per field, so a value given at creation stops
    # only its own compute.
    journal_id = fields.Many2one(
        'account.journal', required=True, check_company=True,
        domain="[('type', '=', 'general'), ('company_id', 'parent_of', company_id)]",
        compute='_compute_journal_id', store=True, readonly=False,
        precompute=True)
    account_ids = fields.Many2many(
        'account.account', string='Accounts', required=True,
        check_company=True, domain=ACCOUNT_DOMAIN,
        compute='_compute_account_ids', store=True, readonly=False,
        precompute=True,
        help="Monetary items only: cash, bank, receivables, payables, loans.")
    revaluation_account_id = fields.Many2one(
        'account.account', string='Exchange difference account (413)',
        required=True, check_company=True, domain=ACCOUNT_DOMAIN,
        compute='_compute_revaluation_account_id', store=True,
        readonly=False, precompute=True)
    gain_account_id = fields.Many2one(
        'account.account', string='Gain account (515)', required=True,
        check_company=True, domain=ACCOUNT_DOMAIN,
        compute='_compute_gain_account_id', store=True, readonly=False,
        precompute=True)
    loss_account_id = fields.Many2one(
        'account.account', string='Loss account (635)', required=True,
        check_company=True, domain=ACCOUNT_DOMAIN,
        compute='_compute_loss_account_id', store=True, readonly=False,
        precompute=True)
    rate_ids = fields.One2many('vn.fx.revaluation.rate', 'wizard_id',
                               string='Closing rates')

    @api.depends('company_id')
    def _compute_journal_id(self):
        for wizard in self:
            wizard.journal_id = wizard.company_id.currency_exchange_journal_id

    @api.depends('company_id')
    def _compute_account_ids(self):
        for wizard in self:
            wizard.account_ids = wizard.with_company(
                wizard.company_id)._default_accounts()

    @api.depends('company_id')
    def _compute_revaluation_account_id(self):
        for wizard in self:
            wizard.revaluation_account_id = wizard.with_company(
                wizard.company_id)._default_413()

    @api.depends('company_id')
    def _compute_gain_account_id(self):
        for wizard in self:
            wizard.gain_account_id = \
                wizard.company_id.income_currency_exchange_account_id

    @api.depends('company_id')
    def _compute_loss_account_id(self):
        for wizard in self:
            wizard.loss_account_id = \
                wizard.company_id.expense_currency_exchange_account_id

    @api.model
    def _default_accounts(self):
        """Cash, bank, receivables and payables by type, plus loans by code.

        Foreign-currency loans are monetary items under VAS, but no account
        type marks them: l10n_vn types 341 as a payable or a plain liability
        depending on the version, so they are picked by code as well.
        """
        accounts = self.env['account.account']
        company = [('company_id', '=', self.env.company.id)]
        loans = AccountExpression.resolve(LOAN_EXPRESSION,
                                          accounts.search(company))
        return accounts.search(company + [
            ('account_type', 'in', ('asset_cash', 'asset_receivable',
                                    'liability_payable')),
        ]) | accounts.browse([a.id for a in loans])

    @api.model
    def _default_413(self):
        accounts = self.env['account.account']
        for pattern in ('4131%', '413%'):
            account = accounts.search([
                ('company_id', '=', self.env.company.id),
                ('code', '=like', pattern)], limit=1)
            if account:
                return account
        return accounts

    # ------------------------------------------------------------------
    def _balances(self, accounts):
        company = self.company_id
        groups = self.env['account.move.line'].read_group(
            [('company_id', '=', company.id),
             ('account_id', 'in', accounts.ids),
             ('currency_id', '!=', company.currency_id.id),
             ('parent_state', '=', 'posted'),
             ('date', '<=', self.date)],
            ['amount_currency:sum', 'balance:sum'],
            ['account_id', 'partner_id', 'currency_id'], lazy=False)
        return {(row['account_id'][0],
                 row['partner_id'][0] if row['partner_id'] else None,
                 row['currency_id'][0]):
                (row['amount_currency'], row['balance'])
                for row in groups}

    def _check_deprecated(self):
        """Refuse while a deprecated monetary account holds a foreign balance.

        Odoo's own error names one account only.
        """
        company = self.company_id
        accounts = self.with_company(company)._default_accounts()
        deprecated = accounts.filtered('deprecated')
        sides = {a.id: SIDES[a.account_type] for a in deprecated
                 if a.account_type in SIDES}
        currencies = self.env['res.currency']
        held = {key[0] for key, (fx, balance) in self._balances(deprecated).items()
                if fx * sides.get(key[0], 0) >= 0
                and (not currencies.browse(key[2]).is_zero(fx)
                     or not company.currency_id.is_zero(balance))}
        deprecated = deprecated.filtered(lambda a: a.id in held)
        if deprecated:
            raise UserError(_(
                "Deprecated accounts still hold a foreign-currency balance: %s; "
                "reactivate them to revalue.",
                ', '.join(deprecated.mapped('code'))))

    def _reopen(self):
        return {'type': 'ir.actions.act_window', 'res_model': self._name,
                'res_id': self.id, 'view_mode': 'form', 'target': 'new'}

    def action_load_rates(self):
        """One line per currency held, at Odoo's rate for the date."""
        self.ensure_one()
        company = self.company_id
        currencies = self.env['res.currency'].browse(
            sorted({key[2] for key in self._balances(self.account_ids)}))
        self.rate_ids = [Command.clear()] + [
            Command.create({
                'currency_id': currency.id,
                'rate': currency._convert(1.0, company.currency_id, company,
                                          self.date, round=False)})
            for currency in currencies]
        return self._reopen()

    def action_post(self):
        self.ensure_one()
        return self.with_company(self.company_id)._post()

    def _post(self):
        self._check_deprecated()
        rates = {line.currency_id.id: line.rate for line in self.rate_ids}
        balances = self._balances(self.account_ids)
        missing = {key[2] for key in balances} - set(rates)
        if missing:
            raise UserError(_("Load the closing rates first: no rate for %s.")
                            % ', '.join(self.env['res.currency'].browse(
                                sorted(missing)).mapped('name')))
        differences = RevaluationCalculator.differences(
            balances, rates, self.company_id.currency_id.rounding,
            {a.id: SIDES[a.account_type] for a in self.account_ids
             if a.account_type in SIDES})
        if not differences:
            raise UserError(_("Every balance is already at the closing rate."))

        label = _('Exchange rate revaluation %s') % self.date
        total = sum(differences.values())
        result_account = self.gain_account_id if total > 0 else self.loss_account_id
        line_ids = [
            Command.create({
                'account_id': account_id, 'partner_id': partner_id,
                'currency_id': currency_id, 'amount_currency': 0.0,
                'balance': difference, 'name': label})
            for (account_id, partner_id, currency_id), difference
            in differences.items()
        ] + [
            Command.create({'account_id': self.revaluation_account_id.id,
                            'balance': -total, 'name': label}),
            Command.create({'account_id': self.revaluation_account_id.id,
                            'balance': total,
                            'name': _('Net exchange difference transferred')}),
            Command.create({'account_id': result_account.id,
                            'balance': -total,
                            'name': _('Net exchange difference transferred')}),
        ]
        move = self.env['account.move'].create({
            'move_type': 'entry', 'date': self.date,
            'journal_id': self.journal_id.id, 'ref': label,
            'line_ids': line_ids,
        })
        move.action_post()
        move._reverse_moves([{
            'date': self.date + timedelta(days=1),
            'ref': _('Reversal of %s') % label,
        }], cancel=True)
        return {'type': 'ir.actions.act_window', 'res_model': 'account.move',
                'res_id': move.id, 'view_mode': 'form'}


class VnFxRevaluationRate(models.TransientModel):
    _name = 'vn.fx.revaluation.rate'
    _description = 'Foreign Currency Revaluation Rate'

    wizard_id = fields.Many2one('vn.fx.revaluation.wizard', required=True,
                                ondelete='cascade')
    currency_id = fields.Many2one('res.currency', required=True)
    rate = fields.Float(
        string='Closing rate', digits=(16, 6), required=True,
        help="Company currency per one unit, e.g. the bank's average transfer "
             "rate on the closing date.")

    @api.constrains('rate')
    def _check_rate(self):
        # A Float of 0 passes required=True, and would revalue every balance
        # of the currency to nothing.
        if any(line.rate <= 0 for line in self):
            raise ValidationError(_("A closing rate must be greater than 0."))
