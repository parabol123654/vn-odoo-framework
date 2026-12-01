# Contributing

This repository holds Odoo Community modules for Vietnamese statutory
accounting under the Vietnamese Accounting Standards (VAS): accounting books,
financial statements, notes and VAT returns under Circulars 99/2025 (TT99),
200/2014 (TT200) and 133/2016 (TT133), plus inventory, production cost and
fixed asset books. Bug reports, fixes and ports are welcome. This file
describes how the project works today; it is not a promise of response times.

## Branches

There is one branch per Odoo version: `14.0`, `15.0`, `16.0`, `17.0`, `18.0`,
`19.0` and `20.0` (the default branch). This copy belongs to **14.0**, for Odoo
14.0. Cut a topic branch from the version branch and open the pull request
against that same branch.

## Development setup

CI runs the tests of this branch on `ubuntu-22.04` with Python 3.8 and
PostgreSQL 16. The commands below are CI's, with the same layout: Odoo 14.0
Community in `odoo/` and this repository in `addons/`, side by side. Run the
`pip` lines with Python 3.8 (for example in a virtual environment), and have
a PostgreSQL role that may create databases.

```bash
sudo apt-get update -q
sudo apt-get install -y -q --no-install-recommends \
  build-essential libldap2-dev libsasl2-dev libpq-dev \
  libxml2-dev libxslt1-dev libjpeg-dev zlib1g-dev libffi-dev \
  postgresql-client
git clone --depth 1 -b 14.0 https://github.com/odoo/odoo.git odoo
git clone -b 14.0 https://github.com/parabol123654/vn-odoo-framework.git addons
# Odoo 14.0 imports pkg_resources, gone from setuptools 81+.
python -m pip install --upgrade pip wheel "setuptools<81"
python -m pip install -r odoo/requirements.txt
```

Every module is a folder at the root of this repository, so the repository
root goes on the addons path next to Odoo's own addons:
`--addons-path="$PWD/odoo/addons,$PWD/addons"`.

## Tests

CI (`.github/workflows/ci.yml`) runs two suites on every push and pull request
to `14.0`. Run both before opening a pull request.

**Domain tests**, no Odoo and no database. The engines in `vn_core` (`core`,
`domain`, `dto`) do not import Odoo; their tests are plain `unittest` cases,
which Odoo's test runner does not collect:

```bash
python3 -I tools/run_domain_tests.py --verbose
```

Test files that import `odoo` are skipped there; they run in the Odoo suite.

**Odoo tests**: install the six modules on a new, empty database and run
their tests. This is the command CI runs, from the folder that holds `odoo/`
and `addons/` (add `--db_host`, `--db_user`, `--db_password` for your
PostgreSQL):

```bash
python odoo/odoo-bin \
    --addons-path="$PWD/odoo/addons,$PWD/addons" \
    -d ci -i vn_core,l10n_vn_vas_reports,l10n_vn_stock_reports,l10n_vn_mrp_reports,vn_account_asset,l10n_vn_asset_reports \
    --test-enable \
    --test-tags /vn_core,/l10n_vn_vas_reports,/l10n_vn_stock_reports,/l10n_vn_mrp_reports,/vn_account_asset,/l10n_vn_asset_reports \
    --stop-after-init --log-level=test
```

CI fails when `odoo-bin` exits non-zero, when the log has any `ERROR` or
`CRITICAL` line, or when the test summary line is missing, reports failures
or errors, or reports 0 tests. Check your log for the same things.
On 14.0 one ERROR line is expected and ignored by CI:
`l10n_generic_coa`'s demo data logs
`odoo.sql_db: bad query: INSERT INTO "account_bank_statement"`, and
Odoo then installs that module without demo data.

Where tests go:

- pure logic: `vn_core/tests`, plain `unittest`, no `odoo` import;
- ORM, wizard and report behaviour: the module's `tests/` folder, one file
  per feature, `@tagged("post_install", "-at_install")`, usually on top of
  `AccountTestInvoicingCommon`.

A fix comes with a test that fails without it.

## Lint

CI's lint job runs on Python 3.12 on every branch, whatever Python the tests
use. Install pre-commit with Python 3.12, outside the branch's Odoo
environment, for example with pipx:

```bash
pipx install --python python3.12 pre-commit
pre-commit install
```

`.pre-commit-config.yaml` checks trailing whitespace, end of file, LF line
endings, XML and YAML syntax and leftover merge conflict markers, then runs
black 24.10, isort 5.13, flake8 and pylint-odoo (with `.pylintrc`). CI runs
the hooks only on the files a change **adds**, like this:

```bash
git diff -z --name-only --diff-filter=A origin/14.0...HEAD \
    | xargs -0 -r pre-commit run --files
```

Files you add must pass every hook. Most existing files predate the
formatter: do not reformat them. `pre-commit install` checks every staged
file, so a commit that only edits old files may need
`SKIP=trailing-whitespace,end-of-file-fixer,black,isort,flake8,pylint_odoo git commit`
to keep the diff to your change.

`vn_account_asset/` is OCA's `account_asset_management` (AGPL-3), vendored
and renamed. It keeps its upstream formatting and is excluded from the hooks.
Fix bugs there upstream in
[OCA/account-financial-tools](https://github.com/OCA/account-financial-tools)
when they also exist in OCA's module; keep local changes minimal, and open an
issue before changing it.

## Conventions

- **Commits**: one logical change per commit, subject starting with an OCA tag:
  `[ADD]` new feature or module, `[FIX]` bug fix, `[IMP]` improvement,
  `[DOC]` documentation only. Ports to older branches end the subject with
  the version, e.g. `[FIX] Book signatures per circular (14.0)`.
- **CHANGELOG.md**: every user-visible change gets a line under
  `## [Unreleased]`, in the Added, Changed or Fixed section
  ([Keep a Changelog](https://keepachangelog.com/en/1.1.0/)).
- **Translations**: user interface strings (fields, views, menus, messages)
  are English in the code and get a Vietnamese translation in the module's
  `i18n/vi.po`, with their `#:` reference lines. Messages go through `_()`
  with their arguments passed to `_()`, not formatted beforehand:
  `_("Nothing to transfer on %s.", date_label)`.
- **Statutory wording** (form names, column headings, signature labels as the
  circular prints them) is Vietnamese, hard-coded in the QWeb templates, not
  translated.
- **Docstrings and comments explain why**: the circular's rule, the Odoo
  behaviour being worked around, not what the next line does.
- **Pure logic lives in `vn_core`** (`core`, `domain`, `dto`) without any Odoo
  import, so it can be tested with plain `unittest`; database access belongs
  to `vn_core/infrastructure` and the report modules.
- Follow the style of the file you edit.

## Porting across 14.0 – 20.0

A change belongs on every branch where it applies, with the same behaviour,
unless the Odoo version makes that impossible (then say so in the pull
request).

1. Make the change on `20.0` first, with its tests.
2. Port it down, 19.0 to 14.0: one commit and one pull request per branch,
   subject ending in `(<version>)`.
3. Adapt only the API, and run both suites on each branch. Differences met
   so far:

| Branch | Python in CI | Account type | Account company | Grouped read | List view | Conditional attributes |
| --- | --- | --- | --- | --- | --- | --- |
| 14.0 | 3.8 | `user_type_id`, `internal_type` | `company_id` | `read_group` | `<tree>` | `attrs` |
| 15.0 | 3.9 | `user_type_id`, `internal_type` | `company_id` | `read_group` | `<tree>` | `attrs` |
| 16.0 | 3.10 | `account_type` | `company_id` | `read_group` | `<tree>` | `attrs` |
| 17.0 | 3.11 | `account_type` | `company_id` | `_read_group` | `<tree>` | `invisible="..."` |
| 18.0 | 3.12 | `account_type` | `company_ids` | `_read_group` | `<list>` | `invisible="..."` |
| 19.0 | 3.12 | `account_type` | `company_ids` | `_read_group` | `<list>` | `invisible="..."` |
| 20.0 | 3.12 | `account_type` | `company_ids` | `_read_group` | `<list>` | `invisible="..."` |

The domain code has to run on the oldest Python of the branches it is ported
to (3.8 on 14.0).

## Pull requests

- Target the version branch, one topic per pull request.
- Fill in the template: what and why, the branches concerned, and the
  checklist (tests, both suites green, lint on added files, CHANGELOG,
  `vi.po`, ports).
- CI must pass. `.github/CODEOWNERS` requests the maintainer's review.
- Report bugs and request features with the issue forms; report security
  problems by email, not in an issue, as described in
  [SECURITY.md](SECURITY.md).
- The issue forms, `.github/ISSUE_TEMPLATE/config.yml` and
  `.github/dependabot.yml` take effect only from the default branch, 20.0;
  keep them identical on every branch. Dependabot opens one grouped pull
  request per branch per week, and its titles lack the `(<version>)` suffix.

## License

The modules are licensed under the GNU Affero General Public License v3
([LICENSE](LICENSE); `AGPL-3` in each manifest). By contributing you agree
that your contribution is distributed under the same licence. The vendored
`vn_account_asset` keeps its original authors' copyright and AGPL-3 licence.
