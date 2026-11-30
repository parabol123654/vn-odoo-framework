# Spec: VN VAS modules — hardening V1

Status: approved (2026-12-01) — Open Questions answered: refuse locking;
build on `vas-ci-closing-<version>`.

## Objective

Close the known gaps left by the last rounds of work (CI, period-end closing,
foreign-currency books, asset module rename), on every maintained branch
(14.0 – 20.0), without adding new statutory forms. Users are Vietnamese
accountants running these modules on Odoo Community; success means fewer
wrong figures and fewer silent surprises, each fix covered by a test that
fails before it and passes after.

Source of the backlog: review findings and follow-ups recorded during the
previous rounds (fiscal-year helper, untested signature paths, revaluation
defaults, missing Excel export, notes lock), not new requirements.

User stories / acceptance:

1. **Fiscal year ending 29 February.** `vn_core.core.utils.dates.fiscal_year_start`
   / `fiscal_year_end` agree with Odoo's own fiscal-year rule for a year ending
   on 29 Feb (and 28 Feb in leap years): no day belongs to two fiscal years.
2. **Notes lock follows the ledger lock.** Locking the B09 notes of a year is
   refused, with a clear message, while the company's ledger for that year is
   still open (fiscal-year lock date before the notes' end date). *See Open
   Question 1.*
3. **Revaluation covers loans by default.** The foreign-currency revaluation
   wizard proposes, besides cash/bank/receivable/payable accounts, the
   company's loan accounts (expression `341*`), since foreign-currency loans
   are monetary items under VAS.
4. **S32-DN exports to Excel.** The foreign-currency partner ledger has the
   "Export Excel" button again, with the same columns as the printed form
   (A–E, 1–10) and the currency amounts beside the converted ones.
5. **Signature paths tested.** The stock ledger (S10) and asset register (S21)
   signature rule ("Người ghi sổ" under TT200/TT99, "Người lập biểu" under
   TT133) and the balance-sheet drill-down start date are covered by tests.
6. **Docs say what the code does.** README / CHANGELOG / module notes state
   that on 16.0–19.0 the vendored asset module also leaves out OCA's asset
   analysis report, and the CHANGELOG "Verified" lines no longer claim OCA's
   module.

7. **Project files for contributors** (owner request, 2026-12-01): every
   branch has a CONTRIBUTING.md (how to set up, run the two test suites, lint,
   branch/commit/PR conventions, porting across 14.0–20.0), a SECURITY.md,
   issue and pull request templates, CODEOWNERS, and Dependabot keeping the
   GitHub Actions versions current. The existing LICENSE (AGPL-3) stays; the
   README points to it and to CONTRIBUTING.

## Tech Stack

Odoo Community 14.0 – 20.0 (one git branch each), Python 3.8 – 3.12,
PostgreSQL 16. Modules: `vn_core` (pure-Python engines + Odoo glue),
`l10n_vn_vas_reports`, `l10n_vn_stock_reports`, `l10n_vn_mrp_reports`,
`l10n_vn_asset_reports`, vendored `vn_account_asset` (OCA, AGPL-3).

## Commands

```
Domain tests (no Odoo):  python3 -I tools/run_domain_tests.py
Odoo tests (per branch): odoo-bin --addons-path=<odoo>/addons,<repo> -d <db> \
    -i vn_core,l10n_vn_vas_reports,l10n_vn_stock_reports,l10n_vn_mrp_reports,vn_account_asset,l10n_vn_asset_reports \
    --test-enable --test-tags /vn_core,/l10n_vn_vas_reports,/l10n_vn_stock_reports,/l10n_vn_mrp_reports,/vn_account_asset,/l10n_vn_asset_reports \
    --stop-after-init --log-level=test
Lint (files a change adds): pre-commit run --files <added files>
CI: .github/workflows/ci.yml (same three jobs on every branch)
```

## Project Structure

```
vn_core/core, domain, dto   → pure Python, no Odoo import; tests in vn_core/tests (plain unittest)
vn_core/infrastructure      → ORM/SQL repositories
l10n_vn_vas_reports/        → wizards, QWeb templates, xlsx layouts, mappings, tests (Odoo)
l10n_vn_stock_reports/, l10n_vn_mrp_reports/, l10n_vn_asset_reports/ → domain reports
vn_account_asset/           → vendored OCA code (not reformatted, excluded from lint)
tools/run_domain_tests.py   → runner for the plain-unittest suite
```

## Code Style

Follow the surrounding file. New files: black 24.10 / isort 5.13 / flake8 /
pylint-odoo (`.pylintrc`). Docstrings explain *why*. Statutory Vietnamese
wording is hard-coded in templates; UI strings go through `_()` with lazy
arguments and get a `vi.po` entry with its reference lines:

```python
raise UserError(
    _(
        "Nothing to transfer: every revenue and expense account is "
        "already at zero on %s.",
        self._date_label(),
    )
)
```

## Testing Strategy

- Pure logic → `vn_core/tests` (unittest, run by `tools/run_domain_tests.py`).
- ORM / wizard behaviour → module `tests/` (`AccountTestInvoicingCommon`,
  `post_install`), one file per feature.
- Each task: a failing test first, then the fix; full domain + Odoo suites on a
  fresh database of every branch it touches before its commit.
- Ports to 14.0–19.0 adapt only the API (see the porting matrix used so far:
  company_id/company_ids, account_type/internal_type, read_group, views).

## Boundaries

- **Always:** test-first; one commit per task per branch; same behaviour on all
  seven branches unless the Odoo version makes it impossible (then say so);
  Vietnamese translation for every new UI string.
- **Ask first:** changing a published statement mapping or its figures;
  anything that changes posted accounting entries of existing users; adding a
  dependency; editing vendored `vn_account_asset` code.
- **Never:** push or open PRs on the owner's behalf; touch credentials;
  reformat legacy files wholesale; weaken a test to make it pass.

## Success Criteria

- Stories 1–6 hold on 14.0 – 20.0, each with at least one test that failed
  before the change.
- Domain suite and the Odoo suite (all six modules) pass on a fresh database of
  every branch; pre-commit passes on the files each commit adds.
- No change to the figures of the existing statement tests.

## Out of Scope (Deferred)

- HTKK/eTax XML export of 01/GTGT — needs a real exported XML to copy the
  schema from.
- Phụ lục giảm thuế GTGT (8% appendix) — needs the official appendix form.
- New books S33-DN, S14-DNN (TT133 FX book) — new statutory forms, need form
  research.
- TT99 chart of accounts template — large legal mapping; separate spec.
- 242 prepaid-expense allocation — first check whether `vn_account_asset`
  expense profiles already cover it.
- TT200 buying/selling rate split in the revaluation — TT99 uses one rate;
  only matters for TT200-era years.
- Cleaning stale entries from the vendored `vi.po` — harmless, vendored file.
- Multi-company tests for the closing wizard.

## Open Questions

1. **Notes lock vs ledger lock (story 2):** refuse locking the notes while the
   year is open in the ledger (recommended), or only warn?
2. **Base branch:** build on `vas-ci-closing-<version>` (which still carries
   the unmerged `vn_account_asset` commit — so the PRs land both), or wait
   until that commit is merged and branch from `<version>`? Recommended: build
   on top, open the pending PRs first.
