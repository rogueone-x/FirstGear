# 03: Free times that respect every Need

**What to build:** Asking for a learner's free times returns only slots that break no Need. This is the first half of the scheduling engine, reached through `GET /slots`. It has no screen of its own; ticket 05 adds one. The engine is given a snapshot of the school and does no reading, writing or messaging itself.

**Blocked by:** 02 (Load the Monday snapshot)

**Status:** ready-for-agent

**Source:** build plan W02; stories 9, 12, 13

- [ ] Starts fall on 15-minute marks, from 6 AM, with the lesson ending by 8 PM
- [ ] Lessons last 30 minutes on a scooter, 45 in a car and 60 for Refresher
- [ ] A pick-up keeps the instructor and vehicle busy for 15 minutes before the lesson
- [ ] Every Need in the scheduling engine doc has a test in which the only otherwise suitable slot breaks it and isn't offered
- [ ] Insurance valid to the 17th allows the 17th and not the 18th
- [ ] `replacing` ignores the lesson being moved when checking clashes
- [ ] No slot is ever in the past
