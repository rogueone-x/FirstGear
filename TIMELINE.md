# Timeline

Who builds which ticket, and when. Hours count from the start of the 24 hours, so 6:30 means six and a half hours in.

The times are **time boxes to steer by, not estimates**. The order matters more than the exact hour. What each ticket must do is in its own file, linked by number.

## Who owns what

| # | Member | Focus | Main Django apps | Tickets | Sleep |
|---|---|---|---|---|---|
| 1 | **rogueone-x (Aadith Anil)** | **In charge of the critical backend:** scheduling engine, Recovery Plans | `scheduling`, `automation` (Recovery Plans) | 10 | 10:00–14:00 |
| 2 | **Abhijith R Pillai** | Office screens, vehicles, Business | `fleet`, `instructors`, `analytics` | 9 | 12:00–16:00 |
| 3 | **Amala B** | Learner app, bills, messages | `learners`, `finance`, `notifications`, `licensing` | 11 | 12:00–16:00 |
| 4 | **Ajul T.M** | Seed data, instructor app, enrolment | `crm`, `courses`, `documents`, `learning`, `automation` (Attention Items) | 15 | 11:30–15:30 |

Everyone works on ticket 46, the rehearsal and video. The other three lanes were matched without knowing who is strongest at what, so swap them whole before hour 0 if another match is better.

## At a glance

Each column is one hour, showing the tickets worked on in it. `zz` is sleep, and `--` is preparation or spare time.

```
Hour       0     1     2     3     4     5     6     7     8     9     10    11
rogueone-x 01    --    03    03    04    04    06    06    07    07    zz    zz
Abhijith   --    --    08    08    15    15/31 31/32 --    --    --    10    10
Amala      --    --    18    18    05    05/13 13/12 12/17 17/24 24    24/11 11
Ajul       --    02    09    09/21 21/22 22    19    19/23 23/28 28    28/25 25

Hour       12    13    14    15    16    17    18    19    20    21    22    23
rogueone-x zz    zz    14    14/16 16/20 20/36 40    --    --    46    46    46
Abhijith   zz    zz    zz    zz    34    34/35 35/42 42/44 44    46    46    46
Amala      zz    zz    zz    zz    27    27/30 30/41 38    --    46    46    46
Ajul       zz    zz    zz    29    29/26 33/45 45/+  39/43 --    46    46    46
```

## Critical path

**01 → 02 → 03 → 04 → 06 → 07 → 10**, with 05 needed by 07. rogueone-x owns the backend part: 01, 03, 04, 06 and 07. Ajul owns 02, Amala owns 05 and Abhijith owns 10, the Office screen. They tell rogueone-x at once if one is running late.

The path finishes exactly at hour 12 with **no slack**, so any delay here delays the demo. If one of these is stuck for 30 minutes, the next free person joins it.

## Checkpoints

| Hour | Must be true | If not |
|---|---|---|
| 2 | 01 and 02 done. Everyone can run the app, log in as each role and load the seed data | Stop and fix it together |
| 8 | 03, 04, 05 and 06 done. The engine returns correct slots, and Car 7's plan is correct | Ajul leaves 23 and 28 and joins rogueone-x |
| 12 | 10 done. Car 7's plan is approved on screen, end to end | Abhijith and Amala finish it before sleeping. Tier 2 stops until it works |
| 18 | Tier 1 done. In Tier 2, only 30 and 35 are still being finished | Cut to the thinnest versions. Start nothing else in Tier 2 |
| 21 | Feature freeze. Fixes only | No exceptions |
| 24 | Video submitted | |

## Each member's plan

Tickets in **bold** are on the critical path. "Waiting for you" lists teammates who can't start a ticket until yours is merged.

### 1. rogueone-x (Aadith Anil)

| Hours | Ticket | Tier | Needs | Waiting for you |
|---|---|---|---|---|
| 0:00–1:00 | **[01](.scratch/firstgear-mvp/issues/01-login-role-home.md) Log in to your role's home** | 1 | none | Ajul (02) |
| 1:00–2:00 | Agree the API shapes with everyone, then sketch the engine's inputs and outputs |  |  |  |
| 2:00–4:00 | **[03](.scratch/firstgear-mvp/issues/03-free-times-needs.md) Free times that respect every Need** | 1 | 02 | Amala (05), Abhijith (15), Abhijith (31) |
| 4:00–6:00 | **[04](.scratch/firstgear-mvp/issues/04-ranked-times-priority.md) Ranked times, reasons and Priority** | 1 | 03 | Amala (12), Amala (17), Ajul (19) |
| 6:00–8:00 | **[06](.scratch/firstgear-mvp/issues/06-breakdown-recovery-plan.md) Breakdown builds a Recovery Plan** | 1 | 04 | – |
| 8:00–10:00 | **[07](.scratch/firstgear-mvp/issues/07-approve-recovery-plan.md) Adjust and approve a Recovery Plan** | 1 | 05, 06 | Abhijith (10), Amala (11) |
| 10:00–14:00 | *Sleep* |  |  |  |
| 14:00–15:15 | [14](.scratch/firstgear-mvp/issues/14-office-changes-lesson.md) Office changes a lesson by hand | 1 | 08, 12, 13 | – |
| 15:15–16:15 | [16](.scratch/firstgear-mvp/issues/16-absence-recovery.md) Recover from an instructor's absence | 1 | 07, 15 | – |
| 16:15–17:15 | [20](.scratch/firstgear-mvp/issues/20-place-unplaced-lesson.md) Place an unplaced lesson | 1 | 09, 14, 19 | – |
| 17:15–18:00 | [36](.scratch/firstgear-mvp/issues/36-extra-lessons.md) Extra Lessons | 3 | 05, 24 | – |
| 18:00–18:15 | *Spare: review, test or help the critical path* |  |  |  |
| 18:15–19:00 | [40](.scratch/firstgear-mvp/issues/40-after-the-test.md) After the test: retest or next course | 3 | 30, 36 | – |
| 19:00–21:00 | *Spare: fix bugs and run the Car 7 scene* |  |  |  |
| 21:00–24:00 | [46](.scratch/firstgear-mvp/issues/46-rehearse-and-film.md) Rehearse and film | – | 10, 35, 45 | – |

### 2. Abhijith R Pillai

| Hours | Ticket | Tier | Needs | Waiting for you |
|---|---|---|---|---|
| 0:00–2:00 | Install the tools, get the repo running, and build the day board layout from the prototype with sample data |  |  |  |
| 2:00–4:00 | [08](.scratch/firstgear-mvp/issues/08-day-board.md) Day board | 1 | 02 | rogueone-x (14) |
| 4:00–5:15 | [15](.scratch/firstgear-mvp/issues/15-shifts-breaks-leave.md) Shifts, breaks and leave | 1 | 03 | rogueone-x (16) |
| 5:15–6:30 | [31](.scratch/firstgear-mvp/issues/31-vehicle-papers.md) Vehicle papers and services | 2 | 03, 09 | – |
| 6:30–7:00 | [32](.scratch/firstgear-mvp/issues/32-vehicle-costs.md) Vehicle costs | 2 | 31 | – |
| 7:00–10:00 | *Spare: review, test or help the critical path* |  |  |  |
| 10:00–12:00 | **[10](.scratch/firstgear-mvp/issues/10-solve-car-7.md) Solve Car 7 on Office Today** | 1 | 07, 08, 09 | – |
| 12:00–16:00 | *Sleep* |  |  |  |
| 16:00–17:30 | [34](.scratch/firstgear-mvp/issues/34-business-income.md) Business: income and dues | 2 | 24 | – |
| 17:30–18:30 | [35](.scratch/firstgear-mvp/issues/35-business-outcomes.md) Business: vehicles, passes and conversion | 2 | 25, 28, 32, 34 | – |
| 18:30–19:15 | [42](.scratch/firstgear-mvp/issues/42-trace-a-fine.md) Trace a fine | 3 | 31 | – |
| 19:15–19:45 | *Spare: review, test or help the critical path* |  |  |  |
| 19:45–20:15 | [44](.scratch/firstgear-mvp/issues/44-export-business.md) Export Business figures | 3 | 35, 43 | – |
| 20:15–21:00 | *Spare: fix bugs and run the Car 7 scene* |  |  |  |
| 21:00–24:00 | [46](.scratch/firstgear-mvp/issues/46-rehearse-and-film.md) Rehearse and film | – | 10, 35, 45 | – |

### 3. Amala B

| Hours | Ticket | Tier | Needs | Waiting for you |
|---|---|---|---|---|
| 0:00–2:00 | Install the tools, get the repo running, and build the phone layout and bottom tabs with sample data |  |  |  |
| 2:00–3:15 | [18](.scratch/firstgear-mvp/issues/18-learners-licence-dates.md) Learner's Licence dates | 1 | 02 | Ajul (19), Ajul (28), Ajul (37) |
| 3:15–4:00 | *Spare: review, test or help the critical path* |  |  |  |
| 4:00–5:30 | **[05](.scratch/firstgear-mvp/issues/05-book-a-lesson.md) Book a lesson safely** | 1 | 03 | rogueone-x (07), Ajul (19), Ajul (26), Ajul (28), rogueone-x (36) |
| 5:30–6:15 | [13](.scratch/firstgear-mvp/issues/13-cancel-a-lesson.md) Cancel a lesson | 1 | 05 | rogueone-x (14) |
| 6:15–7:45 | [12](.scratch/firstgear-mvp/issues/12-move-a-lesson.md) Move a lesson | 1 | 04, 05 | rogueone-x (14) |
| 7:45–8:45 | [17](.scratch/firstgear-mvp/issues/17-needs-and-preferences.md) Learner Needs and Preferences | 1 | 04 | – |
| 8:45–10:15 | [24](.scratch/firstgear-mvp/issues/24-bills-and-payments.md) Bills and payments | 2 | 09 | Ajul (25), Ajul (29), Abhijith (34), rogueone-x (36) |
| 10:15–11:15 | [11](.scratch/firstgear-mvp/issues/11-lesson-change-messages.md) Lesson change messages | 1 | 07 | Ajul (33) |
| 11:15–12:00 | *Spare: review, test or help the critical path* |  |  |  |
| 12:00–16:00 | *Sleep* |  |  |  |
| 16:00–17:15 | [27](.scratch/firstgear-mvp/issues/27-documents-and-signature.md) Documents and signature | 2 | 25 | Ajul (45) |
| 17:15–18:15 | [30](.scratch/firstgear-mvp/issues/30-learner-next-step.md) One next step on Learner Home | 2 | 27, 28 | rogueone-x (40) |
| 18:15–19:00 | [41](.scratch/firstgear-mvp/issues/41-shared-progress-link.md) Shared progress link | 3 | 22, 24 | – |
| 19:00–20:00 | [38](.scratch/firstgear-mvp/issues/38-practice-tests.md) Practice tests and Theory-Ready | 3 | 18 | – |
| 20:00–21:00 | *Spare: fix bugs and run the Car 7 scene* |  |  |  |
| 21:00–24:00 | [46](.scratch/firstgear-mvp/issues/46-rehearse-and-film.md) Rehearse and film | – | 10, 35, 45 | – |

### 4. Ajul T.M

| Hours | Ticket | Tier | Needs | Waiting for you |
|---|---|---|---|---|
| 0:00–1:00 | Write the seed data for people, vehicles and Car 7's lessons, ready for ticket 02 |  |  |  |
| 1:00–2:00 | **[02](.scratch/firstgear-mvp/issues/02-monday-snapshot.md) Load the Monday snapshot** | 1 | 01 | rogueone-x (03), Abhijith (08), Amala (18) |
| 2:00–3:15 | [09](.scratch/firstgear-mvp/issues/09-attention-items.md) Attention Items, starting with licence dates | 1 | 02 | Abhijith (10), rogueone-x (20), Amala (24), Abhijith (31) |
| 3:15–4:30 | [21](.scratch/firstgear-mvp/issues/21-instructor-today.md) Instructor Today | 1 | 02 | – |
| 4:30–5:45 | [22](.scratch/firstgear-mvp/issues/22-skill-ratings.md) Skill Ratings and handover | 1 | 21 | Amala (41) |
| 5:45–6:00 | *Spare: review, test or help the critical path* |  |  |  |
| 6:00–7:45 | [19](.scratch/firstgear-mvp/issues/19-draft-and-accept.md) Draft and accept a course | 1 | 04, 05, 18 | rogueone-x (20) |
| 7:45–8:45 | [23](.scratch/firstgear-mvp/issues/23-record-enquiry.md) Record and follow up an Enquiry | 2 | 09 | – |
| 8:45–10:15 | [28](.scratch/firstgear-mvp/issues/28-driving-tests.md) Driving tests and reserved car | 2 | 05, 09, 18 | Amala (30), Abhijith (35) |
| 10:15–11:30 | [25](.scratch/firstgear-mvp/issues/25-enrol-enquiry.md) Enrol an Enquiry | 2 | 19, 23, 24 | Amala (27), Abhijith (35) |
| 11:30–15:30 | *Sleep* |  |  |  |
| 15:30–16:30 | [29](.scratch/firstgear-mvp/issues/29-learner-list-search.md) Learner list and search | 2 | 24, 25, 28 | – |
| 16:30–17:00 | [26](.scratch/firstgear-mvp/issues/26-trial-lesson.md) Trial Lesson | 2 | 05, 23 | – |
| 17:00–17:30 | [33](.scratch/firstgear-mvp/issues/33-day-before-reminders.md) Day-before reminders | 2 | 11 | – |
| 17:30–18:15 | [45](.scratch/firstgear-mvp/issues/45-start-snapshot.md) `start` snapshot for scene 1 | 3 | 27 | – |
| 18:15–18:45 | [37](.scratch/firstgear-mvp/issues/37-course-checklist.md) Course checklist | 3 | 18 | – |
| 18:45–19:15 | [39](.scratch/firstgear-mvp/issues/39-confirm-test-ready.md) Confirm Test-Ready | 3 | 22 | – |
| 19:15–19:45 | [43](.scratch/firstgear-mvp/issues/43-instructor-hours-pay.md) Instructor hours and pay | 3 | 21 | Abhijith (44) |
| 19:45–21:00 | *Spare: fix bugs and run the Car 7 scene* |  |  |  |
| 21:00–24:00 | [46](.scratch/firstgear-mvp/issues/46-rehearse-and-film.md) Rehearse and film | – | 10, 35, 45 | – |

## Last three hours

| Hours | rogueone-x | Abhijith | Amala | Ajul |
|---|---|---|---|---|
| 21:00–22:00 | Fix engine and Recovery Plan bugs | Fix Office bugs | Fix learner app bugs | Load both snapshots from empty, and check nothing on screen is real |
| 22:00–23:00 | Rehearse scene 2 twice | Plays Office | Plays Priya | Plays the instructors, and resets between takes |
| 23:00–23:40 | Record | Plays Office | Plays Priya | Plays the instructors |
| 23:40–24:00 | Submit | Check the video plays | Check the links | Keep the backup recording |

Record a backup of scene 2 as soon as it works, around hour 12.

## Working rules

1. **Merge small and often.** A ticket is finished when it is merged and shown to one other person.
2. **Say when you merge.** Tell everyone listed under "Waiting for you".
3. **Blocked?** Take your next ticket whose blockers are done, then help the critical path.
4. **Change the API contract first**, then the code, and tell the others.
5. **Run the Car 7 test on every merge** once ticket 10 is in.
6. **Stay in your own apps.** If you need a change in someone else's, ask them.
7. **Before you sleep,** merge or push your work and leave a note on anything unfinished.

## If you fall behind

Use the spare time first, then cut in this order: export (44), the next course offer and review request (part of 40), practice tests down to 5 questions (38), payment and document screens down to Office-only forms (24, 27), and the instructor view of the day board (part of 08).

**Never cut** the engine (03, 04), the Recovery Plan (06, 07), Office Today (10), moving a lesson (12) or the shared progress link (41).
