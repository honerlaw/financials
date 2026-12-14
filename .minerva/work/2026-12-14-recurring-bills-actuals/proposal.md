# Proposal: recurring-bills-actuals

**Date**: 2026-12-14
**Status**: Shipped (2026-12-14)

## Goal

The user's request (verbatim): "Can we add to the bills section an "actual" for the last amount paid for a given bill, and then the actual total + estimated remaining for a given month, basically give me an idea of how much we have paid and how much i might need to pay"

Target surface: the **/recurring page** (`app/templates/recurring.html`, route `routes.recurring`) — the only place bills are listed one per row (its "Counted expenses" table). The daily digest SMS already prints the month's actual total and estimated remaining (`Bills $B` / `Still due by Nov 30: ~$D` / `Bills total Nov 1–30`, knowledge 2026-11-21) but lists no individual bills, so "for a given bill" points to the page; the page today shows only estimates (Typical amount = median, Per month = P75 equivalent) and the last charge's *date*, never what was actually paid.

Two additions:

1. **Per bill — "Last paid" (actual).** In the Counted expenses table, the `Last charge` column becomes `Last paid` and shows the amount actually paid at the bill's most recent charge, with that charge's date beneath: `$142.17` / `Dec 03, 2026`. The amount = the sum of that stream's positive charges on its latest charge date on or before today (one occurrence per date — the unit cadence and the P75 estimate already use; refunds ignored; a row dated after today ignored, as `month_outlook` does). The date shown is that charge's date (`last_paid_date`), not `last_date`, which also counts refunds and could name a different row. The Not-counted bill tables get the same column (same fields). The suggestions and income tables are not bills built by `_finish_bill` and keep their columns unchanged.
2. **Per month — actual + estimated remaining.** A new headline card in the `.figures` row, "Bills this month" (shown when there is at least one counted expense):

```
BILLS THIS MONTH
$3,520.40 paid                       ← actual, Dec 1–14
~$1,180.00 still due · 4 bills       ← estimated, by Dec 31
~$4,700.40 total Dec 1–31
```

   Figures come from the existing pure `bills.month_outlook(bills, today)` — the exact function the daily digest uses — so for the same data and the same `today` page and text agree (the page shows cents, the text whole dollars). The still-due count is `month_outlook`'s month-based rule, which can differ from the page's ±6-day status badges on a drifting day; the card's "estimated, by Dec 31" wording names its own rule: paid = every charge of a counted bill dated the 1st through today; still due = per-cadence remaining charges × `occurrence_amount`; total = paid + still due. "Nothing still due" prints `Nothing still due by Dec 31`. When no counted bill falls in the month at all (`outlook.count == 0`, e.g. a quarterly bill between charges) the card says `No counted bills fall in Dec 1–31` instead of zeros, matching the digest's `none detected` (added at review).

Unchanged: detection, `monthly_amount`, the `Recurring expenses / month` headline, status badges (`_payment_status`), the digest, income tables.

## Why

The page answers "what do my bills cost per month" only with estimates. The user wants, while looking at their bills, the real amounts last paid and a running month view: how much has gone out for bills so far and roughly how much more is coming before month end.

## Approach

**A — reuse `month_outlook`; add one per-stream field (recommended).**

- `app/bills.py`: `_finish_bill` sets `stream['last_paid_date']` and `stream['last_amount']` from a pure `_last_payment(txns, today) -> (date, Decimal) | (None, None)`: the latest date ≤ today with a positive charge, and the sum of that date's positive charges, quantized to cents. Income streams untouched.
- `app/routes.py` `recurring()`: compute `outlook = month_outlook(bills, today)` (bills = all bills; it filters to counted itself) with the same `today = date.today()` the page already passes to detection (hoisted to one local so both calls share it), pass `outlook`, `month_start`, `today`, `month_end(today)` to the template.
- `app/templates/recurring.html`: rename the column, render `last_amount` + `last_paid_date` (`last_paid` macro); add the card (`period` macro, the digest's date style). Card hidden when `expense_count == 0`. The column tooltip says a bill paid in parts shows its last part (added at review: per-charge definition kept, see knowledge entry).
- Tests (new `tests/test_bill_actuals.py`): `_last_payment` pure tests (two charges on the latest date sum; a refund newer than the last charge ignored, and the date is the charge's; a row dated after today ignored); route tests under `freeze_time` (logging in inside the frozen block, as tests/test_essential_marks.py does) on seeded transactions: a monthly bill paid this month shows its actual last amount in the counted table, and the card's paid / still due / total equal `month_outlook`'s figures for the same rows (paid + due = total); the card is absent with no counted expenses.

**Considered:**

- **B — per-row month columns** ("Paid this month", "Still due" per bill, summing to the card). Fully auditable, but adds two columns to a 9-column table, and "paid this month" is not what was asked ("last amount paid"); for monthly bills it duplicates Last paid. Rejected for now.
- **C — put per-bill actuals in the daily digest** (one line per bill). The SMS has a 1,600-char cap already tight (knowledge 2026-11-21: exactly 1,600 in the worst case); 10+ bill lines would push purchases out. And the digest already has the month actual + remaining. Rejected.
- **D — compute the month card from `_payment_status` badges** (Σ monthly_amount of unpaid+upcoming). Wrong for weekly/quarterly bills (knowledge 2026-11-21, approach A rejected there) and would disagree with the digest. Rejected.

## Success criteria

1. The Counted expenses table's `Last paid` column shows each bill's actual last amount (Σ positive charges on its latest charge date ≤ today) and that charge's date; pinned by a route test on seeded rows and pure `_last_payment` tests (same-day charges summed, a newer refund ignored with the charge's date kept, a future-dated row ignored).
2. A "Bills this month" card shows paid (actual, `Dec 1–14`), still due (estimated, with bill count, `by Dec 31`) and their total; the three figures equal `month_outlook(bills, today)`'s `paid_total`, `due_total` and their sum for the same data (route test).
3. The card is absent when there are no counted expenses; `Nothing still due` renders when due is zero; `No counted bills fall in …` renders when no counted bill belongs to the month (route tests).
4. `monthly_amount`, `fixed_monthly_total`, `month_outlook` and the digest are unchanged (existing tests pass unmodified).
5. `uv run pytest` passes.

## Open Questions

- "The bills section" is read as /recurring (the page listing bills one per row). If the user meant the digest, the per-bill actual would not fit the SMS; flag in the report.
- The page uses `date.today()` (container UTC) like the rest of /recurring, while the digest uses `local_today`; near midnight Eastern the two "today"s can differ by a day. Pre-existing, unchanged here.
