# 28: Driving tests and reserved car

**What to build:** Office books a driving test. The car the learner practised in is reserved, and Office records the result afterwards.

**Blocked by:** 05 (Book a lesson safely); 09 (Attention Items, starting with licence dates); 18 (Learner's Licence dates)

**Status:** ready-for-agent

**Source:** build plan W16; stories 59, 61, 62

- [ ] A test can't be booked before day 30 or after the Learner's Licence expires
- [ ] Booking reserves the learner's practised car and an instructor, and blocks them for other lessons
- [ ] The test never uses up a course lesson
- [ ] Changing the reserved car always needs an Office decision, including in a Recovery Plan
- [ ] Office records passed or failed, with the attempt number
- [ ] Booking clears the "can now take the driving test" item, and a failed test raises one at once
- [ ] The learner sees the date, time and car
- [ ] Office can also record the date and result of the online test for a Learner's Licence
