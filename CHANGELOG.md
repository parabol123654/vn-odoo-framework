# Changelog

Notable changes to these modules. Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Security

- The demo data generators can no longer be called over RPC: any accountant could post the demo entries into a live company's books (GHSA-2qf5-5p2h-p535). Call `_generate` from an Odoo shell instead of `generate`.
- Locked notes to the financial statements can no longer be unlocked or changed by sending a context key, nor by creating or deleting their items, rows and checks (GHSA-mmvg-qc86-qg79).
- Excel exports write text starting with `=` as text, not as a formula (GHSA-x7qj-v6qm-pfvm).

### Added

- `vn_account_asset`: OCA's asset subledger `account_asset_management` (OCA/account-financial-tools branch 15.0), vendored under another name so the fixed-asset books install from this repository alone. Left out: the XLSX asset report, its test, and the `report_xlsx_helper` dependency; the rest is OCA's code with the module name changed.
- Sổ chi tiết thanh toán với người mua (người bán) bằng ngoại tệ, mẫu S32-DN: the partner ledger in one foreign currency, with the rate and the currency and converted amounts in columns 1–10 as TT99 and TT200 print them.
- S32-DN exports to Excel: the wizard has an "Export Excel" button, and the sheet follows the printed form — columns A–E and 1–10 under the headings, the rate and each foreign-currency amount beside its converted amount, and the opening balance, period totals and closing balance of every partner and account. "Export Excel" in the on-screen viewer no longer fails on this book.
- Đánh giá lại các khoản mục tiền tệ có gốc ngoại tệ (Accounting → Accounting → Actions → Foreign Currency Revaluation): restates cash, bank, receivable, payable and loan balances at the closing rate entered per currency (proposed from Odoo's rate). The difference goes through 413 with its net transferred to 515 or 635 in the same entry. Advances are not revalued. The entry is reversed the next day, because Odoo computes the realised difference of a later payment from the invoice's own rate.
- Kết chuyển cuối kỳ (Accounting → Accounting → Actions → Period-End Closing): moves sales deductions (521) onto 511, revenue, income and expense accounts to 911, and the result, including any balance already on 911, to 4212 (profit to the credit, loss to the debit), from the selected company's fiscal-year-to-date balances (branches excluded) that include earlier closings of the year, so a second run finds nothing. It refuses to post while a deprecated account in scope still has a balance, or when 911/4212 are not in the income statement's closing expression (the statement would read zero). Account expressions default from the company's circular (no 521 and no 641 under TT133). Under TT200 the deduction transfer is its own entry, because B02-DN item 02 reads the debit of 511; under TT99, where item 02 reads 521, it goes into the closing entry, which the income statement leaves out.
- 01/GTGT: section headings I–III numbered as on the printed form; items 23a/24a (of which imported goods), 32a, 39a, 40b and 40, and for periods from October 2026 the Thông tư 89/2026 items 32b and 34a with the new formulas of items 27 and 34. Items 40b and 42 are checked against 40a and 41.
- Company settings for the notes (Settings → company → "Notes to the Financial Statements (B09)", accounting managers): the company's own accounts for notes rows the circular gives no account for (cost of sales by kind, cash equivalents, payroll contributions…); a list button fills in every row that can be set.
- Related parties: a flag on the partner form. With "Compute related-party rows" on, the notes' "of which: related parties" rows are read from the ledger for those partners.
- Overdue after N days: overdue and bad-debt rows are read from the due dates of the journal items. Loans can be split into short and long term by their due dates (TT133).
- "Leave out empty items when printing": tables with only zeros and empty text items are not printed.
- Tax and interest rates print as percentages, share counts and terms as plain numbers.
- Notes to the financial statements for Thông tư 200/2014: form B09-DN (Phụ lục 2 mục 5), with the 49 tables of the printed form, for financial years that began before 2026. A company on TT200 gets this form automatically.
- The "Thuyết minh" column of TT200's B01-DN and B02-DN now points at the matching note. On upgrade it is filled only where it is empty.
- Notes to the financial statements for Thông tư 99/2025: form B09-DN (Phụ lục IV Mục 1 điểm 5), with all 53 tables of the printed form. A company on TT99 gets this form automatically.
- The notes support the layouts TT99 prints: several figures per row (cost / fair value / provision…), fixed assets by asset class, and the two-year equity reconciliation, whose last-year lines come from last year's locked notes.
- The "Thuyết minh" column of TT99's B01-DN and B02-DN now points at the matching note. On upgrade it is filled only where it is empty.
- A row filled in by hand that has a check but is still empty is shown as a to-do, not as a difference.
- Bản thuyết minh báo cáo tài chính, form B09-DNN of Thông tư 133/2016 (Phụ lục 2; Điều 81 mục 2.5): Accounting → Reporting → Vietnam (VAS) → Financial Statements.
- The notes are kept per company and year, and locked once filed. As the circular requires, the "Số đầu năm" / "Năm trước" columns are copied from last year's locked notes; the first year they are read from the ledger and every row says so. Text carries over from last year's notes.
- The 22 numeric tables (V.1–V.13, VI.1–VI.9) are read from the ledger with the same accounts as the balance sheet and income statement, and every total is checked against the statement line it explains. Rows the circular gives no account for (related parties, bad debts, short/long-term loans, cost of sales by kind…) are filled in by hand and checked against their total. Hand-typed figures are kept when the notes are computed again.
- The "Thuyết minh" column of B01a-DNN, B01b-DNN and B02-DNN now points at the matching note (V.1, VI.3…). On upgrade it is filled only where it is empty.
- Printed in the form's layout (PDF). Items with nothing to report can be left out.
- The notes forms of Thông tư 99/2025 and 200/2014 are not included yet.
- Thông tư 99/2025/TT-BTC (in force for financial years starting on or after 1 January 2026): balance sheet B01-DN, income statement B02-DN, and cash flow statement B03-DN by the direct and the indirect method. Choose "Thông tư 99/2025" as the company's accounting regime.
- TT133: the balance sheet B01b-DNN (short-term / long-term presentation, which the circular lets a company use instead of B01a-DNN), the cash flow statement B03-DNN by the direct method, and the account balance sheet printed as F01-DNN.
- Each company can choose which balance sheet and which cash flow method its regime uses (Settings → company).
- Statement mappings carry the official form number and title; printed reports show the form number, the "issued with Circular …" line, and the signers that the company's circular prescribes.
- Lint configuration: pre-commit, black, isort, flake8, pylint-odoo, .editorconfig.

### Changed

- `vn_core`: the SQL query helper of the ledger, tax and inventory repositories is one method of `BaseRepository`; unused service and repository helpers removed (#66, #67).
- `l10n_vn_asset_reports` now depends on `vn_account_asset` instead of OCA's `account_asset_management`, so OCA/account-financial-tools and OCA/reporting-engine no longer have to be on `addons_path`. The module is renamed because the Odoo Apps Store keeps the name `account_asset_management` for OCA's own module. `vn_account_asset` excludes `account_asset_management` and `account_asset`, so it cannot be installed next to either. A database that has OCA's `account_asset_management` installed is not moved over automatically: before upgrading `l10n_vn_asset_reports`, migrate it by renaming the module (its `ir_module_module` row and its `ir_model_data` records and XML ids) from `account_asset_management` to `vn_account_asset`, or uninstall `l10n_vn_asset_reports` and OCA's module and install `vn_account_asset` and `l10n_vn_asset_reports` again (which deletes the asset records). Rehearse it on a copy of the database.
- Vietnamese for the wizard fields, help text, report and module names of the inventory, manufacturing and fixed-asset modules. Their summaries name TT200, TT133 and TT99.
- Vietnamese for the screens of the B09 notes, the company settings for the notes and the statement mappings: field labels, help, choices and view text (about 270 terms). Store screenshots now show the Vietnamese interface.
- Store pages of all five modules in Vietnamese, banners naming TT99, and a comparison of TT200, TT133 and TT99 on the Vietnam VAS Reports page.
- Store page of Vietnam VAS Reports: new screenshots (TT200 B01-DN as the circular prints it, TT99 B01-DN, the B09 notes and their checks, the company settings for the notes) and a description covering TT99 and the notes of all three circulars.
- TT200 balance sheet B01-DN and income statement B02-DN now follow Điều 112 and 113 of the circular line by line: all 115 codes of the printed form with their printed names; receivables, payables, provisions, inventory, loans and bonds split into short and long term by the due date of the journal items; 400 = 410 + 430, with every equity line counted. **Figures of companies on TT200 change.**
- B02-DN: line 01 is the credit side of 511 and line 02 its debit side (deductions, once 521 is transferred to 511). Line 23 (interest expense) is left for the company to map to its own sub-account of 635, since 6351 is not a TT200 account; an upgrade keeps 6351* where the database has such an account.
- The TT200 notes (B09-DN) check against the new lines.
- On upgrade, shipped lines and notes rows still at their old values are corrected; those the company edited are kept and listed in the log.

- The TT133 balance sheet B01a-DNN, income statement B02-DNN and cash flow statement B03-DNN now follow the line numbers and line definitions of the circular's appendix.
- Liabilities are split into short and long term by the due date of the journal item (more than twelve months after the report date is long term).
- The B09 notes can only be locked once the books are locked for their year: Lock refuses while the company's Lock Date is before the notes' year end, and says which date to set. Unlocking is unchanged.
- The foreign currency revaluation also proposes the company's loan accounts (341*): foreign-currency loans are monetary items under VAS. They are picked by code, since l10n_vn gives them no account type of their own; cash, bank, receivable and payable accounts are still proposed by type.

### Fixed

- 01/GTGT and the VAT listings: the base of a customer invoice was counted negative and that of a vendor refund positive, so items 23, 27, 32 and 34 were wrong whenever the period had either; the tax amounts were right (#79).
- Phiếu thu / phiếu chi are numbered however the entry is posted: payments registered on a cash journal (14.0–17.0), POS closing entries, the auto-post cron and reversals post without `action_post` and were left without a number (#62).
- Foreign Currency Revaluation: the journal, accounts, 413 and gain/loss accounts follow the company chosen on the form; before, they stayed those of the active company, so another company's balances could be posted in its books (#63). A closing rate of 0 is refused (#65).
- Period-End Closing: a malformed account expression shows a message instead of a server error (#68).
- Phiếu thu / phiếu chi: the first two vouchers of a new company posted at the same time can no longer create two series (#69).
- Balance sheet "Số đầu năm" and the B09 notes' default period and comparative year follow the company's fiscal year. Odoo 15.0's own helper always returned the calendar year, so a fiscal year ending in March or June was split wrongly.
- Books (S03a, S03b, S31, S32, S07/S08, S35, S36, S10, S21) are signed "Người ghi sổ" under TT200 and TT99, as those forms print; under TT133 every book keeps "Người lập biểu".
- VAT listings and form 01/GTGT now include 0% and exempt sales and purchases. Odoo posts no tax line for a zero tax, so these invoices were missing from the listings and from items 26, 29 and 34.
- 01/GTGT: exempt sales (taxes flagged "VAT exempt", new field on the tax form) are declared on item 26, 0% sales on item 29. Sales at the reduced 8% rate are declared on items 32 and 33 with the 10% sales.
- Phiếu thu / phiếu chi: each company now has its own series, numbered in the year of the entry's date and restarted every year. Before, all companies shared one series and the year in the number was the day of posting. The first voucher of a year continues after the highest number the company already issued with the same prefix.
- Income statements no longer net to zero when the year-end transfer to 911 / 421 is posted: entries touching 911 and 421 are left out of the period's movements.
- TT200 balance sheet: provisions on lines 122, 137 and 149 are shown as negative figures, and loans on account 341 are split between line 320 (short term) and line 338 (long term).
- On upgrade, statement lines that still hold the old shipped values are corrected; lines you edited yourself are kept and listed in the server log.
- Notes on the report wizards show in Vietnamese again. Their catalogue entries had lost the line breaks Odoo matches the view text on, so they stayed in English on a Vietnamese database.
- The module tests run on a current Odoo 15.0 image (date filters).
- Fiscal years ending on 28 or 29 February follow Odoo's rule, so the P&L opening balances reset on the right day: 29 February of a leap year closes the year ending 28 February (it used to open the next one), and the year after a leap year ending 29 February starts on 1 March, not on 29 February, a day of the previous year.
- The foreign currency revaluation refuses to post while a deprecated cash, bank, receivable, payable or loan account still holds a foreign-currency balance (advances aside), and names every such account. Before, posting failed with Odoo's generic error naming one account or, if the account was left out of the selection, its balance kept the old rate without a warning.

### Verified

- Installed on a fresh Odoo 15.0 database with demo data (vn_core and the four report modules): every report opens on screen and exports to Excel, and the module tests pass. The asset reports were checked this way with OCA's `account_asset_management`, before it was vendored as `vn_account_asset`; with `vn_account_asset` they have so far only been run by the module tests. Figures have not yet been reconciled against a company's own books.
- Upgrading from the previous release on a database where one statement line had been edited by hand: the shipped lines are corrected, the edited line is kept, and the statements match the new data.
