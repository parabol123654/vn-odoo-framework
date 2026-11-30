## What and why

<!-- What the change does, and the reason: the bug, the circular's rule, the
form instruction. Link the issue if there is one ("Fixes #123"). -->

## Branches

<!-- The branch of this pull request, and the same change on the other
branches (links to their pull requests), or why a branch does not need it. -->

## Checklist

- [ ] Tests added or updated; a fix has a test that fails without it
- [ ] Domain tests pass: `python3 -I tools/run_domain_tests.py`
- [ ] Odoo tests of the six modules pass on a fresh database (command in CONTRIBUTING.md)
- [ ] `pre-commit run --files <added files>` passes
- [ ] CHANGELOG.md entry under `[Unreleased]` (user-visible changes)
- [ ] Vietnamese translation in `i18n/vi.po` for every new UI string
- [ ] Ported to the other branches (14.0 – 20.0), or the reason it is not needed is given above
- [ ] Vendored `vn_account_asset/` unchanged, or the change is explained above
