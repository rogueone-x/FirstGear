# Screens

What each screen shows, what it does, and how it behaves when things aren't normal. Principles and reasoning are in the [UX mental model](ux-mental-model.md).

## Rules for every screen

- **One main button.** Everything else is quieter.
- **Say what happens.** "Cancel lesson, uses 1 of 9", not "OK".
- **Colour is never the only signal.** Pair it with words or a pattern.
- **Loading** keeps the layout still. **Errors** say what to do next and keep what was typed.
- **Empty** screens say what will appear and how to get started.
- Phone screens work at 360 px wide, with touch targets of at least 44 px.
- Use [glossary](../GLOSSARY.md) words, but plain ones for learners: "Late cancellation", not "Cutoff".

## Learner (phone)

Bottom tabs: **Home · Lessons · Progress · Licence & Bill**

### Home
- **Shows:** banners, next step, next lesson, lessons left, and the three tracks in one line each.
- **Main button:** whatever the next step needs.

| Situation | Next step shown |
|---|---|
| Documents or signature missing | "Finish joining" |
| No learner's licence yet | "Prepare for your learner's licence test" → practice tests |
| Drafted schedule waiting | "Your 20 lessons are ready" → review |
| Lessons under way | Next lesson |
| Balance due, driving test within 7 days | "Pay the rest before your test" |
| Test-Ready, no test booked | "We're booking your driving test" |
| Driving test booked | Date, time and car |
| Failed | "Book extra lessons" |
| Passed | Review request and next course |

If several apply, show the highest in this order: pay before test, test booked, latest driving result, finish joining, schedule waiting, then the rest.
After a fail the booking form uses unscheduled included lessons before offering paid extras. After a pass the review and Refresher enquiry go to Office by email.

### Lessons

When no included lessons remain to schedule, show Extra Lesson with the
GST-inclusive price before confirmation. Cancellation states whether the charge stays.
- **Shows:** upcoming, then past. Each has the date, time, instructor, vehicle and pick-up.
- **Drafted schedule:** a full list with **Accept all 20**. A drafted lesson can be changed first. It shows when the draft lapses and how many lessons are still unscheduled. After lapse, ask Office for a fresh draft.
- **Move:** the best slot is selected, with its reason. **See other free times** opens the list.
- **Full time:** "7:00 AM is full. Closest: 7:45 AM today, 7:00 AM Wednesday."
- **Under 3 hours to go:** Move is replaced by "It's less than 3 hours away, so this can't be moved." Cancel still works and warns first.
- **Changed by the school:** old and new details side by side, with "You can move or cancel this free of charge."
- **Slot just taken:** "That time has just gone", with fresh options.

### Progress

Office uses + and − on the Learner page to update counts such as “Simulator
2 of 4”. Learners see the same counts here. Refresher has no checklist.
- **Shows:** skills weakest first with level in words, instructor notes, checklist, practice tests.
- **Practice test:** one question per screen, 10 in all, then the score and what was wrong.
  Office sees Theory-Ready beside the learner on the Learners list after three consecutive passes.
- **Share my progress:** creates a link. Says exactly what the viewer will see, and can be turned off.

### Licence & Bill
- Joining shows missing, waiting and checked files. Choose each image once and draw the enrolment signature with a finger. Office can open and check each document on the learner page.
- **Shows:** documents, learner's licence dates, earliest driving test date, and tests.
- **Bill:** school fee, GST, government fees as their own section, payments and balance. Prints cleanly.

## Instructor (phone)

Bottom tabs: **Today · My hours**

### Today
- **Shows:** lessons in order, the next one expanded: learner, time, vehicle, pick-up address, phone, and three weakest skills.
- **Main button:** **Complete lesson**. Others: **No-show**, **Report breakdown**.
- **Complete:** tap skills practised, choose a level for each, add a note if needed, save. Pre-selects the weakest skills. Target: under 20 seconds.
- **Report breakdown:** confirm the vehicle, then "Office has been told. 5 lessons are affected." It updates once Office approves.
- **First lesson with a learner:** "New to you", with the last instructor's note.
- **Test-Ready:** on the Today card after teaching, suggest confirmation when
  all driving skills are rated above Needs work. Only eligible instructors can
  confirm or withdraw. Office Learner and Progress show the confirmer for the
  RTO driving test separately from Theory-Ready for the online test.
- **Empty:** "No lessons today", with the next working day.

### My hours
- **Shows:** completed lessons, hours and pay for the month.

## Office (desktop)

Top navigation: **Today · Learners · Instructors · Vehicles · Business**, with search always visible.
Search by part of a name or phone. Results open the Enquiry or Learner; no matches offer a new Enquiry.

### Today
Based on prototype variant C, with parts of B.

- **Top:** Attention Items as a row, most urgent first. Selecting one opens it below.
- **Middle:** the day board, vehicles against 6 AM to 8 PM. A switch shows instructors instead.
- **Bottom:** the selected Recovery Plan. Each lesson shows what changes, why this fix, and a way to choose another.
- **Waiting learner:** a banner with **Call**, above the plan.
- **Main button (ticket 10):** **Approve 4 fixes**. The number is how many are ready.
  Ticket 11 adds notification and changes the label to **Approve 4 and notify**.

| Lesson on the board | Look |
|---|---|
| Normal | Plain block |
| Affected, at its old place | Striped |
| Proposed | Outlined, joined by a line to its old place |
| Needs a decision | Solid, labelled "Decide" |
| Moved and told | Tick |

- **After approving (ticket 10):** "4 lessons moved. 1 lesson still needs you."
  Ticket 11 adds learner notifications and names any email failures, with a Call button.
- **Nothing wrong:** "Nothing needs fixing", with the day board.
- **Failed driving test:** Book a new date opens that learner’s booking form. The item clears when booked.
- **Unplaced lesson:** an Attention Item that opens the closest slots, each with the Need it breaks in plain words. Slots that break a Need Office can't override are shown, but can't be chosen. To place one that breaks a Need, Office confirms the learner has agreed, gives a reason, and is reminded to call them.
- **Changing by hand:** select a lesson, then choose a slot or cancel. A successful change sends a Home message and email. If email fails or is unavailable, the confirmation offers **Call**. The reason stays private.

### Learners
- **List:** name, phone, course, and where they are on each track. Filters: enquiries, waiting for licence, ready for test, owes money.
- **Draft selected courses:** select learners with a recorded valid licence. The results show how many lessons were drafted and how many remain unscheduled for each learner.
- **New enquiry:** one short form. A known phone number opens the existing record.
- **Learner page:** tracks and next step on top, then lessons, progress, documents, licence, bill and history.
- **Enrol:** Office selects a course on the Enquiry, filling in missing email,
  Refresher count and full licence if needed. Optionally record the first half.
  The email opens a password form, then the learner logs in.

### Instructors
- **List:** who is on shift now, today's lessons and hours this month.
- **Instructor page:** vehicle types, shifts, breaks, leave, pay rate.
- **Add leave for today:** opens its Recovery Plan if it affects a lesson. Lessons on later days raise an Attention Item.

### Vehicles
- **List:** status, next thing due, cost this month, breakdowns.
- **Vehicle page:** papers and service dates, expenses, breakdowns, fines, and who used it when.
- **Add a fine:** enter vehicle and time, see the lesson, then confirm or correct it.

### Business

Office can download the selected figures as CSV or print to PDF. The print
layout hides navigation and controls, keeps table rows together and retains dates.

The period applies to vehicle costs and breakdowns and both outcome ratios.
Each ratio shows the count, denominator and percentage, or “Not enough data yet”.
- **Switch:** today, this week, this month.
- **Shows:** income by course and by payment method, who owes money, cost and breakdowns per vehicle, first-try pass rate, enquiries that became learners, and hours and pay.
- **Export:** CSV, or print to PDF.
- Label every figure with its period. Show "Not enough data yet" instead of 0% when nothing has happened.

## Shared progress link

Progress previews the exact read-only view and provides Create, Copy and Turn off.
`/p/:token` opens on a phone without login: first name, lessons left, skills and
balance due and the next-step title. It never shows phone, address, documents
or payment history. Once turned off: “This link is no longer active”.
