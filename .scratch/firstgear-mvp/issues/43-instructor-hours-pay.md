# 43: Instructor hours and pay

**What to build:** An instructor sees the hours they taught and what they will be paid, and Office sees the same for everyone.

**Blocked by:** 21 (Instructor Today)

**Status:** done

**Source:** build plan W26; story 89

- [x] My hours shows completed lessons, hours and pay for a chosen month
- [x] Pay equals completed teaching hours × the hourly rate, without pick-up buffers, with a test
- [x] No-shows and cancelled lessons aren't counted
- [x] An instructor sees only their own; Office sees everyone's and can set the rate

Verified with authenticated HTTP API tests against PostgreSQL, the fake clock
and captured mailer: month selection and local boundary splits; integer-minute
pay and monthly rounding without pick-up buffers; exclusion of no-shows,
cancellations, drafts, future confirmed lessons and driving tests; and role
isolation, Office totals and rate edits recalculating past months. The Instructor
and Office screens compile in the production frontend build. Full backend suite:
436 passed; Car 7 scene: 1 passed.
