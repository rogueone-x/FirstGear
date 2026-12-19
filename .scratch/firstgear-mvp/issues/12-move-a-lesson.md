# 12: Move a lesson

**What to build:** A learner taps Move and the next best slot is already selected, with its reason. They can confirm in one tap or look at other free times.

**Blocked by:** 04 (Ranked times, reasons and Priority); 05 (Book a lesson safely)

**Status:** ready-for-agent

**Source:** build plan W04; stories 16, 17, 18, 21

- [ ] The best slot is preselected, and "See other free times" lists the rest, best first
- [ ] The search covers 7 days either side and never the past
- [ ] Choosing a full time offers the 3 closest alternatives
- [ ] Moving keeps the same lesson, and the old slot is held until the new one is secured
- [ ] Moving works just before and exactly at 3 hours, and is refused with `PAST_CUTOFF` just after, with tests
- [ ] After the Cutoff, the screen explains in plain words why it can't be moved
- [ ] Moving never uses up a lesson
- [ ] Works on a phone at 360 px wide
