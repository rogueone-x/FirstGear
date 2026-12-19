# 17: Learner Needs and Preferences

**What to build:** A learner saves their pick-up address, times they prefer, times they can't do, and whether a woman instructor is a must. The times they are offered change to match.

**Blocked by:** 04 (Ranked times, reasons and Priority)

**Status:** done

**Source:** build plan W05; stories 3, 4, 5

- [x] The learner can edit all four on a phone, and Office can edit them for the learner
- [x] A "can't" time removes slots, and a "prefer" time ranks them higher, with tests
- [x] Marking a woman instructor as a must removes every other instructor
- [x] The screen makes clear which choices are always kept and which are met where possible
- [x] Existing lessons that break a new Need are pointed out, not moved silently

Verified with 379 backend tests, a frontend build, and a Chromium smoke test with
mocked API responses for the learner editor at 360 px and the Office editor.
