# /recurring shows what each bill actually took, and the month's bills paid + still due

**Date**: 2026-12-14
**Type**: decision
**Theme**: recurring-detection
**Summary**: /recurring's bill tables show each bill's last actual payment; a "Bills this month" card shows actual paid, estimated still due and total via `month_outlook`.
**Context**: .minerva/work/2026-12-14-recurring-bills-actuals (see git history if the worktree has been cleaned up)

## Context

/recurring priced every bill only with estimates: the median (Typical amount) and the P75
monthly equivalent ([[2026-10-26-decision-fixed-monthly-bills-total]]). Its `Last charge`
column showed a date, not an amount. The user asked for an "actual" last amount paid per bill
and for the month's actual total plus the estimated remainder. The digest already printed the
month figures ([[2026-11-21-decision-digest-reports-the-months-bills]]) but lists no
individual bills, so the request was read as being about the page.

## Finding

1. **`Last paid` replaces `Last charge` in the counted and not-counted bill tables.** It comes
   from `bills._last_payment(txns, today)`, which `_finish_bill` stores as `last_paid_date` and
   `last_amount`. That is the latest date on or before today with a positive charge, and the
   sum of that date's positive charges. The shown date is that charge's own date, not
   `last_date`: a newer refund moves `last_date`, so the two could name different rows. A row
   dated after today is ignored, as `month_outlook` ignores it. A bill with no such charge
   shows `—`. The suggestions and income tables are not `_finish_bill` streams and keep their
   columns.
2. **The "Bills this month" card reuses `bills.month_outlook`**, the function the digest's
   month block reads, on the same detection. It shows `$X paid` (actual, `Dec 1–14`),
   `~$Y still due` (estimated, bill count, `by Dec 31`) or `Nothing still due`, and
   `~$X+Y total` (`Dec 1–31`). With the same data and the same `today`, the page and the text
   agree. The page prints cents and the text prints whole dollars. When no counted bill
   falls in the month (`outlook.count == 0`, such as a quarterly bill between charges), the card
   says `No counted bills fall in Dec 1–31` rather than printing zeros, which matches the
   digest's `none detected`. The card is hidden when there are no counted expenses.

## Implications

- **"Last paid" is per charge date, not per month.** A bill paid in parts on different days,
  usually a rule-forced irregular stream, shows only its last part, while its `Per month`
  (`by_month` estimate) and the card's paid total count every part. The column's tooltip says
  so. Summing the month for `cadence_forced` rows only was rejected because it would make one
  column mean two things.
- **The card's still-due count follows the month rule, not the ±6-day status badges**
  ([[006-decision-bills-payment-status-algorithm]]), so on a drifting day "N bills still
  due" can differ from the header's unpaid/upcoming counts.
- The page computes `today` with `date.today()`, which is UTC in the container, while the
  digest uses `local_today`. Near midnight Eastern the two can disagree by a day. This is
  pre-existing.

## Related

- [[2026-11-21-decision-digest-reports-the-months-bills]] — builds on: the same `month_outlook` figures, now on the page.
- [[2026-11-21-decision-digest-month-block-names-its-dates]] — builds on: the dated labels and the through-today bound.
- [[2026-10-26-decision-fixed-monthly-bills-total]] — see also: the estimates the actuals now sit beside.
- [[006-decision-bills-payment-status-algorithm]] — diverges: the card's due count is month-based, not the badge window.
