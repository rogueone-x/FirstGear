# 13: Cancel a lesson

**What to build:** A learner can cancel any upcoming lesson and is told beforehand whether it will use one up.

**Blocked by:** 05 (Book a lesson safely)

**Status:** done

**Source:** build plan W04; stories 19, 20, 22, 24

- [x] The confirm button states the consequence, as in "Cancel lesson, uses 1 of 9"
- [x] Cancelling 3 hours or more before uses no lesson; under 3 hours uses one. Tests cover just before, exactly at, and just after
- [x] Lessons cancelled by the school never use up a lesson
- [x] Lessons left updates by itself
- [x] The freed slot is offered to others at once
- [x] A completed, missed or already cancelled lesson can't be cancelled

Verified through the cancellation, learner home, lessons, and slots APIs. The
backend suite passed all 299 tests; frontend type-checking passed.
