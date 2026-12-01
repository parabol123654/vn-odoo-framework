# Implementation Plan: VN VAS modules — hardening V1

Source spec: SPEC.md

## Overview

Six small fixes from SPEC.md, each implemented test-first on 20.0 and ported
to 19.0 → 14.0 with the existing per-version API matrix. Work happens on
branches `vas-hardening-<version>`, cut from `vas-ci-closing-<version>` (which
still carries the unmerged `vn_account_asset` commit — Open Question 2,
approved). One commit per task per branch.

## Architecture Decisions

- **Fiscal-year fix stays in `vn_core.core.utils.dates`** (pure Python, plain
  unittest), so every caller (closing, B01 on 14/15, B09) gets it at once.
- **Notes lock reads the company's lock dates** (`fiscalyear_lock_date` on
  every version; also `hard_lock_date` where it exists) and refuses when the
  ledger is still open on the notes' end date (Open Question 1: refuse,
  approved). Unlocking is unchanged.
- **Loans in the revaluation default** come from the expression `341*`
  resolved with the existing `AccountExpression` parser, added to the current
  account-type defaults — no new setting.
- **S32 Excel** gets its own layout in `report/xlsx_layouts.py` (the shared
  `ledger` layout has no currency columns); the wizard selects it with
  `_xlsx_layout()` and the button returns to the view.
- **Tests for S10/S21** go into `l10n_vn_stock_reports/tests` and
  `l10n_vn_asset_reports/tests`, which are empty today.

## Task List

### Phase 1: Foundation and behaviour changes (riskiest first)

- [ ] **Task 1: Fiscal year ending 29 February** — `fiscal_year_start` /
  `fiscal_year_end` agree with Odoo's rule (`date_utils.get_fiscal_year`) for
  last day 29/2 and 28/2 across leap and non-leap years; no day in two years.
  - Acceptance: new domain tests compare both helpers day by day 2023–2030
    with an independent reference for (29,2), (28,2), (31,3), (30,6), (31,12);
    fail before, pass after.
  - Verify: domain suite on Python 3.8 and 3.12; Odoo suites (callers).
  - Files: `vn_core/core/utils/dates.py`, `vn_core/tests/test_calculators.py`
    (or a new `test_dates.py`), CHANGELOG.
  - Dependencies: none. Scope: S.
- [ ] **Task 2: Notes lock follows the ledger lock** — `vn.fs.note.action_lock`
  raises a UserError (Vietnamese translation) when the company's lock date is
  before the notes' `date_to`; locks normally once the year is locked.
  - Acceptance: Odoo test — lock refused with lock date unset / earlier; lock
    succeeds with lock date ≥ date_to; existing notes tests still pass (they
    set the lock date where they lock).
  - Verify: Odoo suites 14.0–20.0.
  - Files: `l10n_vn_vas_reports/models/vn_fs_note.py`,
    `l10n_vn_vas_reports/tests/test_fs_note.py`, `i18n/vi.po`, CHANGELOG.
  - Dependencies: none. Scope: S–M.
- [ ] **Task 3: Revaluation proposes loan accounts** — default `account_ids`
  also contains the company's accounts matching `341*`.
  - Acceptance: Odoo test — a company with a 341xxx account gets it in the
    wizard's defaults; an explicit `account_ids` still wins.
  - Verify: Odoo suites 14.0–20.0.
  - Files: `l10n_vn_vas_reports/wizard/fx_revaluation_wizard.py`,
    `l10n_vn_vas_reports/tests/test_fx.py`, CHANGELOG.
  - Dependencies: none. Scope: S.

### Checkpoint: Phase 1
- [ ] Domain + Odoo suites green on all seven branches; lint passes on added files.

### Phase 2: Feature gap and coverage

- [ ] **Task 4: S32-DN Excel export** — new xlsx layout with columns A–E,
  1–10 (rate, currency and VND amounts for movements and balances), opening /
  total / closing rows per group; "Export Excel" button back on the wizard.
  - Acceptance: Odoo test — export produces a workbook whose sheet has the
    form's column letters row and, for the test invoice, the currency amount
    and its VND value on the same row; domain test for the layout function if
    it is pure.
  - Verify: Odoo suites 14.0–20.0 (14.0: xlsxwriter version available).
  - Files: `l10n_vn_vas_reports/report/xlsx_layouts.py`,
    `l10n_vn_vas_reports/wizard/currency_ledger_wizard.py`,
    `views/currency_ledger_wizard_views.xml`, `tests/test_fx.py`, CHANGELOG.
  - Dependencies: none. Scope: M.
- [ ] **Task 5: Tests for S10/S21 signatures and B01 drill-down start** —
  `_form_preparer()` of the stock card wizard (layouts ledger/card/summary)
  and the asset report wizard (register/card/allocation) under TT200, TT99,
  TT133; `balance_sheet_wizard._drill_date_from()` with a fiscal year ending
  31 March.
  - Acceptance: tests pass now (behaviour already implemented); each would
    fail if the layout condition or the fiscal-year start regressed (checked
    by temporarily reverting the line).
  - Verify: Odoo suites 14.0–20.0.
  - Files: `l10n_vn_stock_reports/tests/{__init__,test_signature}.py`,
    `l10n_vn_asset_reports/tests/{__init__,test_signature}.py`,
    `l10n_vn_vas_reports/tests/test_fix_round.py`.
  - Dependencies: none. Scope: S.

### Phase 3: Documentation

- [ ] **Task 6: Docs match the code** — on 16.0–19.0 README, CHANGELOG,
  `vn_account_asset/README.rst` note and `static/description/index.html` note
  say the asset analysis report is left out too; CHANGELOG "Verified" lines no
  longer claim OCA's `account_asset_management`.
  - Acceptance: grep shows no remaining claim that contradicts the code.
  - Verify: domain suite (smoke), pre-commit on touched text files.
  - Files: README.md, CHANGELOG.md, `vn_account_asset/README.rst`,
    `vn_account_asset/static/description/index.html`.
  - Dependencies: none. Scope: XS.

- [ ] **Task 7: Contributor and repository files** (owner request,
  2026-12-01) — CONTRIBUTING.md, SECURITY.md, `.github/ISSUE_TEMPLATE/`
  (bug report, feature request, config.yml), `.github/pull_request_template.md`,
  `.github/CODEOWNERS`, `.github/dependabot.yml` (github-actions, weekly), README
  "Contributing" / "License" pointers. LICENSE (AGPL-3) unchanged.
  - Acceptance: files exist on all seven branches with branch-correct versions
    (Odoo/Python per branch); YAML files validate (dependabot schema, issue
    form schema); pre-commit passes on them; CONTRIBUTING's commands are the
    ones CI runs.
  - Verify: check-jsonschema on dependabot.yml and issue forms; pre-commit.
  - Files: CONTRIBUTING.md, SECURITY.md, .github/*, README.md.
  - Dependencies: none (Task 6 touches README too — commit separately).
    Scope: S (text only).

### Checkpoint: Complete
- [ ] All six stories of SPEC.md hold on 14.0–20.0
- [ ] Every task has tests that failed before (Tasks 1–4) or guard it (Task 5)
- [ ] Independent review of each task's diff before its commit
- [ ] Summary for the owner: commits per branch, push command, PRs to open

## Risks and Mitigations

| Risk | Impact | Mitigation |
|------|--------|------------|
| Task 2 blocks users who lock notes before locking the ledger | Med | Clear message saying which lock date to set; CHANGELOG entry; existing tests updated to set the lock date |
| Lock-date fields differ per version (hard lock 18+) | Med | Use `fiscalyear_lock_date` everywhere, add `hard_lock_date` only where the field exists; tested on every branch |
| xlsxwriter features differ on 14.0 | Low | Use only the writer helpers the existing layouts use |
| Task 1 changes dates for 28/2-ending companies | Low | Only edge cases (Feb year ends); Vietnamese fiscal years start on a quarter |

## Open Questions

None — both spec questions answered (refuse locking; build on
`vas-ci-closing-*`).
