# 30: One next step on Learner Home

**What to build:** Learner Home shows one clear next step worked out from all three tracks, so the learner never has to work out which one matters.

**Blocked by:** 27 (Documents and signature); 28 (Driving tests and reserved car)

**Status:** done

**Source:** build plan W15; story 58

- [x] Each situation listed in the screens doc, up to a booked driving test, shows its step, with tests. Failed and Passed come in ticket 40
- [x] When several apply, the order in the screens doc decides
- [x] The main button goes straight to the step
- [x] The three tracks are shown in one line each
- [x] If the shared progress link (ticket 41) exists, it shows the next step too

Verified via `test_next_step.py`, booking and sharing tests, and a touch browser check of the booked-test button and focus target.
