# 31: Vehicle papers and services

**What to build:** Office sees every vehicle's papers and service dates in one place, is reminded before they fall due, and never sends out a vehicle with expired papers.

**Blocked by:** 03 (Free times that respect every Need); 09 (Attention Items, starting with licence dates)

**Status:** done

**Source:** build plan W17; stories 63, 64, 65

- [x] Each vehicle shows insurance, RC, PUC, permit and service dates, plus who used it and when
- [x] Each raises an Attention Item 14 days before it falls due, and renewing clears it
- [x] Expired insurance, RC, PUC or permit removes the vehicle from free times and raises an item that lists its affected lessons
- [x] A late service raises an item but doesn't block the vehicle
- [x] Scooter 4's insurance item appears in the `monday` snapshot

Verified on PostgreSQL via the Office HTTP API with the fake clock and captured
mailer: vehicle list/detail and lesson history, 15/14-day notice boundaries and
renewals for all five kinds, each expired paper's slot rejection and affected
lesson, late service availability, and the Monday Scooter 4 item. Full backend
suite: 237 passed; Car 7 seed test: 1 passed separately. Frontend typecheck
passes; lint has one existing warning in `shared/ui/button.tsx`.
