# 02: Load the Monday snapshot

**What to build:** Anyone on the team can load the `monday` snapshot and see the school as it stands on Monday 11 January 2027 at 6:15 AM. Create only the tables scheduling needs: people, availability, courses, enrolments, instructors, shifts, leave, vehicles, due dates, breakdowns, lessons, licences and RTO tests. Later tickets add their own tables and seed rows.

**Blocked by:** 01 (Log in to your role's home)

**Status:** ready-for-agent

**Source:** build plan W01; supports story 13

- [ ] Loading wipes and refills the database, and works twice in a row
- [ ] All 12 cars, 6 scooters and 10 instructors exist, with the shifts, leave and Car 7 lessons in the demo and seed doc
- [ ] Priya is on lesson 12 of 20, calculated from lesson records and not stored
- [ ] The database itself refuses overlapping lessons for an instructor, vehicle or learner, including the pick-up buffer, with a test for each
- [ ] The overlap checks are deferred, so two lessons can swap vehicles in one transaction
- [ ] Demo controls set the clock, load a snapshot and log in as a seeded person, and don't exist when demo mode is off
- [ ] Names, phone numbers and emails are made up and reach nobody real
