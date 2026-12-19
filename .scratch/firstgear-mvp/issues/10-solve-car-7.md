# 10: Solve Car 7 on Office Today

**What to build:** The centrepiece of the demo. At 6:15 AM the breakdown jumps to the top of Office Today. Office calls Rohan, sees on the day board where each lesson would move and why, approves four fixes in one tap, then decides Arjun's car.

**Blocked by:** 07 (Adjust and approve a Recovery Plan); 08 (Day board); 09 (Attention Items, starting with licence dates)

**Status:** ready-for-agent

**Source:** build plan W08; stories 26, 28, 31, 32, 37

- [ ] The breakdown is the first Attention Item, and appears within 5 seconds without reloading
- [ ] A banner names the waiting learner, with a Call button
- [ ] The plan is docked below the board, and each lesson shows what changes, why this fix, and a way to choose another
- [ ] The board distinguishes affected, proposed, needs a decision, and moved, never by colour alone
- [ ] The main button states how many are ready, as in "Approve 4 and notify"
- [ ] After approving, the screen says how many are done and how many still need Office
- [ ] If the vehicle is still out, its lessons on later days raise a separate Attention Item
- [ ] The instructor's phone updates once Office approves
- [ ] The whole scene runs twice in a row from a fresh snapshot, and has an API test to run on every merge
