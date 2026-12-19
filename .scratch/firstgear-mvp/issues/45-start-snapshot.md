# 45: `start` snapshot for scene 1

**What to build:** The opening scene can be reset and replayed: Priya isn't in the system yet, and by the end of it has joined and accepted 20 lessons.

**Blocked by:** 27 (Documents and signature)

**Status:** done

**Source:** build plan W27

- [x] Loading `start` sets the clock to Monday 21 December 2026, 10:00 AM, and Priya doesn't exist
- [x] Office records her Enquiry, enrols her with the licence she already has, and she signs and accepts 20 lessons in one tap
- [x] The scene runs twice in a row, resetting between takes
- [x] Both snapshots load cleanly from an empty database

`test_start_snapshot.py` loads both baselines from empty tables and runs two API takes through invitation, login, uploads, signing and one acceptance of 20 confirmed lessons.
