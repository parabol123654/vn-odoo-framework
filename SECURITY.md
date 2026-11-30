# Security policy

## Supported versions

Each Odoo version has its own branch. Security fixes are made on every
maintained branch the problem affects.

| Branch | Odoo | Supported |
| --- | --- | --- |
| 20.0 | 20.0 Community | Yes |
| 19.0 | 19.0 Community | Yes |
| 18.0 | 18.0 Community | Yes |
| 17.0 | 17.0 Community | Yes |
| 16.0 | 16.0 Community | Yes |
| 15.0 | 15.0 Community | Yes |
| 14.0 | 14.0 Community | Yes |

## Reporting a vulnerability

Please do not report security problems in a public issue, pull request or
discussion.

GitHub's private vulnerability reporting is not enabled on this repository
yet. Send the report by email to the maintainer at
**parabol123654@gmail.com**, the support address published in the README.
Include:

- the branch (Odoo version) and module;
- what an attacker can do, and which access rights they need;
- steps to reproduce, ideally on a fresh database with demo data;
- a suggested fix, if you have one.

If a **Report a vulnerability** button appears on the repository's
**Security** tab, you can use it instead; a report made there is visible only
to you and the repository's maintainers.

If you cannot use either, open an issue that says only that you have a
security report and asks for a private channel, without any details.

## Scope

In scope: the code in this repository, on any supported branch:

- the modules `vn_core`, `l10n_vn_vas_reports`, `l10n_vn_stock_reports`,
  `l10n_vn_mrp_reports`, `l10n_vn_asset_reports` and `vn_account_asset`
  (this repository's copy);
- for example: users reading or changing another company's data or reports
  past Odoo's access rights and record rules, SQL injection in report queries,
  code execution through account expressions or statement formulas (they are
  parsed, never passed to `eval`), script injection in the report viewer or
  the QWeb templates;
- the CI workflow in `.github/workflows/`.

Out of scope:

- Odoo itself, and OCA's upstream `account_asset_management` when the problem
  is not specific to this copy: report those to the Odoo or OCA project;
- the configuration of a particular server (exposed database manager, weak
  passwords, missing TLS);
- wrong figures on a report with no security impact: please open a bug report
  instead.
