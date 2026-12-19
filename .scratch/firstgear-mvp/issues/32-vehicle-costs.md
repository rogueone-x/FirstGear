# 32: Vehicle costs

**What to build:** Office records what each vehicle costs to run and sees the total beside its breakdowns.

**Blocked by:** 31 (Vehicle papers and services)

**Status:** done

**Source:** build plan W17; story 66

- [x] One form records fuel, repair, insurance and service costs, with amount and date
- [x] The vehicle page lists expenses and breakdowns
- [x] The vehicle list shows this month's cost and number of breakdowns
- [x] Invalid amounts are refused with the field at fault

## Comments

**2026-12-19.** Verified all four expense kinds via the Office HTTP API against
PostgreSQL with the fake clock and captured mailer; checked dated expenses and
breakdown history on vehicle detail, calendar-month totals and lifetime breakdown
count on the list (including a clock change), and 422 `INVALID` responses pointing
to `amount_paise` without recording invalid entries. The Office vehicle page has
one expense form and displays both histories; frontend production build and lint
pass (one existing warning in `shared/ui/button.tsx`). Backend suite: 295 passed;
Car 7 seed test: 1 passed separately. Migration check and changed-file Ruff pass.
