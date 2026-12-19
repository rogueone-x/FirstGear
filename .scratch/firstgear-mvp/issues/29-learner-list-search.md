# 29: Learner list and search

**What to build:** Office finds anyone by name or phone from any screen, and sees where every learner stands on all three tracks.

**Blocked by:** 24 (Bills and payments); 25 (Enrol an Enquiry); 28 (Driving tests and reserved car)

**Status:** done

**Source:** build plan W15; stories 56, 57

- [x] Search is on every Office screen and works on part of a name or phone number
- [x] The list shows Enquiries and Learners, with course and the Training, Licence and Payment Tracks
- [x] Filters cover enquiries, waiting for licence, ready for test, and owes money
- [x] The learner page shows the tracks on top, then lessons, progress, licence, bill and history
- [x] A search with no match offers to record a new Enquiry

Verified with `test_directory.py` and browser navigation from Business through no-match, new Enquiry, Priya's page and the Enquiries filter.
