# 05: Book a lesson safely

**What to build:** A learner opens Lessons on their phone, sees which times are free, books one and watches their lessons left stay correct. If someone else takes the time first, they see fresh options instead of an error.

**Blocked by:** 03 (Free times that respect every Need)

**Status:** done

**Source:** build plan W02, W04; stories 13, 15, 24

- [x] Lessons shows upcoming, then past, with date, time, instructor, vehicle and pick-up
- [x] Home shows the next lesson and lessons left
- [x] Booking locks the dates it touches and checks every Need again in the same transaction
- [x] Two simultaneous requests for one slot give one success and one `SLOT_TAKEN` with options, with a test
- [x] A learner with no lessons still to schedule gets `NO_LESSONS_LEFT`
- [x] The server supplies `can_move` and `cancel_uses_lesson`; the screen never works out the Cutoff
- [x] Works at 360 px wide, with loading, empty and error states
