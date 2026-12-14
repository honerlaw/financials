# Scratchpad: recurring-bills-actuals

> **Ephemeral working memory.** Most of what lands here is noise — small
> decisions that don't matter, dead ends, momentary confusion. At feature
> completion, run `minerva:promote`: significant items get promoted to
> `.minerva/knowledge/`, `proposal.md` gets updated to match reality, and
> the raw scratchpad is archived.

## Decisions 2026-12-14
- [solo] pre-flight: no collision — no open PRs; remote unit branches all merged (#68–#70); no open issue matches (open followups #64/#58/#46/#41/#40/#34/#28 are unrelated); peer messaging not authorized → skipped (hardcoded checks)
- [solo] scope check: one unit, one PR (tier: solo predicate — one concern (/recurring bills view), additive, ~4 files + tests, no migration, no new public interface; parallel wave)
- [reviewed — clean] approach: A, reuse month_outlook + a per-stream last-payment field on /recurring (tier: reviewer — scrutiny: genuine ambiguity, "bills section" = /recurring vs the digest; parallel wave). Skeptic confirmed /recurring reading (only per-bill surface; digest already has month totals). Rejected: B per-row month columns (not asked), C per-bill lines in the SMS (1,600-char cap), D badge-based month card (wrong for weekly/quarterly, knowledge 2026-11-21). Non-blocking notes adopted as detail: amount's own date, bill tables only, "same today" qualifier
- [reviewed — clean] whole-proposal (tier: reviewer — same ambiguity clause; parallel wave). Non-blocking notes adopted as detail: ignore rows dated after today, label still-due as estimated (differs from badges on a drifting day), freeze_time in route tests. Restart check: approach unchanged, no fold → first-wave result stands
- [solo] implementation: `_last_payment(txns, today)` in bills.py, set in `_finish_bill` (every bill path, inactive too); route hoists one `today` for detection + `month_outlook`; `period`/`last_paid` Jinja macros; card placed as a 4th `.figures` card (auto-fit grid). Bill dicts have no serializer (grep), so the new date/Decimal fields are safe. 643 passed
- [reviewed — clean] completion verification: Verifier reproduced criteria 1–5 (643 passed) (tier: reviewer floor; code review dispatched alongside)
- [reviewed — clean] review triage: F1 FIX (tests pinned to last charges unlike the estimates), F2 SUGGEST (per-charge "Last paid" kept; standing fact → knowledge + tooltip), F3 FIX (card says "No counted bills fall in …" on outlook.count == 0) (tier: reviewer — scrutiny: ambiguity on F2, two defensible dispositions; Skeptic accepted, optional tooltip mitigation adopted). 644 passed
- [solo] promote partition: PROMOTE 1 (decision 2026-12-14-decision-recurring-shows-actual-payments, incl. F2 as standing fact); MERGE INTO PROPOSAL (F3 variant, tooltip); DISCARD rest; TODO 0 (no entry had two defensible buckets)
