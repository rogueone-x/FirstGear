# 05: Book a lesson safely

**What to build:** A learner opens Lessons on their phone, sees which times are free, books one and watches their lessons left stay correct. If someone else takes the time first, they see fresh options instead of an error.

**Blocked by:** 03 (Free times that respect every Need)

**Status:** ready-for-agent

**Source:** build plan W02, W04; stories 13, 15, 24

- [ ] Lessons shows upcoming, then past, with date, time, instructor, vehicle and pick-up
- [ ] Home shows the next lesson and lessons left
- [ ] Booking locks the dates it touches and checks every Need again in the same transaction
- [ ] Two simultaneous requests for one slot give one success and one `SLOT_TAKEN` with options, with a test
- [ ] A learner with no lessons still to schedule gets `NO_LESSONS_LEFT`
- [ ] The server supplies `can_move` and `cancel_uses_lesson`; the screen never works out the Cutoff
- [ ] Works at 360 px wide, with loading, empty and error states
