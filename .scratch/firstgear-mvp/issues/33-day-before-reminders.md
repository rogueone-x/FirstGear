# 33: Day-before reminders

**What to build:** Everyone with a lesson or test tomorrow gets an email at 6 PM.

**Blocked by:** 11 (Lesson change messages)

**Status:** done

**Source:** build plan W19; story 72

- [x] Moving the clock to 6 PM sends tomorrow's reminders
- [x] Each learner gets one reminder per lesson or test, even if the job runs again
- [x] Cancelled and unaccepted drafted lessons get none
- [x] The email gives time, instructor, vehicle and pick-up
- [x] A failed email is recorded and doesn't stop the others

`test_day_before.py` checks the 17:59/18:00 boundary, repeat runs, exclusions, reserved and date-only tests, captured mail and a failed first delivery.
