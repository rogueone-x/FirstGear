# FirstGear: UX mental model

The shared picture of how FirstGear should work for the people using it. Capitalised terms, such as **Lesson**, are defined in [GLOSSARY.md](../GLOSSARY.md). Requirements come from [PROBLEM_STATEMENT.md](../PROBLEM_STATEMENT.md). Ideas were also drawn from [Suggestion.md](../Suggestion.md).

Context: a 24-hour hackathon, four people, delivering a functional prototype and a demo video.

## 1. The core idea

A learner's **Journey** takes weeks. The school's **Day** takes hours. They meet at the **Lesson**.

```
 JOURNEY (one person, weeks)   enquiry → course → learner's licence → driving test → passed
                                             │
                                          LESSON   = learner + instructor + vehicle + time
                                             │
 DAY (whole school, hours)     6 AM ─────────┴──────────────────────────────── 8 PM
```

Anything that threatens either line becomes an **Attention Item** with someone responsible, a deadline and a suggested fix.

One **Lesson** record feeds the rest of the product, so nobody enters the same fact twice:

| A completed or scheduled Lesson tells us | Used for |
|---|---|
| That a lesson was used | Lessons left, extra lesson charges |
| Which skills were practised | Progress, handover to the next instructor |
| Who taught, and for how long | Instructor pay |
| Who was in which vehicle, and when | Tracing fines, reserving the test-day car |
| How much each vehicle is used | Cost per car |

## 2. Principles

1. **Answer the question first.** Each home screen answers one question. Modules are places to drill into.
2. **The engine proposes, people decide.** Every suggestion says why it was chosen and can be changed.
3. **Never just say no.** A full slot shows the nearest alternatives and a **Waiting List**.
4. **Show the consequence before the tap.** "This will use 1 of your 8 remaining lessons."
5. **Ask once.** Details given as an **Enquiry** carry through to the driving test.
6. **Nothing is missed silently.** Every date that matters raises an Attention Item before it passes.

## 3. Roles and screens

There are three roles. The owner is part of **Office**. A parent is not a role: the learner shares a read-only progress link.

| Role | Home answers | Screens |
|---|---|---|
| **Learner** (phone) | "What's my next step?" | Home · Lessons · Progress · Licence & Bill |
| **Instructor** (phone) | "Who's next, and what do they need?" | Today · My hours |
| **Office** (desktop) | "What needs fixing now?" | Today · Learners · Instructors · Vehicles · Business |

**Learner**
- **Home**: next step, next lesson, lessons left, and a banner for urgent changes.
- **Lessons**: upcoming and past. Book, move or cancel.
- **Progress**: Skill Ratings, practice tests and the share link.
- **Licence & Bill**: licence dates, documents, amounts paid and owed.

**Instructor**
- **Today**: lessons in order, with pick-up address. Each opens the learner's weakest skills first. Buttons: Complete, No-show, Report breakdown.
- **My hours**: hours taught and pay, calculated from completed lessons.

**Office**
- **Today**: Attention Items beside the day board (instructors and vehicles against time).
- **Learners**: enquiries and learners, showing each person's place on all three tracks.
- **Instructors**: shifts, breaks, leave, today's lessons, hours and pay.
- **Vehicles**: papers, services, fuel, breakdowns and fines, per vehicle.
- **Business**: see section 8.
- **Search** is on every Office screen.

**Shared progress link**: skills, lessons left, next step and balance due. No login, and the learner can turn it off.

## 4. The Journey

Three tracks run in parallel. A single **next step** sits above them, so the learner never has to work out which one matters.

| Track | Steps |
|---|---|
| **Training** | Theory → Lessons → Test-Ready |
| **Licence** | Documents → learner's licence test → licence issued → 30-day wait → driving test → passed |
| **Payment** | Part paid → fully paid |

- **Before the learner's licence is issued**, no road lessons are scheduled, trials included. Theory classes, the road signs class and simulator sessions are a checklist that Office ticks off ("Simulator 2 of 4"). Practice tests fill the wait.
- **Theory-Ready** comes from practice tests. **Test-Ready** is confirmed by an instructor. These are separate, because one is about the online test and the other about driving.
- **Test day**: the car the learner practised in is reserved. Swapping it needs Office approval.
- **Fail**: extra lessons, then a new test date.
- **Pass**: a review request and an offer of the next course.
- **Refresher** learners already hold a licence, so they have no Licence track.

## 5. Scheduling

One engine is used at three moments: drafting a course, moving a lesson and recovering from a disruption.

| Needs: never broken | Preferences: met where possible |
|---|---|
| No double-booked instructor, vehicle or learner | Preferred time slots |
| Right vehicle type, roadworthy, papers valid | Same instructor as last time |
| Instructor qualified for that vehicle type | Same vehicle as last time |
| Instructor on shift, not on a break or leave | Short travel between pick-ups |
| Woman instructor, if marked a must | Even spacing of lessons |
| Times the learner marked "can't" | Preferred finish date |
| Learner's licence issued | Balanced workload between instructors |
| At most one lesson a day per learner | |
| Between 6 AM and 8 PM | |

Lessons last 30 minutes on a scooter, 45 in a car and 60 for Refresher. Home pick-up adds a fixed 15-minute buffer, so learners still get their full time.

**When no slot meets every Need**, Office gets an Attention Item showing the closest options and which Need each would break. The engine never breaks one by itself.

### Priority

**Priority = lessons remaining ÷ days left until the driving test.**

- With no test booked, count to the earliest possible date (licence issue + 30 days). If that has passed, count to the licence's expiry.
- It drops for someone who has had lessons 3 or more days in a row.
- Refresher learners have a fixed normal Priority.
- It decides who gets open or freed slots, and who is placed first in a Recovery Plan. It never takes a confirmed Lesson from someone else.

### Why "no" needs designing

There are 18 vehicles but only 10 instructors, so at most 10 lessons can run at once. With one instructor sick, at most 9 of the 15 learners can have 7 AM. The rest need good alternatives.

## 6. Lesson rules

| What happened | Uses up a lesson? |
|---|---|
| Completed | Yes |
| Learner cancels after the Cutoff | Yes |
| Learner doesn't show up | Yes |
| Learner cancels or moves it before the Cutoff | No |
| School cancels, at any time | No |

- The **Cutoff** is 3 hours before the start. After it, moving is disabled and cancelling still works.
- If the school changes a lesson, the learner can move or cancel it free of charge, even after the Cutoff.
- Once the course lessons are used up, extra lessons cost ₹450 each.

## 7. Key flows

### Enquiry to first lesson
1. Office records the enquiry: name, phone, source, vehicle, licence status, pick-up address. A matching phone number opens the existing record.
2. An enquiry nobody has followed up becomes an Attention Item.
3. Optional trial lesson.
4. On enrolling, the person adds only what is missing: course, documents, signature, and their Needs and Preferences.
5. Once the learner's licence is issued, the engine drafts the whole course. The learner accepts it in one tap.

### Moving a lesson
1. The learner taps Move. The next best slot is already selected, with a reason: "Same instructor, your usual time".
2. "See other free times" lists every valid slot, best first.
3. If the slot they want is full, they join the Waiting List.

### Recovery Plan: Car 7 won't start at 6:15 AM
1. The instructor taps **Report breakdown**. It goes to the top of Office Today, with a button to call the waiting learner.
2. The Recovery Plan lists each affected lesson with its fix: "7:00 Priya: Car 7 → Car 3, same instructor, same time".
3. Lessons that can't be fixed are listed separately, with the closest options.
4. Office adjusts anything it wants, then taps **Approve and notify**.
5. Lessons move, and learners get an email and an in-app banner.

A sick instructor uses the same screen. The engine keeps the time if it can, changing the car or instructor first.

### After a lesson
The instructor taps Complete, picks the skills practised, rates each **Needs work / Getting there / Confident**, and can add a note. Target: under 20 seconds.

### A traffic fine arrives
Office enters the vehicle and time. The app finds the matching lesson and suggests the instructor and learner. Office confirms. If no lesson matches, Office enters who had the vehicle.

### What raises an Attention Item

| Trigger | Default timing | Suggested fix |
|---|---|---|
| Breakdown or absent instructor | At once | Review the Recovery Plan |
| Lessons on later days of an instructor's leave | At once | Review the instructor, then save the leave again on the day to plan them |
| Lesson with no valid slot | At once | Pick from the closest options |
| Enquiry not followed up | After 24 hours | Call them |
| Learner's licence running out | 30 days before | Book a driving test |
| Learner can now take the driving test | Day 30 | Book a driving test |
| Insurance, PUC or service due | 14 days before | Renew or book a service |
| Vehicle papers expired | At once; vehicle blocked | Renew, and review affected lessons |
| Balance unpaid before the driving test | 7 days before | Send a payment reminder |
| Driving test failed | At once | Add lessons and a new date |

These are fixed rules, not a configurable automation builder.

## 8. Business view

Switches between today, this week and this month, and exports to PDF or CSV for sharing.

- Income by course, extra lessons and licence services, and by cash, card and UPI
- Who still owes money
- Running cost and number of breakdowns per vehicle
- First-try pass rate
- Enquiries that became learners
- Instructor hours and pay

Each learner's bill shows GST, with government licence fees apart from the school's fee. A learner keeps the price they enrolled at, even if the course price later changes.

## 9. Scope for 24 hours

The 58 required (P0) items in [Suggestion.md](../Suggestion.md), split by how much the MVP depends on them. Finish a tier before starting the next. Tier 3 items are still in the problem statement or support it, so build their smallest version rather than skipping them.

### Tier 1: the demo fails without it

| Area | Feature | MVP version |
|---|---|---|
| People | Role-based access | Three roles, simple login |
| People | Learner profile | Pick-up address, Needs and Preferences |
| Scheduling | Conflict-free allocation | The engine, with every Need enforced |
| Scheduling | Shifts, breaks, leave, vehicle availability | Seeded, editable by Office |
| Scheduling | Book, move, cancel | Best slot first, other free times below |
| Scheduling | Lesson length and lessons left | By course, counted automatically |
| Scheduling | Late cancellation | The Cutoff rules in section 6 |
| Scheduling | Reassignment after a disruption | Recovery Plan |
| Scheduling | Approval and manual override | Approve, or adjust a lesson first |
| Instructors | Profiles, shifts and leave | Includes vehicle types they can teach |
| Instructors | Assigned timetable | Instructor Today |
| Instructors | Attendance and completion | Complete or No-show |
| Progress | Skill assessment | Three-level Skill Ratings |
| Progress | Completed and remaining lessons | On Learner Home |
| Progress | Instructor handover | Weakest skills first |
| Licence | Licence status | Blocks road lessons until issued |
| Licence | 30-day eligibility | Calculated; Priority needs it |
| Licence | Six-month validity | Calculated; Priority needs it |
| Vehicles | Availability and assignment history | Taken from lessons |
| Vehicles | Breakdown records | Report breakdown button |
| Vehicles | Replacement vehicle | Part of the Recovery Plan |
| Messages | Breakdown and rescheduling notices | Email and banner |
| Messages | In-app notifications | Attention Items and learner banner |

### Tier 2: completes the story

| Area | Feature | MVP version |
|---|---|---|
| People | Enquiries | One short form, with source |
| People | Trial lesson and enrolment | Same record carries over |
| People | Documents and enrolment form | Upload, phone signature, Office ticks "checked" |
| People | Learner search and history | Search by name or phone |
| Licence | RTO appointments and reminders | Date and result, with Attention Items |
| Licence | Test-day vehicle | Reserve the car they practised in |
| Vehicles | Papers | Expiry dates; expired papers block the vehicle |
| Vehicles | Service and renewal reminders | Attention Items |
| Vehicles | Fuel, repair and insurance costs | One expense form |
| Money | Fees, instalments, balances | Half on joining, rest before the test |
| Money | Cash, card and UPI records | Entered by Office |
| Money | GST invoice | Simple printable bill |
| Money | Government fees kept apart | Separate line on the bill |
| Messages | Lesson and test reminders | Email the day before |
| Messages | Licence, insurance and service alerts | Attention Items |
| Messages | Payment and enquiry follow-ups | Attention Items |
| Business | Income by course and period | Today, week, month |
| Business | Money owed and running costs | Totals and a list of who owes |
| Business | Enquiry conversion | One figure |
| Business | First-try pass rate | One figure |
| Business | Cost and breakdowns per vehicle | One table |

### Tier 3: smallest version, built last

| Area | Feature | MVP version |
|---|---|---|
| Scheduling | Extra lessons | Book at ₹450, added to the bill |
| Progress | Theory and simulator tracking | Checklist |
| Progress | Parent access | Shared read-only link |
| Progress | Practice tests | A small question bank |
| Progress | Test-Ready | One instructor toggle |
| Licence | Failed test and retest | Attention Item to add lessons and a date |
| Licence | Review and next course | One message after passing |
| Vehicles | Usage log and fine tracing | Look up the lesson by vehicle and time |
| Instructors | Hours and pay | Completed hours × rate |
| Money | Extra billing, refunds, adjustments | Extra lessons only; no refunds |
| Money | Salaries and vehicle expenses | Feed the Business totals |
| Money | Daily, weekly, monthly reports | The Business period switch |
| Business | Teaching hours | One table |
| Business | PDF and CSV export | CSV, plus the browser's print to PDF |

**Seeded or simulated:** past months behind the Business charts, and online payment.

**If there is still time:** Waiting List offers, preferred finish date, workload balancing, and a "lessons we couldn't place" figure that shows when to hire. Until the Waiting List exists, a full slot shows only the nearest alternatives.

**Not now:** live maps, GPS and route planning, booking by chat, WhatsApp integration, QR check-in, a payment gateway, refunds, switching course, OCR, offline mode, multiple languages and machine learning.

Build the Recovery Plan straight after the engine. It is the centrepiece of the demo, so it shouldn't wait until the end.

## 10. Demo storyline (working version)

1. Priya enquires, enrols and gets her full schedule in one tap.
2. Monday, 6:15 AM: Car 7 dies. Office fixes the morning in one tap. **Spend the most time here.**
3. A substitute instructor opens her progress and sees that reverse parking is weak.
4. Her licence dates lead to test day, in the car she practised in. She passes.
5. Office opens Business: income, dues, cost per car and pass rate.

## 11. Assumptions

The problem statement doesn't settle these. Keep them easy to change.

- A trial lesson is free, one per person, and as long as a normal lesson.
- Listed course prices include 18% GST. Government fees carry none. Check this before real use.
- Half is paid on joining and the rest before the driving test. An unpaid balance doesn't block lessons.
- Theory-Ready means 3 practice tests passed in a row.
- A no-show uses up a lesson. The statement mentions only late cancellations.
- Attention Item timings are the defaults in section 7.
