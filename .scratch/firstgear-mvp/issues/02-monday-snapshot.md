# 02: Load the Monday snapshot

**What to build:** Anyone on the team can load the `monday` snapshot and see the school as it stands on Monday 11 January 2027 at 6:15 AM. Create only the tables scheduling needs: people, availability, courses, enrolments, instructors, shifts, leave, vehicles, due dates, breakdowns, lessons, licences and RTO tests. Later tickets add their own tables and seed rows.

**Blocked by:** 01 (Log in to your role's home)

**Status:** done

**Source:** build plan W01; supports story 13

- [x] Loading wipes and refills the database, and works twice in a row
- [x] All 12 cars, 6 scooters and 10 instructors exist, with the shifts, leave and Car 7 lessons in the demo and seed doc
- [x] Priya is on lesson 12 of 20, calculated from lesson records and not stored
- [x] The database itself refuses overlapping lessons for an instructor, vehicle or learner, including the pick-up buffer, with a test for each
- [x] The overlap checks are deferred, so two lessons can swap vehicles in one transaction
- [x] Demo controls set the clock, load a snapshot and log in as a seeded person, and don't exist when demo mode is off
- [x] Names, phone numbers and emails are made up and reach nobody real

Verified on PostgreSQL 18: 42 backend tests passed, including the Monday snapshot API and lesson constraints suites. The Car 7 seed test also passed on its own.
