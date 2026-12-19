# 31: Vehicle papers and services

**What to build:** Office sees every vehicle's papers and service dates in one place, is reminded before they fall due, and never sends out a vehicle with expired papers.

**Blocked by:** 03 (Free times that respect every Need); 09 (Attention Items, starting with licence dates)

**Status:** ready-for-agent

**Source:** build plan W17; stories 63, 64, 65

- [ ] Each vehicle shows insurance, RC, PUC, permit and service dates, plus who used it and when
- [ ] Each raises an Attention Item 14 days before it falls due, and renewing clears it
- [ ] Expired insurance, RC, PUC or permit removes the vehicle from free times and raises an item that lists its affected lessons
- [ ] A late service raises an item but doesn't block the vehicle
- [ ] Scooter 4's insurance item appears in the `monday` snapshot
