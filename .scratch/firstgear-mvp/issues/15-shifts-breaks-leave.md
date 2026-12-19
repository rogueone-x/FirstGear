# 15: Shifts, breaks and leave

**What to build:** Office keeps each instructor's working times and the vehicle types they teach up to date, and scheduling follows.

**Blocked by:** 03 (Free times that respect every Need)

**Status:** ready-for-agent

**Source:** build plan W11; story 44

- [ ] Office sees who is on shift now and today's lessons for each instructor
- [ ] Office edits shifts, breaks, leave and vehicle types
- [ ] Each kind of edit changes what `GET /slots` returns, with tests
- [ ] An edit that clashes with confirmed lessons warns Office and lists them, and never removes them silently
- [ ] Invalid times are refused with the field at fault
