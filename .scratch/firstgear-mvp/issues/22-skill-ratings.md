# 22: Skill Ratings and handover

**What to build:** After a lesson, the instructor rates the skills practised in under 20 seconds. The next instructor sees what the learner struggles with, and so does the learner.

**Blocked by:** 21 (Instructor Today)

**Status:** done

**Source:** build plan W10; stories 40, 42, 43

- [x] Completing offers the skills for that vehicle type, with the weakest preselected
- [x] Each is rated Needs work, Getting there or Confident, with an optional note
- [x] A lesson is completed with ratings in under 20 seconds, timed on a phone
- [x] Instructor Today shows each learner's three weakest skills
- [x] An instructor new to a learner sees "New to you" and the last note
- [x] The learner's Progress tab shows skills weakest first, with instructor notes
- [x] A skill's current level is its latest rating
- [x] In the `monday` snapshot, Priya is weak at reverse parking and hill start, and confident at steering

Verified through PostgreSQL API tests and a 360 px emulated touch browser.
Today preselects up to three skills at Needs work or Getting there.

Physical-phone check: automated touch input in Chrome on an OPPO CPH2873,
using the Monday snapshot at 08:00 IST. From tapping Complete lesson on Priya's
lesson through rating both preselected skills, entering a note and seeing
“Lesson completed” took **2.52 seconds**. Both ratings and the note appeared
in Priya's Progress tab.
