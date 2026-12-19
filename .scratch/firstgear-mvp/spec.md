# FirstGear MVP

Status: ready-for-agent

Vocabulary follows `GLOSSARY.md`. The design rationale is in `docs/ux-mental-model.md` and the original brief is `PROBLEM_STATEMENT.md`.

## Problem Statement

FirstGear Driving School trains about 120 new learners a month with 12 cars, 6 scooters and 10 instructors, and runs on WhatsApp, a whiteboard and paper folders. The state of the school lives in people's heads, so:

- Enquiries get forgotten, and details are asked for twice.
- The timetable is rebuilt by phone every morning. When a car won't start or an instructor is sick, learners are left waiting at their gates.
- A learner's progress disappears when their instructor changes.
- Licence dates are missed, and so are vehicle insurance and service dates.
- Nobody can say who was in a car when it was fined, how much the school earned, or who still owes money.

## Solution

One web app with three roles, built around a single idea: a learner's **Journey** and the school's **Day** meet at the **Lesson**.

- **Learners** (phone) see their next step, accept a ready-made course schedule, and move lessons themselves.
- **Instructors** (phone) see who is next and what that learner struggles with, and record progress in seconds.
- **Office** (desktop, includes the owner) sees what needs fixing now. Each problem is an **Attention Item** with a suggested fix. A breakdown produces a **Recovery Plan** that Office approves, after which learners are told.

The result is a functional prototype and a demo video, built by four people in 24 hours.

## User Stories

Tier 1 is what the demo depends on, Tier 2 completes the story, and Tier 3 is built last in its smallest version. Finish a tier before starting the next.

### Tier 1: the demo fails without it

**Access and profile**

1. As a user, I want to log in and land on my role's home screen, so that I immediately see what matters to me.
2. As a learner, I want only my own lessons, progress and bills to be visible to me, so that my information stays private.
3. As a learner, I want to save my pick-up address, so that the instructor comes to the right place.
4. As a learner, I want to mark times I prefer and times I can't do, so that my lessons fit around my life.
5. As a learner, I want to mark a woman instructor as a must, so that I am never given anyone else.

**Getting a schedule**

6. As a learner, I want my whole course scheduled for me, so that I don't make 20 separate bookings.
7. As a learner, I want to review the drafted schedule and accept it in one tap, so that I stay in control.
8. As a learner with an urgent driving test, I want my Priority to reflect lessons remaining and days left, so that I finish in time.
9. As a learner, I want no more than one lesson a day, so that I have time to absorb each one.
10. As a learner, I want to keep the same instructor and vehicle where possible, so that I build confidence.
11. As a learner without a learner's licence, I want to be told why I can't book road lessons yet and what to do next, so that I'm not stuck.
12. As Office, I want nobody scheduled on the road without a learner's licence, so that the school stays within the law.
13. As Office, I want no instructor, vehicle or learner to be double-booked, so that the Day actually works.
14. As Office, I want to hear about a lesson that can't be placed, with the closest options and the Need each would break, so that I can decide what to do.

**Changing a lesson**

15. As a learner, I want to see which times are free, so that I can choose one that suits me.
16. As a learner moving a lesson, I want the next best slot already selected with a reason, so that one tap is usually enough.
17. As a learner, I want to see other free times below the suggestion, so that the choice stays mine.
18. As a learner whose preferred time is full, I want the nearest alternatives, so that I'm not simply refused.
19. As a learner, I want to cancel a lesson, so that I don't waste anyone's time.
20. As a learner, I want to be told before confirming whether a cancellation will use up a lesson, so that there are no surprises.
21. As a learner, I want moving to be unavailable after the Cutoff, with the reason shown, so that I understand the rule.
22. As a learner, I want lessons cancelled by the school never to count against me, so that I'm treated fairly.
23. As a learner whose lesson the school has changed, I want to move or cancel it free of charge even after the Cutoff, so that I don't pay for the school's problem.
24. As a learner, I want my remaining lessons to count down by themselves, so that I always know where I stand.

**Disruption and recovery**

25. As an instructor, I want to report a breakdown in one tap, so that the right person knows at once.
26. As Office, I want a breakdown to appear at the top of Today, so that I can't miss it.
27. As Office, I want to see every affected lesson with its proposed fix, so that I don't work it out by hand.
28. As Office, I want each fix to show what changes and why it was chosen, so that I can trust it.
29. As Office, I want to choose a different fix for any lesson, so that I can use what I know.
30. As Office, I want lessons that need my decision kept apart from those already fixed, so that one hard case doesn't delay the rest.
31. As Office, I want to approve all ready fixes and notify learners in one tap, so that the morning is saved quickly.
32. As Office, I want to call a learner who is already waiting, so that they aren't left at the gate.
33. As Office, I want an instructor's absence handled in the same way as a breakdown, so that there is one thing to learn.
34. As Office, I want a broken-down vehicle kept out of scheduling until I return it to service, so that nobody is booked into it.
35. As Office, I want to be told if a fix stopped being valid before I approved it, so that I never approve a clash.
36. As a learner, I want an email and an in-app banner when my lesson changes, so that I know before I step outside.
37. As Office, I want to see the whole Day by vehicle and time, so that I understand the effect of a change.
38. As Office, I want to adjust or move any lesson by hand, so that I can handle the unexpected.

**Teaching and progress**

39. As an instructor, I want today's lessons in order with pick-up addresses, so that I know where to go.
40. As an instructor, I want a learner's weakest skills shown first, so that I can take over from a colleague.
41. As an instructor, I want to mark a lesson Complete or No-show, so that the record is right.
42. As an instructor, I want to rate the skills practised and add an optional note in under 20 seconds, so that I can keep to time.
43. As a learner, I want to see my Skill Ratings, so that I know what to work on.
44. As Office, I want to record shifts, breaks and leave, and which vehicle types an instructor can teach, so that scheduling reflects reality.

**Licence dates**

45. As Office, I want to record when a learner's licence was issued, so that road lessons open up.
46. As a learner, I want to see the earliest date I can take the driving test, so that I can plan.
47. As a learner, I want to see when my learner's licence runs out, so that I don't have to start again.

### Tier 2: completes the story

**Enquiry to enrolment**

48. As Office, I want to record an enquiry with its source, vehicle, licence status and pick-up address, so that nobody is forgotten.
49. As Office, I want a known phone number to open the existing record, so that I don't create duplicates.
50. As Office, I want to be reminded about an enquiry nobody has followed up after 24 hours, so that we don't lose a learner.
51. As an enquirer, I want to take a trial lesson, so that I can decide whether to enrol.
52. As an enquirer, I want my details carried over when I enrol, so that I don't repeat myself.
53. As a learner, I want to upload my ID, address proof and photo once, so that I'm not asked again.
54. As a learner, I want to sign the enrolment form on my phone, so that I don't need to visit.
55. As Office, I want to mark documents as checked, so that everyone knows they're in order.
56. As Office, I want to find a learner by name or phone from any screen, so that I can answer a call quickly.
57. As Office, I want to see where every learner stands on the Training, Licence and Payment tracks, so that nobody stalls unnoticed.

**Licence and test day**

58. As a learner, I want one clear next step, so that I don't have to understand the whole process.
59. As Office, I want to record driving test dates and results, so that the Journey stays up to date.
60. As Office, I want an Attention Item when a learner can take the driving test, and 30 days before their learner's licence runs out, so that no date is missed.
61. As a learner, I want the car I practised in reserved for my test, so that nothing is unfamiliar.
62. As Office, I want a test-day car swap to need my approval, so that it never happens silently.

**Vehicles**

63. As Office, I want each vehicle's insurance, RC, PUC, permit and service dates in one place, so that I can stop using folders.
64. As Office, I want a reminder 14 days before papers or a service fall due, so that I can act in time.
65. As Office, I want a vehicle with expired papers blocked from lessons, so that we don't break the law.
66. As Office, I want to record fuel, repair and insurance costs per vehicle, so that I know what each one costs.

**Money**

67. As Office, I want to record cash, card and UPI payments, so that income is in one place.
68. As a learner, I want to pay half on joining and the rest before my driving test, so that I can spread the cost.
69. As a learner, I want a bill that shows GST, with government licence fees apart from the school's fee, so that I know what I'm paying for.
70. As a learner, I want my price fixed when I enrol, so that later changes don't affect me.
71. As Office, I want an Attention Item when a balance is unpaid 7 days before a driving test, so that I can send a reminder.

**Messages and Business**

72. As a learner, I want an email the day before a lesson or test, so that I don't forget.
73. As Office, I want income by course and by payment method for today, this week and this month, so that I know how the school is doing.
74. As Office, I want a list of who owes money and how much, so that I can collect it.
75. As Office, I want running cost and breakdown count per vehicle, so that I can see which ones to replace.
76. As Office, I want the first-try pass rate, so that I can judge our teaching.
77. As Office, I want to know how many enquiries become learners, so that I can judge our follow-up.

### Tier 3: smallest version, built last

78. As a learner who has used up their course lessons, I want to book an extra lesson at ₹450, so that I can keep practising.
79. As Office, I want to tick off theory, road signs and simulator sessions, so that everything in the course is tracked.
80. As a learner, I want practice tests on road signs and traffic rules on my phone, so that I can prepare for the learner's licence test.
81. As Office, I want to see who is Theory-Ready, so that I know who to send for the online test.
82. As an instructor, I want to confirm that a learner is Test-Ready, so that nobody is sent too early.
83. As a learner, I want to share a read-only progress link and turn it off, so that the parent paying for my course can follow along.
84. As a parent, I want to open that link without an account, so that I can see progress and the balance due.
85. As a learner who failed, I want extra lessons and a new test date, so that I can try again.
86. As a learner who passed, I want to be asked for a review and offered the next course, so that I can continue with the school.
87. As Office, I want to enter a fine's vehicle and time and see who was in the vehicle, so that the fine reaches the right person.
88. As Office, I want to confirm or correct that match, so that nobody is blamed wrongly.
89. As an instructor, I want to see my taught hours and pay, so that I can trust my salary.
90. As Office, I want to export the Business figures, so that I can share them.

## Implementation Decisions

### Stack and shape

- A modular monolith: React, TypeScript and Vite on the front end, Django, Django REST Framework and PostgreSQL behind a REST API. `Suggestion.md` proposed FastAPI; the team chose Django instead.
- Login uses JWT. There are three roles: Learner, Instructor and Office. There is no Owner or Guardian role.
- Phone-first for Learner and Instructor, desktop-first for Office.
- Background jobs are management commands run on a timer by one small scheduler process. Open screens refresh by polling, so WebSockets aren't needed.

### Modules

- **Scheduling engine**: the deepest module. It takes a request and the state of the school, and returns ranked options. It has no knowledge of HTTP, email or screens.
- **Lessons**: lesson lifecycle, the Cutoff and the count of lessons left.
- **Disruption**: turns a breakdown or absence into a Recovery Plan and applies approved fixes.
- **People**: enquiries, learners, instructors, documents, Needs and Preferences.
- **Journey**: the three tracks, next step, licence dates, practice tests and Skill Ratings.
- **Vehicles**: papers, services, expenses, breakdowns and fines.
- **Money**: prices, bills, payments and instructor pay.
- **Attention**: evaluates fixed rules and lists Attention Items.
- **Messages**: sends email and creates in-app banners.
- **Business**: read-only figures calculated from the other modules.

### Scheduling engine

- It has three callers: drafting a course, moving a lesson and building a Recovery Plan. All three use the same rules.
- Method: generate candidate slots, discard any that break a Need, score the rest on Preferences, and return them ranked with a plain-language reason. Weighted scoring placed in Priority order is enough; no optimisation solver.
- Starts fall on 15-minute marks between 6 AM and 8 PM, and the lesson must end by 8 PM.
- Lessons last 30 minutes on a scooter, 45 in a car and 60 for Refresher.
- Home pick-up adds 15 minutes immediately before the lesson, during which the instructor and vehicle are busy.
- **Needs**: no overlap for instructor, vehicle or learner; right vehicle type; vehicle in service with valid papers; instructor qualified, on shift and not on a break or leave; woman instructor if marked a must; none of the learner's "can't" times; learner's licence issued and not expired (Refresher learners hold a full licence instead); at most one lesson a day per learner.
- **Preferences**: preferred times, same instructor, same vehicle, short travel and even spacing. Short travel compares pick-up areas, not routes.
- When nothing meets every Need, it returns the closest options, each naming the Need it would break. It never applies one.
- **Priority** is lessons remaining ÷ days left until the driving test. With no test booked, it counts to licence issue + 30 days, or to the licence's expiry once that date has passed. It is halved after lessons on 3 or more consecutive days. Refresher learners have a fixed value of 0.5. Days left is never less than 1.
- Priority decides the order of placement. It never displaces a confirmed lesson.

### Booking integrity

- Overlaps for instructor and vehicle, including the pick-up buffer, and for learner are also prevented by database exclusion constraints. The engine is not the only safeguard.
- Every confirmation checks validity again inside the same transaction. A slot that has gone returns a conflict with fresh options.

### Lessons

- States: drafted, confirmed, completed, no-show, cancelled by learner, cancelled by school.
- A completed lesson, a no-show, and a learner cancellation after the Cutoff each use up a lesson. Cancelling or moving before the Cutoff does not, and neither does any school cancellation.
- The Cutoff is 3 hours before the start. Moving is refused after it, while cancelling is still allowed.
- A lesson changed by the school is marked as such, and its learner can then move or cancel it without charge at any time before it starts.
- Lessons left is calculated from lesson records, not stored as a separate number.
- A trial lesson is free, limited to one per person, and as long as a normal lesson. It needs a learner's licence.

### Recovery Plan

- Reporting a breakdown takes the vehicle out of service and creates one plan covering that vehicle's remaining lessons that day. Later days are raised as a separate Attention Item if the vehicle is still out.
- For a breakdown, the engine tries another vehicle, then another instructor, then another time. For an absence it tries another instructor, then another time.
- A reserved test-day car always needs an Office decision.
- Approval is per plan but partial: every lesson with a chosen fix is applied, and undecided ones stay open. Fixes that are no longer valid are returned with new options, and the valid ones still go through.
- Learners are notified only after approval.
- The prototype settled this shape. `chosen` is empty when Office must decide:

```ts
type AffectedLesson = {
  lesson: LessonId
  options: { instructor: Id; vehicle: Id; start: Time; reason: string }[] // best first
  chosen: number | null // index into options
  decisionReason?: string // why the engine did not choose
  told: boolean
}
```

### Office Today

- The default layout is prototype variant C: the vehicle board first, with the plan docked below and lines showing lessons moving between vehicles. From variant B it takes the "why this fix" text and the banner for calling a waiting learner.
- Proposed changes look different from confirmed ones until approved. Colour is never the only signal.

### Attention Items

- They are calculated from current state by fixed rules, so an item disappears when its cause is fixed. There is no configurable automation builder.
- Default timings: enquiry not followed up, 24 hours; learner's licence expiry, 30 days; insurance, PUC, permit or service, 14 days; unpaid balance, 7 days before the driving test. Breakdowns, absences, unplaced lessons, expired papers and failed tests appear at once.

### Journey

- The tracks are Training, Licence and Payment. The next step is derived from all three.
- The driving test is allowed from day 30 after issue, and a learner's licence expires six months after issue.
- Theory-Ready means 3 practice tests passed in a row. Test-Ready is set only by an instructor.
- Skill Ratings have three levels: Needs work, Getting there and Confident. The skill list is fixed per vehicle type.

### Money

- Amounts are stored as whole paise.
- Prices: Two-Wheeler ₹3,500, Car Learner ₹7,500, Car + Licence ₹10,500, Refresher ₹700 a lesson, extra lesson ₹450. They are configurable and copied onto the enrolment.
- Listed prices include 18% GST, which the bill breaks out. Government fees are a separate line without GST.
- An unpaid balance never blocks lessons.
- Instructor pay is completed teaching hours × an hourly rate.

### Messages

- Email covers lesson changes, day-before reminders and payment reminders. Learners also see lesson changes as a banner.
- Email is asked for on enquiry and required to enrol.
- A failed email never undoes the action that triggered it. Office sees that it failed.

### Demo data

- A seeded school with 12 cars, 6 scooters, 10 instructors, current learners and several past months for the Business figures.
- The demo scene is a Monday at 6:15 AM. The app reads the time from one replaceable clock, so the scene can be set for the video and in tests.

## Testing Decisions

- **One seam: the HTTP API**, running against a real PostgreSQL database. Tests act as a Learner, Instructor or Office user and check what that user would see.
- Only two things are replaced at that seam: the clock and the outgoing email sender.
- A good test describes behaviour, such as "a learner who cancels 2 hours before has one fewer lesson left". It doesn't check internal calls, scores or table contents.
- There is no prior art, because the repo has no application code yet.

Cover first, in this order:

1. **Needs**: for each Need, the only otherwise suitable slot is never offered or accepted when it breaks that Need.
2. **Double booking**: two simultaneous requests for one slot give one success and one conflict with alternatives.
3. **Cutoff**: cancel and move just before, exactly at, and just after 3 hours, plus the exception for lessons the school changed. Exactly 3 hours before still counts as in time.
4. **Recovery Plan**: the Car 7 scene from breakdown to notification, including Arjun's test-day decision, partial approval and a fix that went stale.
5. **Priority**: the more urgent learner gets the contested slot, and a confirmed lesson is never displaced.
6. **Licence dates**: day 29 and day 30 for the driving test, and expiry at six months.
7. **Money**: GST breakdown, government fees kept apart, and the enrolment price surviving a price change.
8. **Access**: a learner can't read another learner's data, and a share link stops working once turned off.

Screens are checked by walking through the demo storyline by hand.

## Out of Scope

- Waiting List offers, preferred finish date, workload balancing and a hiring signal. Build these only if every tier is finished.
- Live maps, GPS, heatmaps and route planning.
- Booking by chat, WhatsApp integration and SMS.
- A payment gateway, refunds and full accounting.
- Switching course, QR check-in, OCR, offline mode, multiple languages and machine learning.
- Integration with the RTO or DigiLocker. Dates and results are entered by hand.
- Separate Owner and Guardian roles.
- A configurable automation engine.

## Further Notes

**Build order.** Agree the engine's inputs and outputs first, then build the engine, the Recovery Plan, and the learner and instructor screens. Screens can start against sample data. The Recovery Plan is the centrepiece of the demo, so it shouldn't wait.

**Demo storyline (working version).** Priya enquires, enrols and accepts a full schedule. Car 7 dies at 6:15 AM and Office recovers the morning. A substitute instructor sees Priya's weak reverse parking. Priya's licence dates lead to a passed test in the car used for practice. Office opens Business.

**Choices made while writing this spec, not yet confirmed by the team:**

- The Office Today layout (variant C with parts of B).
- Halving Priority after 3 days in a row, and 0.5 for Refresher.
- Requiring an email address to enrol.
- Limiting a Recovery Plan to lessons on the same day.
- Drafted schedules holding their slots for 24 hours, then lapsing.
- Letting Office knowingly override a learner's "can't" times, woman-instructor must or one-a-day limit when placing a lesson by hand, after agreeing it with the learner.

Build detail is in `docs/`: architecture, data model, scheduling engine, API contract, screens, build plan, and demo and seed data.

**Check before real use:** GST treatment and licence rules. The prototype relies on reasonable defaults, not professional advice.
