# API contract

REST and JSON under `/api`. This is the agreement that lets four people work at once: change it here first, then tell the others.

## Conventions

- Send `Authorization: Bearer <token>`.
- Times are ISO 8601 with an offset. Money is whole paise, in fields ending `_paise`.
- `me` means the logged-in learner or instructor.
- **Roles:** L = Learner, I = Instructor, O = Office.
- Refer to people, instructors and vehicles as `{ "id", "name" }`, so screens needn't look names up.

Errors always look like this:

```json
{ "code": "SLOT_TAKEN", "message": "That time has just gone.", "options": [] }
```

| Status | Codes |
|---|---|
| 401, 403, 404 | `NOT_LOGGED_IN`, `NOT_ALLOWED`, `NOT_FOUND` |
| 409 | `SLOT_TAKEN`, `PAST_CUTOFF`, `NEEDS_LICENCE`, `NO_LESSONS_LEFT`, `ALREADY_EXISTS`, `DRAFT_LAPSED` |
| 429 | `TOO_MANY_REQUESTS`, `TOO_MANY_INVITATIONS` |
| 422 | `INVALID`, with the field at fault in `field` |
| 500 | `SERVER_ERROR` |

`SLOT_TAKEN` includes fresh `options`. `message` is safe to show to the user.

## Shared shapes

```ts
type Option = {
  instructor: Ref; vehicle: Ref
  starts_at: string; ends_at: string
  reason: string                 // "Same instructor, your usual time"
}

type NearMiss = {
  instructor: Ref; vehicle: Ref
  starts_at: string; ends_at: string
  breaks: string[]               // Needs, for example ["WOMAN_INSTRUCTOR"]
}

// An option for a lesson that drafting couldn't place. Its `breaks` are in plain words.
type PlacingOption = {
  instructor: Ref; vehicle: Ref
  starts_at: string; ends_at: string
  breaks: { need: string; text: string; can_override: boolean }[]   // empty when nothing is broken
  can_choose: boolean            // false if any broken Need is not overridable
}

type Lesson = {
  id: string
  kind: "trial" | "course" | "extra" | "test"
  status: "drafted" | "confirmed" | "completed" | "no_show"
        | "cancelled_by_learner" | "cancelled_by_school"
  learner: Ref; instructor: Ref; vehicle: Ref
  starts_at: string; ends_at: string
  pickup_address: string | null
  number: number | null          // 12, as in "lesson 12 of 20"
  can_move: boolean
  can_cancel: boolean
  cancel_uses_lesson: boolean    // drives the warning before cancelling
  changed_by_school: boolean
  changed_from: {                // before the school moved it; null once the learner moves it
    instructor: Ref; vehicle: Ref; starts_at: string; ends_at: string
  } | null
}

type AttentionItem = {
  key: string                    // stable, for example "licence-expiry:42"
  kind: string
  urgency: "now" | "soon"
  title: string; detail: string
  due_at: string | null
  action: { label: string; target: string }
}
```

The server decides `can_move`, `can_cancel` and `cancel_uses_lesson`. Screens never work out the Cutoff themselves.

## Login

| Method and path | Who | Does |
|---|---|---|
| `POST /login` | all | Email and password → `token` and `role`. Wrong ones give 401 `NOT_LOGGED_IN`. A token lasts 12 hours |
| `GET /me` | L I O | Current user: `id`, `email`, `role`, and `learner` or `instructor` as a reference (both `null` for Office) |
| `POST /set-password` | all | From the link emailed on enrolment |

## Learner

| Method and path | Who | Does |
|---|---|---|
| `GET /learners/me/home` | L | `next_step: {title,detail,target}`, `tracks: {training,licence,payment}`, next lesson, lessons left, draft and banners. Targets use learner routes including `#lesson-{id}`, `#joining`, `#practice`, `#tests`, `#bill`. |
| `GET`, `PUT /learners/{id}/profile` | L O | `id`, `name`, `phone`, pick-up, woman instructor, "prefer" and "can't" times |
| `GET /learners/{id}/lessons` | L O | Upcoming and past |
| `GET /learners/{id}/draft` | L O | Drafted schedule and any unplaced lessons |
| `POST /learners/{id}/draft/accept` | L O | Confirm every drafted lesson |
| `POST /drafts` | O | Draft for several learners, in Priority order |
| `GET /learners/{id}/progress` | L I O | Rated skills, weakest first, instructor notes and active `checklist: [{id,kind,done,total}]` |
| `GET /learners/{id}/licence` | L O | Licence dates and tests |
| `GET /learners/{id}/documents` | L O | `{course, signed_at, documents: [{id, kind, checked_at, checked_by}]}`. Null course without active enrolment. Missing kinds need uploading; null check means waiting. |
| `GET /learners/{id}/documents/{kind}` | L O | Owner or Office only; private image download, no-store |
| `GET /learners/{id}/bill` | L O | Charges, GST, government fees, payments, balance |
| `POST /messages/{id}/seen` | L | Dismiss an owned banner; returns 204, including if already dismissed |

Profile `PUT` replaces `pickup_address` (empty for no pick-up), `woman_instructor_must`,
and `availability` (an empty list clears the weekly times). Optional `pickup_area`
helps rank nearby instructors; clearing the address also clears the area. Each weekly time has
`weekday` (Monday is `0`), `from_time`, `to_time`, and `kind` (`cant` or `prefer`).
Times use the school's local clock and must end after they start on the same day.
Both `GET` and `PUT` return the saved settings, learner identity, and `lesson_warnings`
with the dates and unmet needs of upcoming confirmed or drafted lessons. Saving does
not reschedule lessons.

Progress returns `{ skills, notes }`. Learners see their own progress, Office can
see any learner, and instructors need a confirmed or completed lesson with that
learner. Each skill is `{ id, name, vehicle_type, rating }`, with its latest
rating. Order is `needs_work`, `getting_there`, `confident`, then vehicle type
and curriculum position within a level. Non-empty notes from completed lessons
are `{ instructor, starts_at, note }`, newest lesson first.

Home supplies `next_lesson` (a Lesson or null), `lessons_left`, `drafted_lessons`
(the number waiting for review) and `road_lesson_notice` (a message or null).
The remaining Home fields below are added in later tickets.

```json
GET /learners/me/home
{
  "next_step": { "title": "Take your next lesson", "detail": "Tomorrow, 7:15 AM with Suresh", "target": "/learner/lessons/812" },
  "tracks": { "training": "Lesson 12 of 20", "licence": "Driving test opens 17 January", "payment": "₹5,250 due before your test" },
  "next_lesson": {},
  "lessons_left": 9,
  "banners": [{ "id": "55", "text": "Your 7:15 AM lesson is now in Car 3.", "lesson_id": "812" }]
}
```

### Course drafts (ticket 19)

`GET /learners/{id}/draft` returns:

```ts
{
  id: string | null,
  learner: Ref,
  status: "none" | "ready" | "lapsed" | "accepted",
  expires_at: string | null, // 24 hours from drafting, application Clock
  today: string,             // local school date
  lessons: Lesson[],        // current drafted lessons, by time; empty after lapse or acceptance
  still_to_schedule: number | null, // includes any lessons the engine couldn't place; null without a course
  road_lesson_notice: string | null
}
```

`POST /drafts` accepts `{ "learner_ids": ["42", "44"] }`. It returns one draft
summary per learner in the input order, with duplicates removed. Placement
itself follows Priority. An unexpired draft keeps its existing reservations;
learners without a valid licence or an active course don't receive new drafts.

`POST /learners/{id}/draft/accept` confirms all held lessons in one transaction
and returns the updated draft summary. Send `{ "draft_id": "10" }` to confirm
the draft that was reviewed; omitting it targets the current draft. Accepting a
lapsed or superseded draft returns `409 DRAFT_LAPSED`. Repeating a successful
acceptance of the same draft is safe. If any slot is no longer valid,
`SLOT_TAKEN` leaves the entire draft unconfirmed and offers fresh times for that
lesson.

## Lessons

| Method and path | Who | Does |
|---|---|---|
| `GET /slots` | L O | Free times: `learner_id`, `from`, `to`, optional `kind`, `near` and `replacing` |
| `POST /lessons` | L O | Book a course lesson, or a Trial Lesson (Office only) |
| `GET`, `POST /lessons/{id}/move` | L O | Get ranked replacement times or move to a chosen option |
| `GET /unplaced-lessons/{id}` | O | The closest places for a lesson that drafting couldn't place |
| `POST /unplaced-lessons/{id}/place` | O | Place it in one of them, with a `reason` and any agreed `override`; returns the Lesson, 201 |
| `POST /lessons/{id}/cancel` | L O | Cancel an upcoming lesson, which must be confirmed if a learner asks; returns `{ id, status, uses_lesson }` |
| `POST /lessons/{id}/complete` | I | Complete own lesson with optional ratings and a lesson note |
| `POST /lessons/{id}/no-show` | I | |
| `GET /instructors/me/today` | I | Today's lessons with skill ratings and handover, and next working day |

Instructor Today returns `{ "date", "now", "lessons", "next_working_day" }`, where
`next_working_day` is a local date or null if no shift has available time outside
leave within one year. Lessons include `id`, `learner` and `vehicle` references,
`starts_at`, `ends_at`, `status`, `kind`, `changed_by_school`, `phone`, and `pickup_address` (null when
there is no pick-up). Each lesson also includes `skills` in Progress order for
that vehicle type, with unrated skills (`rating: null`) last. Today highlights
and preselects up to three `needs_work` or `getting_there` skills. `new_to_you`
means no earlier completed lesson together. `last_note` is the latest non-empty
note from an earlier completed lesson with any instructor, or null.

Complete accepts optional `ratings` and `note` (see example below). Each rating
has a `skill_id` from the vehicle's curriculum and one of the three Progress
levels. Invalid, duplicate or wrong-vehicle ratings return 422 and leave the
lesson unchanged. The note is visible to the learner. No-show accepts `{}`. Both return
`{ "id", "status", "uses_lesson" }`. Only the assigned instructor can change a
confirmed lesson, and neither action is permitted before the start. A test,
trial or Extra Lesson never uses a course lesson. A repeated or conflicting transition is refused with `INVALID`.
Report breakdown calls
`POST /vehicles/{id}/breakdown`.

- `GET /slots` returns `{ "options": Option[], "closest": NearMiss[] }`, best first. `closest` is filled only when there are no options, and each entry lists the Needs it `breaks`.
- `near` is a time with its offset, such as `2027-01-12T07:00:00+05:30`. Encode the `+` as `%2B`.
- `from` and `to` are dates, both included, at most 14 days apart.
- Each time is offered once for each free instructor, naming one free vehicle. Otherwise a week of identical cars would be thousands of options.
- With `replacing`, the search keeps that lesson's length, vehicle type and pick-up. It must be the learner's own drafted or confirmed lesson.
- A person with no course in progress gets `NOT_FOUND` for a course search unless `replacing` is given.
- Booking and moving send back `instructor_id`, `vehicle_id` and `starts_at` from an option. The server checks them again.
- To book, also send `learner_id` and `kind: "course"`. Success returns the confirmed Lesson with status 201. `SLOT_TAKEN` offers fresh options for the selected date and the following six days. A course with no unscheduled lessons returns `NO_LESSONS_LEFT`.
- For a learner's move, `GET /lessons/{id}/move` returns `{ "options": MoveOption[] }`, covering seven school-calendar days either side of the existing start, never in the past. It excludes the existing start for a confirmed lesson and the existing slot for a drafted lesson. `POST` moves the same lesson in place without using it up, and returns the updated Lesson with the same status. `SLOT_TAKEN` leaves the original booking in place and offers up to three available starts nearest the attempted time. The cutoff is inclusive at three hours before the original start; after that, `PAST_CUTOFF` applies unless the school changed the lesson. A draft keeps its original expiry, and neither its lesson nor its pick-up may start before that expiry.
- The lesson list returns `{ "upcoming": Lesson[], "past": Lesson[], "today": "2027-01-11", "still_to_schedule": 2 }`. `today` comes from the school clock in Asia/Kolkata; `still_to_schedule` is null without an active enrolment. Upcoming confirmed lessons are earliest first; history is most recent first. Unaccepted drafts are on the separate draft endpoint.
- Cancellation can include `{ "expected_uses_lesson": false }` (or `true`) to confirm the displayed consequence. If it changes before submission, the server returns `409 CANCELLATION_CHANGED` without cancelling; reload the lesson and ask the learner to confirm again. Exactly three hours before start is still free. Office cancellations and cancellations of school-changed lessons never use a lesson.
- A `MoveOption` is an Option plus `breaks`, the Needs that Office has to override to use it. It is always empty for a learner.
- Office can move or cancel any drafted or confirmed lesson that hasn't started, at any time, and must send a `reason`. It is recorded with who made the change, and the learner doesn't see it. A move marks the lesson `changed_by_school`.
- Each successful manual Office move or cancellation saves one Home banner linked to the affected lesson and sends its email after commit. Only Office responses include `call_phone` (string) when email fails or no address is recorded. Refused requests and learner-initiated changes send nothing.
- For Office, `GET /lessons/{id}/move` looks at one `day`, by default the lesson's own. Options that break an overridable Need come last. At the lesson's own time, every free vehicle is offered, so that Office can change only the vehicle. A driving test keeps its time, so only its vehicle and instructor can change.
- Only Office may send `override: ["LEARNER_AVAILABLE"]` when moving, after agreeing it with the learner. See the [allowed overrides](scheduling-engine.md#needs-never-broken). Any other Need is refused with `INVALID`, and a learner gets `NOT_ALLOWED`. A slot that breaks a Need not listed gets `SLOT_TAKEN`, with that day's options.

### Unplaced lessons

- A lesson that drafting can't place is the Attention Item `unplaced-lesson:{id}`, urgency `now`. It is due when the draft lapses or, once the learner has accepted, at the end of the day the lesson was meant for. Its action opens `/office/unplaced-lessons/{id}`.
- The item goes once the lesson is placed, its draft lapses or is replaced by a new one, or the learner has no lessons left to schedule.
- `GET /unplaced-lessons/{id}` returns `{ id, learner, phone, ideal_day, options }`. Each option is `{ instructor, vehicle, starts_at, ends_at, breaks, can_choose }`, and each of its `breaks` is `{ need, text, can_override }`, with `text` in plain words for Office to explain. Options that meet every Need, because something came free after drafting, have no `breaks` and come first. The rest are the closest near misses, up to three. `can_choose` is false when any broken Need is not overridable. Such an option is shown, but can't be placed.
- `POST /unplaced-lessons/{id}/place` takes an option's `instructor_id`, `vehicle_id` and `starts_at`, a required `reason` and `override`, the broken Needs that Office has agreed with the learner. Only `LEARNER_AVAILABLE`, `ONE_A_DAY` and `WOMAN_INSTRUCTOR` may be named; any other name is a 422. The server checks the slot again, and `SLOT_TAKEN` offers fresh options if it fails. The lesson is `drafted` in the learner's draft, or `confirmed` if the learner has accepted it, and is marked `changed_by_school`. Who placed it and why is kept, and the learner doesn't see it.
- A lesson that has been placed is `ALREADY_EXISTS`. A draft that has lapsed or been replaced is `DRAFT_LAPSED`. A learner with nothing left to schedule gets `NO_LESSONS_LEFT`.

### Trial Lessons (ticket 26)

Office uses `GET /slots?kind=trial` with the Enquiry's person ID as `learner_id`
and the usual date range. `kind` defaults to `course`; when moving an existing
trial, use `replacing` without `kind=trial`. Trial searches use the vehicle
wanted on the Enquiry. If that is `both`, send `vehicle_type` (`car` or `scooter`), or get 422
INVALID on it; booking takes the type from the chosen vehicle. A trial is 30 minutes for a scooter or 45 minutes for a car, with
the normal 15-minute busy buffer if there's a pick-up. The same Needs apply.
`LICENCE_VALID` in `closest` explains a search blocked by the licence.

Send `kind: "trial"`, that same `learner_id`, and the selected `instructor_id`,
`vehicle_id` and `starts_at` to `POST /lessons`. The response is a confirmed
Lesson (201) with `number: null`. Booking rechecks the recorded Learner's
Licence for the lesson date (`409 NEEDS_LICENCE`) and the other Needs
(`409 SLOT_TAKEN`, with fresh trial options for the date and the following
six days). A previously booked trial, including a cancelled one, returns
`409 ALREADY_EXISTS` on search or booking. A person who has already enrolled
or has no vehicle wanted cannot book a new trial (`422 INVALID`).

Trials are free, have no enrolment, and never use or reserve an included
lesson. Move, cancel, complete and no-show use the regular lesson endpoints.
The trial remains in the Enquiry detail and the person's lesson history after
enrolment.

```json
POST /lessons/812/complete
{ "ratings": [{ "skill_id": "7", "rating": "needs_work" }], "note": "Hill start still rolls back" }
```

## Recovery Plans

| Method and path | Who | Does |
|---|---|---|
| `POST /vehicles/{id}/breakdown` | I O | Takes the vehicle out of service and builds the plan |
| `POST /vehicles/{id}/return` | O | Back in service |
| `POST /instructors/{id}/leave` | O | Records leave, and builds a plan if it affects today's lessons |
| `PUT /instructors/{id}/leave/{leave_id}` | O | Corrects leave, and updates its plan |
| `GET /recovery-plans/{id}` | O | |
| `PUT /recovery-plans/{id}/items/{item}` | O | Choose another option: `{ "chosen": 1, "expected_review_revision": "…" }` |
| `POST /recovery-plans/{id}/approve` | O | Apply every item with a choice, then tell its learner: `{ "expected_review_revision": "…" }` |
| `POST /recovery-plans/{id}/contact-outcomes` | O | Record what came of a call, also once the plan is closed |
| `POST /instructors/{id}/leave/{leave_id}/prepare-today` | O | Plan today's lessons for leave already recorded |
| `GET /instructors/me/incidents`, `GET /instructors/me/incidents/{plan id}` | I | The breakdowns they reported |

```json
GET /recovery-plans/9
{
  "id": "9",
  "cause": { "kind": "breakdown", "title": "Car 7 won't start", "vehicle": { "id": "7", "name": "Car 7" }, "instructor": null },
  "closed_at": null,
  "review_revision": "5d41402abc4b2a76b9719d911017c592",
  "waiting": { "learner": { "id": "31", "name": "Rohan" }, "phone": "+919800000031" },
  "items": [
    { "id": "1", "lesson": {}, "options": [], "chosen": 0, "decision_reason": null, "told": false, "is_open": true },
    { "id": "4", "lesson": {}, "options": [], "chosen": null,
      "decision_reason": "Car 7 is reserved for Arjun's driving test. Changing a test-day car needs your decision.", "told": false, "is_open": true }
  ]
}
```

- Each plan has a `review_revision`, which names the lessons still to fix and what is proposed for them. Send back the one that Office reviewed as `expected_review_revision`. If it no longer matches, choosing and approving return `409 REVIEW_CHANGED` with the current plan as the only entry in `options`, and nothing is applied. Reading a plan or recording a call doesn't change the revision.
- `waiting` also has the `item_id`, `starts_at` and latest `call`. `contacts` lists the latest message to each learner with its `email_status`, latest `call` and `needs_call`. `call` is `{ outcome, at, by }` or null.
- `contact-outcomes` takes `{ "outcome": "reached" | "no_answer" }` with either `message_id` or `waiting_item_id`, and returns the plan with 201. `409 CONTACT_CHANGED` means there is a newer message, or the learner is no longer waiting. It stores no call notes. A learner whose email failed needs a call until one is `reached`.
- Calls still owed on a plan that is no longer listed raise the Attention Item `plan-contact:{plan id}`.
- `prepare-today` takes no body and returns `{ "recovery_plan_id": "9" }`, or null if no lesson is affected today. It changes neither the leave nor any lesson, and repeating it gives the same plan.
- An instructor's incident is `{ id, vehicle, reported_at, state, affected, remaining, returned_at }`. `state` is `no_lessons`, `awaiting_office`, `partly_decided` or `decided`. The list holds open reports and today's. Someone else's report is 404, and `reported_by_you` in the breakdown response says whether there is one to open.
- `breakdown` takes no body and returns `{ "vehicle": Ref, "recovery_plan_id": "9", "affected_lessons": 5 }`, with 201. Reporting the same breakdown again gives the same plan, with 200. A vehicle already out of service without a plan gets one.
- The plan covers that vehicle's drafted and confirmed lessons that haven't ended, for that day only. Items are in time order. Each `lesson` has the same shape as in `GET /day`.
- `options` holds the fix and up to 3 alternatives, best first. `chosen` is an index into it, or null with a `decision_reason`.
- `waiting` is the first learner whose lesson should be under way and has no applied fix, or null.
- `return` gives back the vehicle as a `Ref` and closes its open plan, because lessons not yet moved can go ahead. Returning it twice is harmless.
- For an absence, `cause` is `{ "kind": "absence", "title": "Suresh is on leave", "vehicle": null, "instructor": Ref }`. Everything else about the plan works in the same way.
- Both `leave` endpoints return the instructor plus `recovery_plan_id`. It is null if no drafted or confirmed lesson that could still take place today overlaps the leave. Then the leave is simply recorded.
- Correcting leave keeps its one plan. Newly affected lessons join it with a fix, those that can go ahead drop out, and fixes that still hold stay chosen. If that leaves nothing to fix, the plan closes, and a later correction can open it again. A lesson missed on an earlier day stays in the plan as it was, until Office deals with it.
- An open plan for an absence is the Attention Item `absence:{leave_id}`, until every lesson in it is fixed.
- A plan covers one day only. Other lessons during the leave raise `absence-later:{leave_id}`, which is `soon` until their day comes and then `now`. Saving the leave again on that day adds them to its plan.
- When a lesson is in two open plans, such as for its car and its instructor, approving it in one also marks it as moved in the other.
- A lesson that Office or its learner moves by hand, away from the missing car or instructor, is no longer open in the plan. Approving leaves it where it is.
- An open plan for a breakdown is an Attention Item, `breakdown:{id}`, whose action opens `/office/recovery-plans/{id}`.
- While the vehicle remains out of service, upcoming lessons on subsequent dates raise a
  separate `breakdown-later:{vehicle id}` Attention Item linking to its vehicle page.
  The current-day breakdown is always first; later lessons are not added to today's plan.

`approve` returns:

```json
{ "applied": ["1", "2", "3", "5"], "stale": [], "undecided": ["4"] }
```

- Ticket 11 adds `email_failed`.
- A stale item gets new `options` and `chosen` becomes null, so nothing Office hasn't seen can be approved. The rest still go through.
- Approving twice is harmless, because applied items are skipped.
- An item's `is_open` is false once its lesson has moved, been cancelled or taken place. Only open items can be chosen for or approved.
- An item's `told` is true once its fix is applied, and its `lesson` then shows the new place.
- `told` marks application, not email delivery. Approving a plan saves one Home banner per learner whose lesson moved in that approval and sends its email after commit. `unreached` gives `{ learner, phone }` for learners whose latest email for this plan failed or had no address.
  Office Today says how many fixes moved, not how many learners were notified.
- The plan stays open when every item is applied, until the vehicle returns. Choosing or approving in a closed plan is `INVALID`.

Choosing another option returns the whole plan. Fixes that still hold stay as they are. One that clashes with the new choice gets a new fix. Undecided items get fresh options and stay undecided, and so does the chosen item if its option has just gone. A lesson that was cancelled or has taken place is skipped.

## Office

| Method and path | Who | Does |
|---|---|---|
| `GET /attention` | O | Attention Items, most urgent first |

`GET /attention` returns an array of `AttentionItem`. The licence rules consider the
latest learner's licence issued on or before today for each enrolled person. A full
licence issued by today or a passed driving test resolves both rules. A pending driving
 test suppresses the booking item; a failed test does not. Expired learner's licences
remain visible until resolved. Both items are due at the end of the licence expiry
date in Asia/Kolkata, are `now` on or after that date and `soon` before it, and are
sorted by urgency, deadline and stable key. Actions link to the Office learner list.

Each item also has a `context`, so a screen can open the task that resolves it without
reading the title: `{ subject, subject_id, task, date, leave_id, paper, learner_id,
test_id, waiting, contacts_needed }`. `subject` is `recovery_plan`, `unplaced_lesson`,
`learner`, `enquiry`, `instructor` or `vehicle`. `waiting` means a learner is waiting
right now; those items come first, then open Recovery Plans, then the rest.

| Method and path | Who | Does |
|---|---|---|
| `GET /day?date=` | O | Everything on the day board: vehicles, instructors and lessons |
| `GET /search?q=` | O | By name or phone |
| `GET /learners` | O | Enquiries and learners, with all three tracks |
| `POST /enquiries` | O | `ALREADY_EXISTS` returns the matching person |
| `GET /enquiries/{id}` | O | Open an existing person's enquiry details, follow-ups and Trial Lesson |
| `POST /enquiries/{id}/follow-ups` | O | |
| `POST /enquiries/{id}/repeats/{id}/handled` | O | Answered someone who got in touch again |
| `POST /join` | anyone | The public form: becomes an Enquiry, or a Repeat Enquiry |
| `GET /courses` | O | Catalogue: array of `{code,name,price_paise,included_lessons}`; null count means per lesson |
| `POST /learners/{id}/enrol` | O | Enrol an Enquiry; signature is separate |
| `POST /learners/{id}/documents` | L O | Multipart `kind` (id, address, photo or learner-only signature), `file` (JPEG/PNG ≤5 MiB and ≤30 MP); 201, or 422 with field for invalid or duplicate uploads |
| `POST /documents/{id}/check` | O | 204; preserves first checker email and time on repeat |
| `POST /learners/{id}/licences` | O | Record or correct licence dates and draft lessons still to schedule |
| `POST /learners/{id}/tests` | O | Book a learner's licence test or a driving test |
| `POST /tests/{id}/result` | O | Passed or failed |
| `POST /tests/{id}/reserve-car` | O | Reserve a car again after the reservation was cancelled |
| `POST /learners/{id}/payments` | O | |
| `POST /learners/{id}/charges` | O | Government fees and licence services |
| `POST /learners/{id}/payment-reminder` | O | Email a balance reminder for a pending driving test within seven days |

Payments take `{ amount_paise, method }` with `cash`, `card`, or `upi`. Charges take
`{ amount_paise, kind, description }` with `licence_service` or `government_fee`.
Amounts are positive whole paise. Both return the updated bill with status 201.
The bill contains `school_charges` (inclusive amounts with GST broken out),
`government_fees` (zero GST), `payments`, and `total_paise`, `paid_paise`, and
`balance_paise`. A negative balance is credit. `reminder_due_on` is the test date
when a reminder is due; a successful reminder returns 204.

### RTO tests

`POST /learners/{id}/tests` with `{ kind: "driving", starts_at }` reserves the
car from the learner's last started car lesson that wasn't missed or cancelled
(previous driving tests don't count). The engine picks an available instructor.
`starts_at` is the RTO appointment time, with an offset. It must fall between
day 30 and the Learner's Licence expiry date, inclusive, in Asia/Kolkata.
Office can make the booking in advance. The test reserves one hour, without
a pick-up, and uses no course lesson. Learners can't move or cancel a test.
Office can change the car or instructor at the same time through the Office
move flow, or choose and approve a same-time fix in a Recovery Plan. Cancelling
the car reservation as Office does not cancel the RTO appointment.

An invalid licence window returns `NEEDS_LICENCE`. If the practised car,
instructor, or learner cannot make that time, `SLOT_TAKEN` has no alternatives:
the system cannot offer a different time or car for this appointment. If no
practised car is on record, the request returns `INVALID`.

For an online Learner's Licence test, send `{ kind: "learners", test_on }` (a
date), with an optional `result` of `passed` or `failed` when recording a test
that's already taken place. It does not reserve an instructor or vehicle.
`POST /tests/{id}/result` accepts `{ result: "passed" | "failed" }` once the
appointment has started (or on/after `test_on` for a date-only record).

The two write endpoints return an RTO test, also listed in `tests` on
`GET /learners/{id}/licence`: `{ id, kind, test_on, attempt, result, lesson, reservation }`.
Attempts are numbered separately for each kind. `lesson` is
`{ id, starts_at, ends_at, instructor: Ref, vehicle: Ref, status }` or `null` for an
online test or an older date-only record. A date-only pending driving test can
have a reservation added for that date without creating another attempt.

`reservation` is null except for a pending driving test. There it is `none`,
`reserved`, `replacement_pending` (the car or instructor is out, or an open Recovery
Plan covers it) or `cancelled`. `POST /tests/{id}/reserve-car` takes no body, works
only when it is `cancelled`, and reserves the same time again for the same attempt.
If the car or instructor can't make it, `SLOT_TAKEN` leaves everything as it was.
The licence response also has `now` and `theory_ready`, which counts practice tests
and says nothing about the official online test.

A failed driving attempt routes Home to `/learner/lessons#book` and the
`driving-test-open` action to `/office/learners/{id}#book-test` while the
licence is valid. A new booking replaces the failure step. Recording a pass
once saves one review/Refresher message and emails it after commit; repeating
the same result is idempotent. The Home `next_step.target` is then a `mailto:`
link to the school address from `MAIL_FROM`.

### Enquiries (ticket 23)

`POST /enquiries` requires `name`, `phone`, `source`, `wants` and
`self_reported_licence_status` (`none`, `learners` or `full`). `email` and
`pickup_address` are optional. It returns the person's details with status 201.
Existing records may return `unknown`. `wants` is `car`, `scooter` or `both`. The self-reported status does not
create a verified licence or affect licence dates.
Phone accepts an Indian 10-digit number, optionally prefixed by `0`, `91`,
`+91`, or `0091` (including an optional trunk `0` after the country code),
with spaces, parentheses, hyphens or dots; it is stored as `+91` plus
10 digits. Invalid numbers return 422. A duplicate returns 409 `ALREADY_EXISTS`
with the existing person's complete details as the first element of `options`;
it never overwrites that person.

An enquiry detail is `{ id, name, phone, email, source, wants, self_reported_licence_status, pickup_address,
is_enquiry, has_full_licence, created_at, follow_ups, repeats, today, trial_lesson }`. `today` is the school
date in Asia/Kolkata; `trial_lesson` is a Lesson or `null`. Follow-ups are `{ id, note, by, created_at }`
and `by` as `{ id, email }`. `POST /enquiries/{id}/follow-ups` takes `{ "note": "..." }`
and returns the new follow-up with status 201. An unfollowed person without an
enrolment raises a `now` Attention Item at exactly 24 hours after creation; its
key is `enquiry-follow-up:<person id>`, deadline is creation plus 24 hours, and
its action opens `/office/learners/enquiries/<person id>`. A follow-up or enrolment
removes the item on the next read.

### Public enquiries

Public `POST /join` takes `{ name, phone, wants, self_reported_licence_status, email? }`, with
the same rules as `POST /enquiries`, and always returns 204, so it never says whether a phone
number is known. `homepage` is a hidden field: if it is filled in, the request is discarded
with the same 204. Ten complete forms an hour are accepted from one address, then 429
`TOO_MANY_REQUESTS`. The address comes from `X-Forwarded-For`, trusting only the last
`TRUSTED_PROXIES` entries (1 by default), so a production proxy must append to that header.
Counts are kept in each API process, so running several needs a shared Django cache.

A new number creates an Enquiry with the source `website`, which Office can't choose. Its
Attention Item appears at once as `soon`, and is `now` from 24 hours.

A known number never changes the person. It saves a Repeat Enquiry, listed in `repeats` of
the enquiry details as `{ id, name, email, wants, self_reported_licence_status, created_at,
handled_at, handled_by, note }`. One can be open per person: a newer one replaces it under a
new `id` but keeps `created_at`. It raises `repeat-enquiry:<person id>`, `soon` and then `now`
from 24 hours, unless the person's first follow-up is an item already. In that case the
follow-up, or enrolling them, also handles the repeat.

`POST /enquiries/{id}/repeats/{repeat_id}/handled` takes `{ note? }` and returns the repeat.
Doing it twice changes nothing. 409 `CHANGED` means a newer one has replaced it.

### Licence dates (ticket 18)

Office `GET /search?q=` matches partial names (case insensitive) or phone digits
and returns `[{id,name,phone,enrolled}]`, or `[]` to offer a new Enquiry.
`GET /learners` accepts the same `q`, optional `learner_id` (includes the learner's Home `next_step`, otherwise null) and optional `filter`
(`enquiries`, `waiting_for_licence`, `ready_for_test` for instructor-confirmed
Test-Ready, or `owes_money` for positive balances). Each row has nullable `course`
(null for enquiries), `tracks: {training,licence,payment}` in plain words, `theory_ready`, `id`, `name`,
`phone`, and `licence_dates` with the same shape as `GET /learners/{id}/licence`:

```ts
{
  licence: { id, kind, number, issued_on, expires_on } | null,
  has_licence_track: boolean,
  earliest_driving_test_on: string | null, // issue + 30 days, not Test-Ready approval
  road_lessons_bookable: boolean, // licence gate only; other booking Needs still apply
  driving_test_eligible: boolean, // date gate only
  days_until_expiry: number | null,
  expiry_warning: "expiring" | "expired" | null,
  reminders: { kind: "eligible" | "expiry" | "expired", due_on, sent_at, failed }[]
}
```

`POST /learners/{id}/licences` accepts `number`, `issued_on`, and optional `kind`
(defaults to `learners`). The ID is the person ID, including for an Enquiry.
Office can correct the latest record of that kind by
posting again (200); the first record returns 201. Learner's expiry is calculated
as six calendar months, clamping to the last day of the target month. Full licences
require an explicit `expires_on`. Future issue dates are refused. Refresher enrolments
require a full licence and have no Licence Track or driving-test waiting period.
Validity includes the expiry date, using Asia/Kolkata dates from the application Clock.

Booking callers must use `licensing.services.require_road_licence(person, on_date)`
within their confirmation transaction for the lesson's local date, including trials.
Recording the licence used by an active course creates its draft in the same
transaction when lessons remain and there is no live draft. The licence response
shape stays the same; read the schedule from the draft endpoint.

Licence reminders are checked every minute by the `licence-reminders` Compose service:
when the 30-day wait ends, within 30 days of expiry, and after expiry. Late runs catch
up on relevant reminders without sending obsolete pre-expiry messages. Delivered
reminders are deduplicated per licence, kind and due date; failed delivery is visible
on the Office learner page and retried. SMTP failure never changes licence validity.
The scheduled process uses its own application Clock; an API-only demo clock change
does not change a separate worker's clock. For frozen-clock demos/tests, invoke the
command in the same process as the replaced Clock.
| `PUT /checklist/{id}` | O | Set `{done}` to an integer from zero to total inclusive; returns updated item or 422 INVALID on `done` |
| `GET`, `POST /instructors` | O | List instructors with live on-shift status and today's lessons; create profile |
| `GET`, `PUT /instructors/{id}` | O | Read/update profile, vehicle types, shifts and breaks |
| `GET /instructors/hours` | O | Every instructor's teaching hours and pay for a month |
| `GET /vehicles` | O | Vehicle list with papers, lessons, expenses, breakdowns, fines and monthly cost |
| `GET`, `PUT /vehicles/{id}` | O | Read vehicle papers, services, lessons, expenses, breakdowns and fines; renew due dates |
| `POST /vehicles/{id}/expenses` | O | Record a vehicle expense |
| `POST /fines` | O | Vehicle and time → suggested lesson |
| `POST /fines/{id}/confirm` | O | Confirm or correct who was responsible |
| `GET /business?period=` | O | `today`, `week` or `month` |
| `GET /business/export?period=` | O | CSV attachment for the same period as Business |

Business includes `instructors: [{name,minutes,pay_paise}]` using the teaching
hours rules below, clipping completed time to period start through now and
rounding pay once per instructor. Export uses the same figures, defaults and
validation. UTF-8 CSV with BOM, period and dates on each row, decimal INR,
breakdown counts, outcome counts/totals/percent and teaching minutes. Balances
are live. Formula-like names are prefixed with an apostrophe for spreadsheet safety.

### Business outcomes

`GET /business` also returns `vehicles: [{name,cost_paise,breakdowns}]` for every
vehicle, counting all expenses by `spent_on` and incidents by `reported_at`
independently. `first_try` and `conversion` each contain `{count,total,percent}`
(one decimal, null percent for zero total). The first is passes among driving
tests on `test_on` with attempt 1 and a passed/failed result. The second counts
distinct people with at least one enrolment by now among all people created
in the period. Use the same inclusive Kolkata start through Clock now as income,
including today for date fields and excluding expenses/tests created after now.
`has_data` continues to describe income and receipts only.

### Business income and dues (ticket 34)

`GET /business?period=today|week|month` is Office-only; absent `period` means
`today`. Invalid periods return `INVALID` (422) with `field: "period"`.
The application Clock, in Asia/Kolkata, determines the dates. Today starts at
local midnight; a week starts Monday and ends Sunday; a month starts on the
first. Events are counted from the local start **through the clock's current
instant**, never from the future. `from_date` and `to_date` are inclusive local
dates; `to_date` is the clock's date, even for an incomplete week or month.

Response (money always whole paise):

```json
{
  "period": "month", "from_date": "2026-10-01", "to_date": "2026-10-31",
  "has_data": true,
  "courses": [
    { "code": "car-learner", "name": "Car Learner", "amount_paise": 750000 },
    { "code": "car-licence", "name": "Car + Licence", "amount_paise": 2100000 },
    { "code": "two-wheeler", "name": "Two-Wheeler", "amount_paise": 700000 }
  ],
  "extra_lessons_paise": 110000,
  "licence_services_paise": 50000,
  "refresher_lessons_paise": 140000,
  "school_charges_paise": 3850000,
  "government_fees_paise": 30000,
  "receipts_by_method_paise": { "cash": 420000, "card": 1075000, "upi": 1120000 },
  "receipts_paise": 2615000,
  "dues": [
    { "learner_id": 42, "learner": "Demo History 10-1", "balance_paise": 635000 }
  ]
}
```

`courses` groups non-refresher enrolments by **saved** course code/name and sums
their copied, GST-inclusive `enrolments.price_paise` at enrolment `created_at`.
Refresher enrolment prices are instead summed into `refresher_lessons_paise`.
The `extra_lesson` and `licence_service` charge amounts are summed separately by
their `created_at`. `school_charges_paise` is the sum of those four school
categories. `government_fees_paise` is the sum of `government_fee` charges by
`created_at`, separate from school income and with no GST. No amounts are
derived from lesson counts, catalogue prices, vehicle expenses, fines, or tax
exclusive prices. Charges are **not** reduced by part payments.

`receipts_by_method_paise` sums all `payments.amount_paise` by `received_at`,
including cash, card and UPI, and `receipts_paise` sums those three. Payments
have no charge allocation, so receipts **may include government fees** and
must not be described as school-only income or split among the charge sources.
These independent totals need not match `school_charges_paise`.

`dues` is independent of `period`: at the Clock's instant, each enrolled
person's balance is all saved enrolment prices plus all charges through that
instant minus all payments received through it. Only positive balances are
listed, greatest first, then learner name and ID; credit and paid-in-full
learners are omitted. Enquiries without enrolments are omitted. An empty
period has `has_data: false`, empty `courses`, zero API totals and may still
have prior dues; the screen displays **Not enough data yet** instead of zero
period figures. The export path above is reserved for ticket 44 and is **not**
registered by ticket 34 (requests currently return `NOT_FOUND`).

### Vehicle papers and services (ticket 31)

`GET /vehicles` returns every vehicle in the same shape as `GET /vehicles/{id}`:
`{ id, name, type, model, registration, due_dates, out_of_service, next_due, lessons, fines }`.
`due_dates` has `insurance`, `rc`, `puc`, `permit` and `service`, each a date or
`null` when not recorded. `next_due` is the earliest recorded date. `lessons`
lists non-cancelled lessons, latest first, each with `id`, learner and instructor
references, `starts_at` and `ends_at`. `out_of_service` means an open breakdown.
`fines` is described below.

`PUT /vehicles/{id}` accepts `{ "due_dates": { "insurance": "2028-01-17" } }`
with one or more dates; omitted kinds stay unchanged. Renewal adds a due-date
record, and the latest date of each kind governs availability and Attention
Items. Empty or null dates return 422 `INVALID`. Office alone may read or edit
vehicles.

Each recorded kind raises an Attention Item from 14 days before its due date,
including RC and service. Missing papers also raise an immediate item. An item
disappears when the due date is renewed beyond the notice window. Insurance,
RC, PUC and permit items name upcoming drafted or confirmed lessons after
expiry. Those papers are valid through their due date; a late service raises
an item but does not block free times. Vehicle actions target
`/office/vehicles/{id}`.

### Vehicle costs (ticket 32)

The vehicle list and detail also include `expenses` (latest `spent_on` first;
each `{ id, kind, amount_paise, spent_on }`), `breakdowns` (latest
`reported_at` first; each `{ id, reported_at, note, returned_at }`),
`cost_this_month_paise` (sum of expenses dated in the current calendar month
in Asia/Kolkata according to the application Clock), and `breakdown_count`
(all recorded breakdowns, including returned vehicles). Amounts are whole
paise; dates use `YYYY-MM-DD` and timestamps include an offset.

`POST /vehicles/{id}/expenses` accepts
`{ "kind": "fuel", "amount_paise": 12550, "spent_on": "2027-01-11" }`.
`kind` is `fuel`, `repair`, `insurance` or `service`. It returns the recorded
expense with its `id` and HTTP 201. The amount must be a positive whole number
of paise; invalid amounts return 422 `INVALID` with `field: "amount_paise"`.
Only Office can record expenses.

### Trace a fine (ticket 42)

`POST /fines` takes `{ vehicle_id, happened_at, amount_paise, reason }` and returns
the new fine (201). `happened_at` requires an ISO timestamp with an offset;
`amount_paise` must be a positive whole number. The response and the `fines`
array on both vehicle endpoints contain:

```ts
type LessonMatch = {
  id: string, learner: Ref, instructor: Ref,
  starts_at: string, ends_at: string, pickup_starts_at: string | null
}

{
  id: string, vehicle: Ref, happened_at: string, amount_paise: number,
  reason: string, suggested_lesson: LessonMatch | null,
  lesson: LessonMatch | null,
  responsible_note: string,
  confirmed_at: string | null
}
```

The suggestion is the vehicle's non-cancelled lesson whose busy range contains
the fine's time (start inclusive, end exclusive). Its range begins 15 minutes
early only when it has a pick-up. An expired draft is not suggested. Creating
a fine never assigns a responsible lesson or note. Until confirmation, the
suggestion is recalculated from current lessons; after confirmation it is null.

`POST /fines/{id}/confirm` requires **either** `{ "lesson_id": "12" }` to
accept or correct the suggestion, **or** `{ "responsible_note": "Office driver" }`
when no lesson should be assigned. A corrected lesson must belong to the fine's
vehicle and must not be cancelled; Office may choose a different time if the
fine's reported time was wrong. It returns the updated fine (200) and records
`confirmed_at` from the application Clock. A second confirmation is refused.
Only Office may create or confirm fines. Vehicle fines are newest first.

`GET /day` defaults to the date of the replaceable clock in Asia/Kolkata; `date` is an
optional `YYYY-MM-DD`. The board always covers 6 AM–8 PM local time. The response
contains `date`, `now` (ISO timestamp with offset), and these arrays:

- `vehicles`: `{ id, name, type, out_of_service, outages: Interval[] }`. An
  `outage` is the part of a breakdown overlapping the selected date.
- `instructors`: `{ id, name, shifts: { starts_at, ends_at, breaks: Interval[] }[],
  leave: Interval[] }`. Shifts and breaks are local to that weekday; leave is
  clipped to the selected date.
- `lessons`: `{ id, learner: Ref, instructor: Ref, vehicle: Ref, kind, status,
  starts_at, ends_at, pickup_starts_at: string | null,
  pickup_address: string | null, note }[]`. Pick-up begins 15 minutes before
  the lesson, not during its displayed teaching time. Cancelled lessons are omitted.

`Interval` is `{ starts_at: string, ends_at: string }`, with ISO timestamps and
offsets. The response includes every vehicle and instructor, even if there are
no lessons on that date.

Instructor list/detail and edit responses contain `id`, `name`, `phone`, `is_woman`,
`vehicle_types` (`car`/`scooter`), `hourly_rate_paise`, `on_shift_now`,
`todays_lessons`, `shifts`, `leave`, and `affected_lessons`. Each lesson in the last
two lists is `{ id, learner: Ref, starts_at, ends_at }`. `on_shift_now` uses the
replaceable clock and includes breaks and leave. `todays_lessons` omits cancelled
lessons. `affected_lessons` is empty on reads; after an edit, it lists confirmed
lessons whose busy time no longer fits the shifts/breaks/leave or whose vehicle
type the instructor no longer teaches. These lessons remain confirmed and are
not moved or deleted automatically. Office must handle the warning.

`POST /instructors` takes `name`, `vehicle_types` and `shifts` (plus optional
`phone`, `is_woman`, `hourly_rate_paise`). `PUT /instructors/{id}` accepts any
subset of these fields. Providing `shifts` replaces the weekly schedule; omitting
it leaves the schedule unchanged. A shift is `{ weekday: 0..6, start_time,
end_time, break_start?, break_end? }` with local `HH:MM` times, Monday = 0.
Break times must both be present and fit inside the shift. Same-day shifts
cannot overlap. `POST /instructors/{id}/leave` and
`PUT /instructors/{id}/leave/{leave_id}` take `starts_at`, `ends_at`
(offset-bearing ISO timestamps) and optional `reason`. Both edit endpoints
return the updated instructor with `affected_lessons` and `recovery_plan_id` (see
[Recovery Plans](#recovery-plans)); `POST` returns 201.
Invalid intervals return 422 `INVALID` with a dotted `field` (for example,
`shifts.0.end_time` or `ends_at`). Neither endpoint changes existing lessons:
they move only once Office approves the plan.

### Instructor hours and pay (ticket 43)

`GET /instructors/me/hours?month=YYYY-MM` (Instructor) returns:

```json
{
  "month": "2027-01",
  "instructor": { "id": "1", "name": "Suresh" },
  "hourly_rate_paise": 12000,
  "completed_lessons": 1,
  "minutes": 45,
  "pay_paise": 9000,
  "lessons": [{
    "id": "4", "learner": { "id": "2", "name": "Priya" },
    "starts_at": "2027-01-11T07:15:00+05:30",
    "ends_at": "2027-01-11T08:00:00+05:30", "minutes": 45
  }]
}
```

`GET /instructors/hours?month=YYYY-MM` (Office only) returns
`{ "month": "2027-01", "instructors": [<the same instructor hours shape>, ...] }`,
including instructors with zero hours, ordered by name then ID. The instructor
endpoint returns only the logged-in instructor; neither role may use the other's
endpoint. Omit `month` to use the application Clock's current calendar month in
Asia/Kolkata. An invalid month (not `YYYY-MM`, invalid month number, year zero,
or `9999-12` which has no representable following boundary) returns 422
`INVALID` with `field: "month"`.

Only `completed` lessons of kind `trial`, `course` or `extra` count. No-shows,
cancellations, drafts, confirmed lessons and driving tests do not count,
regardless of `uses_lesson`. Each row's `minutes` is teaching time from
`starts_at` to `ends_at` within the requested local month; a lesson crossing a
month boundary contributes its minutes to both months separately. The
15-minute pick-up buffer is never teaching time. `completed_lessons` counts
rows with teaching time in the month. Monthly `pay_paise` is
`round_half_up(minutes × hourly_rate_paise / 60)` in whole paise, rounding the
total once. The current rate on the instructor profile is used for every
month, including past months; changing it through Office's existing
`PUT /instructors/{id}` recalculates past reports (there is no rate history).

### Extra Lessons

The lesson list offers `extra_price_paise: 45000` (GST included) exactly when
`still_to_schedule` is zero on an active enrolment: included less used course
lessons and upcoming confirmed or live drafted course reservations, floored at
zero. Otherwise null. `GET /slots` and `POST /lessons` accept `kind: "extra"`,
rejecting premature requests with 422 on `kind`. Booking rechecks under lock
and charges once. Usual licence, duration, Needs and movement rules apply.
Lesson responses include `cancel_keeps_charge`; send `expected_keeps_charge`
on cancellation to detect a changed Cutoff (409 CANCELLATION_CHANGED).
Late learner cancellations and no-shows retain the charge. Cancellation at
or before Cutoff, school changes with free cancellation, and school cancellations
remove it. Extras never use or reserve a course lesson.

### Joining

Enquiry details include `has_full_licence` (valid today). Office posts
`{course: code, email?, lessons?, payment_method?}` to `/learners/{id}/enrol`.
Email is required if none is stored; one sent here replaces it. Refresher alone requires
a positive integer `lessons` and a recorded valid full licence. Optional cash,
card or upi records half the price (rounded down to paise). A valid recorded
licence triggers drafting. Returns 201 `{id, price_paise, included_lessons, email_sent}`
for the enrolment. Failed email is logged and leaves enrolment intact. Repeat:
409 ALREADY_EXISTS. Invalid course, count, missing or conflicting login email
or method: 422 INVALID on the relevant field.

Public `POST /set-password` accepts `{token,password}` from the emailed
`/set-password#token` page. Single use, expires after 24 school-clock hours.
Returns 204 or 422 INVALID on `token` or `password`.

`GET /learners/{id}/invitation` (Office) returns `{ email, activated, email_status,
issued_at, expires_at, expired, can_reissue }`, or 404 if the person has no login. It
never returns the link. `POST /learners/{id}/invitation/reissue` emails a new link,
ends every earlier one and returns the same shape; check `email_status` afterwards.
It returns `409 ALREADY_ACTIVE` once a password is set, and
`429 TOO_MANY_INVITATIONS` after five in a day.

## Practice tests, readiness and sharing

Progress `test_ready` is null without an active enrolment, otherwise
`{suggested,can_change,confirmed_by,confirmed_at}` with nullable instructor
name and timestamp. Suggest only when unconfirmed and every skill for the
course vehicle has a latest rating of Getting there or Confident (at least
one skill; unrated skills prevent suggestion). This is guidance only.
Instructor `POST /learners/{id}/test-ready` takes `{confirmed: boolean}`,
returns 204. Both actions require a completed course or extra lesson taught
by that instructor on this active enrolment, otherwise 403 NOT_ALLOWED.
Repeated confirmation preserves the original confirmer until withdrawal.

Learner `GET /practice-test` returns `{token,pass_mark,questions:[{topic,text,options}]}`
with ten distinct random questions. The signed single-use token binds only the
learner, test ID and ordered question IDs. `POST /practice-test/answer` takes
`{token,question_index,option_index}` (zero-based indices) and returns
`{correct_option}` for that question without submitting the attempt.
Submit `{token,answers}` with ten
zero-based option indices in order. Invalid or reused token or invalid option
returns 422 INVALID (`token`, `answers` or `answers.i`). Returns
`{score,passed,correct: number[],theory_ready}`. The pass mark is 7/10 in
`config/school.py`. Office `GET /learners` includes `theory_ready` per person.

| Method and path | Who | Does |
|---|---|---|
| `GET /practice-test` | L | 10 random questions, without answers |
| `POST /practice-test/answer` | L | Feedback on one question |
| `POST /practice-test` | L | Score, correct answers, and whether Theory-Ready |
| `POST /learners/{id}/test-ready` | I | Confirm or withdraw |
| `GET /instructors/me/hours` | I | Hours and pay for a month |
| `POST`, `DELETE /learners/me/share-link` | L | Create or turn off |
| `GET /shared/{token}` | anyone | First name, rated skills, next step title, lessons left and balance due only |

Only the learner's Progress includes `sharing: {url: string|null, preview}`.
Bodyless `POST /learners/me/share-link` replaces any active link and returns
201 `{url}` using APP_URL and `/p/:token`. DELETE deactivates the current link
and returns 204 even when already off. Tokens use 32 random bytes encoded as
URL-safe text. Old links stay inactive. Unknown and revoked tokens both return
410 LINK_INACTIVE, “This link is no longer active”. Public GET needs no login.
The preview and public response allow only `{first_name, next_step: string, skills:[{name,rating}],
lessons_left, balance_due_paise}` (positive balance or zero); no notes, contact
details, documents or transactions. Only the title is shared, without detail or target.

## Demo mode only

These routes are absent when `DEMO_MODE` is false. All three require an Office token.

| Method and path | Request | Response |
|---|---|---|
| `POST /demo/clock` | `{ "now": "<ISO 8601 timestamp with offset>" }` | `{ "now": "<ISO 8601 timestamp with offset>" }` |
| `POST /demo/load` | `{ snapshot: "start" \| "monday" }` | `{ snapshot: "start" \| "monday", now: "<ISO 8601 timestamp with offset>", token: "...", role: "office" }` |
| `POST /demo/login-as` | `{ "email": "<seeded account email>" }` | `{ "token": "...", "role": "learner\|instructor\|office" }` |

Reloading replaces the demo accounts, so use the returned Office token for subsequent
requests. `login-as` returns a separate token; it does not change the caller's role.
`start` opens on 21 December 2026 at 10:00 IST with no people or learner accounts;
`monday` opens on 11 January 2027 at 06:15 IST with the Car 7 scene.

`POST /demo/clock` also checks day-before reminders in the API process after
setting the clock. At or after 18:00 IST, confirmed lessons and pending tests
tomorrow get one email per appointment and local date. A reserved test counts
once. Date-only tests give the known details and direct learners to Office.
Failed deliveries are recorded and repeated calls do not resend.
