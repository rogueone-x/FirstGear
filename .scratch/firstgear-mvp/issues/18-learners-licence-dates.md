# 18: Learner's Licence dates

**What to build:** Office opens a learner's page and records when their Learner's Licence was issued. The learner sees the earliest date they can take the driving test and when the licence runs out.

**Blocked by:** 02 (Load the Monday snapshot)

**Status:** done

**Source:** build plan W12; stories 45, 46, 47

- [x] A basic Office learner page exists, for later tickets to add to
- [x] The driving test opens 30 days after issue, and the licence expires six calendar months after issue
- [x] Tests cover day 29, day 30, the expiry date and month ends
- [x] The learner's Licence & Bill tab shows both dates in plain words
- [x] Road lessons become bookable once the licence is recorded, and not before
- [x] Refresher learners have a full licence and no Licence Track

Verified after ticket 31: 81 PostgreSQL API tests passed across licence dates,
licence reminders and slots. The Office learner page records dates, the learner
Licence & Bill card presents them in plain words, and the API tests cover the
30-day wait, six-month month-end clamping, expiry-day validity, the road-licence
gate and Refresher full licences. Frontend typecheck also passed.
