# 42: Trace a fine

**What to build:** Office enters a fine's vehicle and time and sees who was in the vehicle, then confirms or corrects it.

**Blocked by:** 31 (Vehicle papers and services)

**Status:** done

**Source:** build plan W25; stories 87, 88

- [x] The matching lesson is suggested with its instructor and learner, pick-up time included
- [x] Nobody is recorded as responsible until Office confirms
- [x] Office can correct the match, or enter who had the vehicle when no lesson matches
- [x] The fine appears on the vehicle page

Verified via PostgreSQL HTTP API tests with the fake clock and captured mailer:
the pick-up boundary, unassigned creation, confirmation/correction, note-only
responsibility, and vehicle list/detail. Full backend suite: 381 passed; Car 7
scene separately: 1 passed. Frontend build and typecheck pass; lint has the
existing warning in `shared/ui/button.tsx`.
