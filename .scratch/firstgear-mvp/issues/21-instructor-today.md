# 21: Instructor Today

**What to build:** An instructor opens their phone and sees today's lessons in order, with the next one expanded and ready to mark as complete or missed.

**Blocked by:** 02 (Load the Monday snapshot)

**Status:** ready-for-agent

**Source:** build plan W10; stories 39, 41

- [x] The next lesson shows learner, time, vehicle, pick-up address and phone
- [x] Complete and No-show both update the lesson and use one up
- [x] An instructor can only change their own lessons, and can't complete one that hasn't started
- [ ] Report breakdown (ticket 06) is reachable from here once it exists
- [x] With no lessons, the screen says so and gives the next working day
- [x] Refreshes every 15 seconds and works at 360 px wide

Verified via HTTP API tests against PostgreSQL, a rendered empty-state test, and a
360 px Firefox screenshot. Report breakdown is disabled pending ticket 06; its
reachability cannot be verified until that ticket supplies the screen.
