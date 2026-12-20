# Screens

What each screen shows, what it does, and how it behaves when things aren't normal. Principles and reasoning are in the [UX mental model](ux-mental-model.md). The full specification of these screens, with the reasons for each change, is [UX_REDESIGN.md](../UX_REDESIGN.md).

## Rules for every screen

- **One main button.** Everything else is quieter.
- **Say what happens.** "Cancel lesson, uses 1 of 9", not "OK".
- **Colour is never the only signal.** Pair it with words or a pattern.
- **Loading** keeps the layout still. **Errors** say what to do next and keep what was typed.
- **Empty** screens say what will appear and how to get started.
- **Alerts open the task**, not just the record. The task is in the address, so Reload and Back keep it.
- **Back** returns to the same filters and the same row. Leaving a form with changes asks first.
- **A saved change and its message are separate facts.** "Moved" never means "told", and "sent" never means "read".
- Screens work at 320 px wide without sideways scrolling, with touch targets of at least 44 px on phones.
- Use [glossary](../GLOSSARY.md) words, but plain ones for learners: "Late cancellation", not "Cutoff".

## Learner (phone)

Bottom tabs: **Today · Schedule · Progress · Course**

| Screen | Address | Shows |
|---|---|---|
| Today | `/learner` | What the school changed, the next step, and the next lesson |
| Schedule | `/learner/lessons` | Upcoming, then past |
| Lesson | `/learner/lessons/:id` | One lesson: what changed, move, cancel |
| Book | `/learner/lessons/book` | Free times for an included or Extra Lesson |
| Draft | `/learner/lessons/draft` | Every held lesson, with one button to accept them |
| Progress | `/learner/progress` | Skills weakest first, instructor notes, checklist |
| Practice test | `/learner/progress/practice` | One question at a time, then a review before submitting |
| Share | `/learner/progress/share` | Exactly what the viewer sees, then Create, Copy and Turn off |
| Course | `/learner/course` | Joining, licence and tests, and bill |
| Joining | `/learner/course/joining` | Papers and signature, each missing, submitted or checked |
| Licence and tests | `/learner/course/test` | Test state and attempts |
| Bill | `/learner/course/bill` | School fee with GST, government fees apart, payments, balance. Prints alone |
| Preferences | `/learner/preferences` | Pick-up and times |

- **Changed by the school:** old and new details on top, and "You can move or cancel this free of charge." A change of lesson stays on Today until the learner has opened it.
- **Under 3 hours to go:** Move is replaced by the reason. Cancel still works and says first what it uses.
- **Time just taken:** says so and offers fresh times, without losing the choice of lesson.
- **After a fail** the booking form uses unscheduled included lessons before offering paid extras. An Extra Lesson shows its GST-inclusive price before it is confirmed.
- **Signing** needs drawing for now. The screen offers help from Office to anyone who can't draw.

## Instructor (phone)

Bottom tabs: **Today · My hours**

| Screen | Address | Shows |
|---|---|---|
| Today | `/instructor` | The lesson to act on now, then the rest of the day |
| Lesson | `/instructor/lessons/:id` | Learner, car, pick-up, weakest skills. Complete and No-show |
| Incident | `/instructor/incidents/:id` | A breakdown they reported, and how far Office has got |
| My hours | `/instructor/hours` | Completed lessons, hours and pay for the month |

- **Complete:** weakest skills are listed but not rated. Only the skills tapped are saved.
- **Report breakdown:** confirms the car first. The report stays on Today until Office decides.
- **Ready for the driving test** is the instructor's own confirmation, apart from practice tests.

## Office (desktop)

Top navigation: **Today · People · Fleet · Business**, with search always visible. Search finds people by part of a name or phone. No match offers a new Enquiry with what was typed.

| Screen | Address | Shows |
|---|---|---|
| Today | `/office` | What needs action now, then what is coming, with the Schedule one tap away |
| Attention | `/office?view=attention` | Every Attention Item, by urgency |
| Schedule | `/office?view=schedule` | The day board, or the same day as an agenda list |
| Recovery Plan | `/office/recovery-plans/:id` | One incident: who to call, what is ready, what needs a decision |
| Unplaced lesson | `/office/unplaced-lessons/:id` | Closest slots, each with the Need it breaks |
| Scheduled lesson | `/office/schedule/lessons/:id` | Change or cancel one lesson |
| People | `/office/people` | Learners, Enquiries and Instructors, and drafting several courses |
| Enquiry | `/office/learners/enquiries/:id` | Follow-ups, Trial Lesson and Enrol |
| Learner | `/office/learners/:id` | Next for Office, with Schedule, Progress, Joining, Licence and tests, and Bill one step below |
| Instructor | `/office/instructors/:id` | Shifts, leave, affected lessons, details |
| Fleet | `/office/vehicles` | Status and next thing due |
| Vehicle | `/office/vehicles/:id` | Papers, affected lessons, expenses, fines, usage, service status |
| Business | `/office/business` | Overview, who owes, results and costs for a day, week or month |

### Recovery Plan
- **Waiting learner** comes first, with **Call** and then **Reached** or **No answer**.
- **Approve 4 moves and notify** applies only what Office reviewed. If someone else changed the plan, nothing is applied until the differences are reviewed.
- Other options stay closed until asked for. **Compare schedule** keeps the incident and the date.
- **Learners told** separates the in-app notice, the email and any call. Anyone whose email failed stays listed until reached.
- Approving moves lessons only. The car returns to service by its own button on its page.

| Lesson on the board | Look |
|---|---|
| Normal | Plain block |
| Affected, at its old place | Striped, labelled "Affected" |
| Proposed | Separate block, labelled "Proposed" |
| Needs a decision | Labelled "Needs a decision" |
| Moved | Labelled "Moved", with a green border |

### People
- **Enrolment and invitation are separate.** If the email fails, the learner is still enrolled and Office sends a new invitation, which ends the earlier link.
- **Draft courses:** select learners with a course and a valid licence. Results say how many lessons were held and how many remain.
- **Record leave:** leave that affects today opens its Recovery Plan. Later days raise an Attention Item, and **Prepare replacements for today** plans them when the day comes.
- **Test reservation:** a cancelled car reservation is flagged and can be made again without a new attempt. The RTO appointment stays.

### Fleet and Business
- **Fines:** FirstGear suggests who was driving. Nobody is responsible until Office confirms.
- **Payments** are read back before saving.
- Every Business figure has its period. "Not enough data yet" replaces 0% when nothing has happened. Print includes the whole report, whichever view is open. Export gives CSV.

## Older addresses

Emails and notices already sent keep working: `/learner/licence` with `#joining`, `#tests` or `#bill`, `/learner/lessons#book` and `#lesson-…`, `/learner/progress#practice`, `/office/learners`, `/office/instructors` and `#book-test` all open the matching new screen.

## Join FirstGear

`/join` opens without login and is linked from the login page. It asks for name, phone, car,
scooter or both, licence and optionally email, then says when the school will call. It makes an Enquiry,
not a login. If the number is already known the page looks the same, and Office sees what was
sent beside the person's record, with **Mark as handled**.

## Shared progress link

Progress previews the exact read-only view and provides Create, Copy and Turn off.
`/p/:token` opens on a phone without login: first name, lessons left, skills and
balance due and the next-step title. It never shows phone, address, documents
or payment history. Once turned off: “This link is no longer active”.
