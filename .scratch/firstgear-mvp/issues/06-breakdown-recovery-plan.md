# 06: Breakdown builds a Recovery Plan

**What to build:** An instructor taps Report breakdown on their phone. The vehicle goes out of service, and Office can open a Recovery Plan listing each affected lesson with its proposed fix. Nothing moves and nobody is told yet. A plain list is enough here; ticket 10 builds the finished screen.

**Blocked by:** 04 (Ranked times, reasons and Priority)

**Status:** ready-for-agent

**Source:** build plan W07; stories 25, 27, 30, 34

- [ ] The instructor confirms the vehicle, then sees that Office has been told and how many lessons are affected
- [ ] The plan covers that vehicle's remaining lessons for the same day only, placed in Priority order
- [ ] Fixes follow the breakdown rounds in the scheduling engine doc, and each lesson keeps up to 3 alternatives
- [ ] The seeded Car 7 scene gives the expected plan in the demo and seed doc, including Rohan in Car 9 with Anil at 6:30 AM. Adjust seed data if it doesn't; never hard-code the answer
- [ ] Arjun's driving test, and any lesson with no valid option, has no chosen fix and says why
- [ ] The vehicle is offered to nobody until Office returns it to service
- [ ] Reporting the same breakdown twice doesn't create a second plan
