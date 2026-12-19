# 14: Office changes a lesson by hand

**What to build:** Office selects any lesson on the day board and moves or cancels it. Because the school made the change, the learner can then move or cancel that lesson free of charge, even after the Cutoff.

**Blocked by:** 08 (Day board); 12 (Move a lesson); 13 (Cancel a lesson)

**Status:** done

**Source:** build plan W04, W08; stories 22, 23, 38

- [x] Office selects a lesson, then chooses a slot; no dragging is needed
- [x] Office may override only `LEARNER_AVAILABLE`, `WOMAN_INSTRUCTOR` and `ONE_A_DAY`, after a warning to agree it with the learner
- [x] Overriding any other Need is refused, and learners can't override at all
- [x] The learner sees old and new details side by side, with "You can move or cancel this free of charge"
- [x] A learner can move or cancel a lesson the school changed at any time before it starts, without using a lesson, with tests past the Cutoff
- [x] The change is recorded with who made it and why
- [x] Once lesson change messages (ticket 11) exist, the learner is told about changes made here too

## Comments

Verified in `test_office_changes.py`: manual moves and cancellations notify only
the affected learner, keep the reason private and do not duplicate notifications
on refused retries. A browser check confirmed the Office Call button after email
failure and the learner banner linking to the cancelled lesson.
