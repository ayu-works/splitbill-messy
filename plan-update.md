# Plan update: ayu-works/splitbill-messy

Tracks progress against [plan.md](plan.md). Update this file after each phase: tick the
checks, record the local numbers, and log what changed.

Fork: https://github.com/ayu-works/splitbill-messy (public, default branch `main`)
Checker: https://baseline-production-3bfd36c9.up.railway.app (city `blr`)

## Current status

| Metric | Baseline | Now | Target |
|---|---|---|---|
| Hidden contract tests | 3 / 10 | not checked yet (all 10 covered by local tests) | 10 / 10 |
| Coverage of `app/` (excl. demo.py) | 61.16% | 100% (local) | 100% |
| Ruff issues (E, F, I, B, 100 chars) | 4 | 0 (local) | 0 |
| Functions over budget | 1 | 0 (local) | 0 |
| **Score** | **32.37** | **100 expected, not checked on the site yet** | **100** |

## Checks

### Contract (30)

- [x] Create group returns 201 `{id, name, participants}` (already passes)
- [x] Omitted participants means the whole group (already passes)
- [x] Paying only for yourself creates no transfer (already passes)
- [x] Settlement for a missing group is 404
- [x] Amount like `"10.999"` is 400/422
- [x] Payer not in the group is 400/422
- [x] Blank group name or blank participant is 400/422
- [x] `O'Brien` is stored as given
- [x] ₹100 for Dev, Rhea, Asha → Dev owes ₹34, Rhea ₹33
- [x] Payer listed first keeps the leftover ₹1

### Code shape (25)

- [x] `app/db.py:47` line length
- [x] `app/db.py:61` line length
- [x] `app/db.py:83` line length
- [x] `app/notifications.py:10` line length
- [x] `_check_expense` split under 45 lines and 8 branches

### Coverage (45)

- [x] `app/config.py`
- [x] `app/currency_utils.py`
- [x] `app/db.py`
- [x] `app/exceptions.py` (or removed)
- [x] `app/models.py`
- [x] `app/notifications.py`
- [x] All other `app/` modules at 100%

## Phases and expected score

Estimates assume coverage stays at 61% until phase 5. The real number moves as code changes.

| Phase | Work | Contract | Coverage | Shape | Expected score | Status |
|---|---|---|---|---|---|---|
| 0 | Fork, venv, baseline | 3/10 | 61% | 4 ruff, 1 cx | 32.37 | Done |
| 1 | Error contract (404/422, strict amounts) | 7/10 | ~61% | 4 ruff, 1 cx | ~44.4 | Done locally |
| 2 | Parameterised SQL (O'Brien), fixes 3 Ruff issues | 8/10 | ~61% | 1 ruff, 1 cx | ~54.9 | Done locally |
| 3 | Whole-rupee settlement in paise | 10/10 | ~61% | 1 ruff, 1 cx | ~60.9 | Done locally |
| 4 | notifications.py line, split `_check_expense` | 10/10 | ~61% | 0, 0 | ~70.9 | Done locally |
| 5 | Tests to 100% coverage | 10/10 | 100% | 0, 0 | 100 | Done locally |
| 6 | Verify locally, push, check on the site | | | | 100 | Waiting for approval to push |

## Log

Add one entry per phase: date, what changed, local numbers, and the commit hash if pushed.

- 2026-12-12: Forked to `ayu-works/splitbill-messy` and cloned with `upstream` set. Checked the
  original repo on the site: 32.37 (3/10, 61.16%, 4 Ruff, 1 complexity). A local Ruff run with
  the checker's rules finds the same 4 issues.
- 2026-12-12: Phases 1–5 done locally, not committed. The code in app/ was rewritten:
  - errors map to 404 and 422 through exception handlers, and `swallow` is gone
  - amounts are parsed strictly into integer paise
  - all SQL uses parameters and connections are closed
  - bills split in whole rupees, with debtors listed in member order
  - `_check_expense` is split into small helpers

  There are 86 tests in tests/, and they all pass. Coverage of app/ is 100% (191 of 191
  statements). Ruff with the checker's rules finds 0 issues, and no function is over 45 lines or
  8 branches. `python -m app.demo` prints Dev pays Asha ₹34.00 and Rhea pays Asha ₹33.00.
  Next: commit, push to main and check on the site (waiting for approval).
