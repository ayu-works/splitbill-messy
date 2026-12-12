# Plan: full score on the SplitBill checker

Goal: take this fork (`ayu-works/splitbill-messy`) from **32.37** to **100** on
https://baseline-production-3bfd36c9.up.railway.app.

Progress is tracked in [plan-update.md](plan-update.md).

## How the score is built

| Part | Points | Formula (worked out from the checker's 25 recorded scores) |
|---|---|---|
| Contract | 30 | `3 × hidden tests passed` (10 tests) |
| Coverage | 45 | `45 × (coverage − 40) ÷ 60`, coverage of `app/` excluding `demo.py`, from **our** tests |
| Code shape | 25 | `25 − 2.5 × ruff issues − 7.5 × functions over budget` |

Today: 3/10 tests, 61.16% coverage, 4 Ruff issues, 1 function over budget → 32.37.

Ground rules the checker enforces (it uses its own config, not our `pyproject.toml`):

- Ruff rules **E, F, I, B**, line length **100**, on `app/`.
- A function is over budget past **45 lines** or **8 branches** (`if`, `for`, `while`, `except`).
- Coverage must reach **every line** in `app/` except `demo.py`.
- It scores the **default branch** of a **public** fork, at its latest commit.

## The checks and how we pass each one

### 1. Error contract (4 hidden tests, 12 points)

The checker sends bad input and expects 400/422 or 404, **never 500**.

| Hidden check | Today | Root cause |
|---|---|---|
| Settlement for a missing group → 404 | 500 | `swallow` in `app/exceptions.py` turns every exception into 500 |
| Amount like `"10.999"` → 400/422 | 201 or 500 | `to_float` accepts anything `float()` accepts, and rounds `10.999` to `11.00` |
| Payer not in the group → 400/422 | 500 | `ValueError` is swallowed into 500 |
| Blank group name or blank participant → 400/422 | 500 | same |

Changes:

- Replace `swallow` with explicit errors. Raise `HTTPException(404)` for a missing group and
  `HTTPException(422)` for invalid input, or register exception handlers on the app that map
  `LookupError → 404` and `ValueError → 422`. Never return 500 for client input.
- Strict amount parsing in `app/currency_utils.py`: accept only a string matching
  `^\d+\.\d{2}$` (SPEC: "rupee strings with two decimal places"), parse with `Decimal`, reject
  zero and negative values, and reject floats, ints, `None`, `"Rs 10"`, `"10.999"` and `"abc"`.
- Duplicate participants and non-list bodies also return 422, not 500.

### 2. Input safety (1 hidden test, 3 points)

`O'Brien` must be stored and returned exactly as given.

- Rewrite every query in `app/db.py` with `?` placeholders, so no f-string SQL is left.
  This also removes the SQL injection risk.
- Close connections (`with closing(...)` or an explicit `close()`).
- Read the DB path from `app/config.py` (`database_path()`), so `config.py` is used, not dead.
- This also fixes 3 of the 4 Ruff issues (`app/db.py:47, 61, 83` are the long f-string lines).

### 3. Settlement behaviour (2 hidden tests, 6 points)

SPEC: split equally in listed order, **in whole rupees**; each leftover ₹1 goes to the next
earlier name; the payer is owed the full amount and owes their own share.

- ₹100 for Dev, Rhea, Asha, paid by Asha → Dev pays Asha `34.00`, Rhea pays Asha `33.00`.
- ₹100 for Asha, Dev, Rhea, paid by Asha → Asha keeps the leftover ₹1. Dev and Rhea each pay `33.00`.

Changes in `app/settlement_engine.py`:

- Work in **integer paise** (`Decimal` → int), never floats.
- `base = total_rupees // n`, `leftover = total_rupees % n`. The first `leftover` names in listed
  order get `base + 1`. Any paise remainder goes to the first name, so shares always sum to the bill.
- Emit transfers with debtors in **group member order**, not sorted by amount, so Dev comes
  before Rhea. Format amounts as `"34.00"` strings, one money formatter only (drop the
  `as_money` string-or-float guessing).
- Keep the already-passing behaviour: paying only for yourself creates no transfer, and
  omitted participants means the whole group, in group order.

### 4. The 3 contract checks that already pass

Create group → 201 `{id, name, participants}`; omitted participants → whole group; self-only
expense → no transfer. Add regression tests for all three so nothing breaks them.

### 5. Code shape (25 points)

- **Ruff:** after the db.py rewrite, wrap the long line in `app/notifications.py:10`
  (an f-string fixes it). Use `config.currency_label()` there instead of a second
  `os.getenv("CURRENCY")`, which removes the duplicate the comment in `config.py` warns about.
- **Complexity:** split `_check_expense` in `app/routes_expenses.py` (and `_require_name`, which
  is close) into small helpers, for example `_clean_payer`, `_parse_amount` and
  `_clean_participants`. Each must stay ≤ 8 branches and ≤ 45 lines.
- Watch for **B904**: inside an `except`, write `raise HTTPException(...) from err`.
- Keep imports sorted (rule I).

### 6. Coverage (45 points, the largest part)

Every line in `app/` except `demo.py` must run under our tests. That means `config.py`,
`currency_utils.py`, `db.py`, `exceptions.py`, `models.py` and `notifications.py`.

- First delete dead code rather than test it. Use or remove `models.transfer_payload`, the
  `DB_PATH` fallback and the leftover `swallow`.
- Add a shared fixture in `tests/conftest.py` that gives each test a `TestClient` on a temp DB.
- Tests to write (one assertion of intent each):
  - groups: create 201 and shape; `O'Brien` round trip; blank name 422; blank participant 422;
    duplicate participant 422; empty list 422; non-dict body 422; read group 200; missing group 404
  - expenses: create 201; omitted participants means the whole group; unknown payer 422;
    unknown participant 422; amounts `"10.999"`, `"abc"`, `"0.00"`, `"-5.00"`, `10` (number)
    rejected; missing group 404
  - settlement: ₹100 Dev/Rhea/Asha → 34/33; payer first keeps ₹1; self-only → no transfers;
    multiple expenses net out; missing group 404
  - summary: settled text, and text with transfers, using the currency label from config
  - unit tests for `currency_utils` and `config` env-var paths
- Tests must not write `splitbill.db` in the repo (use `tmp_path`).

## Verify locally before every push

```bash
source .venv/bin/activate
pip install coverage
coverage run --source=app --omit=app/demo.py -m pytest && coverage report -m --fail-under=100
uvx ruff check app --isolated --select E,F,I,B --line-length 100
uvx ruff check app --isolated --select PLR0912,PLR0915 --config lint.pylint.max-branches=8
python -m app.demo   # should print Dev pays Asha ₹34.00, Rhea pays Asha ₹33.00
```

The second Ruff line is a stand-in for the checker's 8-branch budget. Also check that no function
in `app/` runs past 45 lines.

## Order of work

1. Error contract, then input safety (the db.py rewrite), then settlement. Behaviour first.
2. Code shape: the notifications line, splitting `_check_expense`.
3. Tests to 100% coverage.
4. Run the verify block. Commit, push to `main`, check the fork on the site with city `blr`.

## Open questions

- Paise in amounts (e.g. `"100.50"`): SPEC only shows whole-rupee bills. The plan above puts the
  paise remainder on the first name. Revisit if a hint says otherwise.
- Names: SPEC says "stored as given". Today names are `.strip()`ed. Keep rejecting blank names,
  and decide whether to stop stripping.
