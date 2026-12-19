# 40: After the test: retest or next course

**What to build:** A learner who fails is led to extra lessons and a new test date. One who passes is asked for a review and offered the next course.

**Blocked by:** 30 (One next step on Learner Home); 36 (Extra Lessons)

**Status:** done

**Source:** build plan W23; stories 85, 86

- [x] After a fail, Learner Home shows "Book extra lessons", and Office's Attention Item leads to booking a new date
- [x] The item goes once a new date is booked, and the new test is the next attempt
- [x] After a pass, Learner Home shows a review request and the next course
- [x] The learner gets one message after passing, not several
- [x] Both results count correctly towards the first-try pass rate

`test_after_test.py` verifies the result, rebooking, repeat pass, mail and first-try figures (0/1 then 1/2). Browser checks opened both booking forms and verified the email link.
