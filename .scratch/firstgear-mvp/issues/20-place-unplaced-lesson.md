# 20: Place an unplaced lesson

**What to build:** When a lesson can't be placed, Office gets an Attention Item with the closest options and the Need each one would break, and can place it from there.

**Blocked by:** 09 (Attention Items, starting with licence dates); 14 (Office changes a lesson by hand); 19 (Draft and accept a course)

**Status:** done

**Source:** build plan W06; story 14

- [x] An unplaceable lesson raises an item at once
- [x] Each option names in plain words the Need it would break
- [x] Office can place it with an allowed override, after a warning
- [x] Options that break any other Need are shown but can't be chosen
- [x] The item goes once the lesson is placed

Verified: 440 PostgreSQL API tests passed (30 of them new for this ticket), and `tsc`, lint and the
frontend build passed. The browser walkthrough covered Office Today and the item's own page at 360 px:
options that can't be chosen, the warning and placing with an override, a slot that has come free, a
slot taken while the form was open, and reopening a lesson that is already placed.

Decisions:
- Drafting saves an `unplaced_lessons` row for each lesson it can't place, since nothing else records
  that it tried. Lessons with no day left before the licence expires are tried on the last day, so
  they raise an item too, and break `ONE_A_DAY`.
- An item is due when the draft lapses or, once accepted, at the end of the day the lesson was meant for.
- Options are searched again on every read, inside the days that drafting searched, so one that has
  come free shows with no broken Need.
- An item also goes when its draft lapses or is replaced. If no lesson of a course could be placed,
  there is nothing to accept, so Office has until the draft lapses to act.
- A placed lesson counts as changed by the school, so the learner can move or cancel it free of charge.
- Lessons placed after the learner accepted her draft are `confirmed` at once. Before, they join the draft.
