# 10: Solve Car 7 on Office Today

**What to build:** The centrepiece of the demo. At 6:15 AM the breakdown jumps to the top of Office Today. Office calls Rohan, sees on the day board where each lesson would move and why, approves four fixes in one tap, then decides Arjun's car.

**Blocked by:** 07 (Adjust and approve a Recovery Plan); 08 (Day board); 09 (Attention Items, starting with licence dates)

**Status:** done

**Source:** build plan W08; stories 26, 28, 31, 32, 37

- [x] The breakdown is the first Attention Item, and appears within 5 seconds without reloading
- [x] A banner names the waiting learner, with a Call button
- [x] The plan is docked below the board, and each lesson shows what changes, why this fix, and a way to choose another
- [x] The board distinguishes affected, proposed, needs a decision, and moved, never by colour alone
- [x] The main button states how many are ready, as in "Approve 4 and notify"
- [x] After approving, the screen says how many are done and how many still need Office
- [x] If the vehicle is still out, its lessons on later days raise a separate Attention Item
- [x] The instructor's phone updates once Office approves
- [x] The whole scene runs twice in a row from a fresh snapshot, and has an API test to run on every merge

Ticket 10 uses “Approve 4 fixes” and counts moved lessons, not notifications: ticket 11
owns learner messages and email. Office Today polls every four seconds. The Car 7
HTTP scene runs twice from `monday` in `backend/tests/test_car_7_scene.py`;
the full PostgreSQL suite (333 tests) and frontend build pass. In an isolated
browser demo, the first Attention Item appeared without a reload 700 ms after
reporting; the board showed four outlined proposals, four connectors, affected
and undecided lessons, and the docked plan with Rohan's Call link. Approving
displayed “4 lessons moved. 1 lesson still needs you”, and Instructor Today
showed Priya's newly approved Car 3 lesson.
