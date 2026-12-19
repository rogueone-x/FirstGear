# 19: Draft and accept a course

**What to build:** As soon as a learner's licence is recorded, their whole course is scheduled. The learner reviews all the lessons and accepts them in one tap.

**Blocked by:** 04 (Ranked times, reasons and Priority); 05 (Book a lesson safely); 18 (Learner's Licence dates)

**Status:** done

**Source:** build plan W03; stories 6, 7, 8, 11

- [x] Recording a licence drafts every lesson still to schedule, spread as described in the scheduling engine doc
- [x] Accept all confirms every drafted lesson, and any single lesson can be changed first
- [x] The screen shows when the draft lapses; after 24 hours its slots are released, and accepting gives `DRAFT_LAPSED`
- [x] A lapsed course can be drafted again
- [x] Office can draft for several learners at once, in Priority order
- [x] Without a licence, the learner is told why road lessons are closed and what to do next
- [x] Lessons that can't be placed stay unscheduled and are shown as such

Verified after integrating latest main: 376 PostgreSQL tests passed, both Car 7
tests passed separately, and the frontend build and lint passed. The browser
walkthrough covered licence recording, review and change at 360 px, acceptance,
lapse, and Office batch draft and re-draft with unscheduled counts.
