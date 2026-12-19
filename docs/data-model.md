# Data model

PostgreSQL. Every table also has `id` and `created_at`. Money is whole paise. Times are `timestamptz`.

```
 people ──< enrolments ──< lessons >── instructors
   │             │            │  └──── vehicles ──< papers, expenses, breakdowns, fines
   │             └──< checklist items
   │                          └──< skill_ratings
   ├──< availability, documents, licences, rto_tests, practice_attempts
   └──< charges, payments, messages, share_links
 recovery_plans ──< recovery_items >── lessons
```

## People

| Table | Main columns |
|---|---|
| `users` | email (unique), password_hash, role (`learner`, `instructor`, `office`), person_id or instructor_id, is_active (false refuses the login) |
| `people` | name, phone (unique), email, source (`call`, `walk_in`, `whatsapp`), wants (`scooter`, `car`), pickup_address, pickup_area, woman_instructor_must |
| `follow_ups` | person_id, note, by_user_id |
| `availability` | person_id, weekday, from_time, to_time, kind (`prefer`, `cant`) |
| `documents` | person_id, kind (`id`, `address`, `photo`), file, checked_at, checked_by |

An **Enquiry** is a person with no enrolment. A **Learner** is a person with one. There is no stage column to fall out of step.

Phone numbers are stored in one format (+91 and 10 digits), so duplicates are caught.

## Courses

| Table | Main columns |
|---|---|
| `courses` | code, name, price_paise, included_lessons, lesson_minutes, vehicle_type, has_rto_help |
| `enrolments` | person_id, course_id, price_paise (copied), included_lessons (copied), signature_file, signed_at, completed_at |
| `checklist_items` | enrolment_id, kind (`theory`, `road_signs`, `simulator`), done, total |

| Course | Price | Lessons | Minutes | Checklist |
|---|---|---|---|---|
| Two-Wheeler | ₹3,500 | 10 | 30 | 1 road signs class |
| Car Learner | ₹7,500 | 20 | 45 | 3 theory, 4 simulator |
| Car + Licence | ₹10,500 | 20 | 45 | 3 theory, 4 simulator |
| Refresher | ₹700 a lesson | chosen on enrolment | 60 | none |

The statement doesn't say how many theory classes there are. Three is our default.

## Instructors and vehicles

| Table | Main columns |
|---|---|
| `instructors` | name, phone, is_woman, vehicle_types, hourly_rate_paise |
| `shifts` | instructor_id, weekday, start_time, end_time, break_start, break_end |
| `leave` | instructor_id, starts_at, ends_at, reason |
| `vehicles` | name, type (`car`, `scooter`), model, registration |
| `vehicle_due_dates` | vehicle_id, kind (`insurance`, `rc`, `puc`, `permit`, `service`), due_on |
| `vehicle_expenses` | vehicle_id, kind (`fuel`, `repair`, `insurance`, `service`), amount_paise, spent_on |
| `breakdowns` | vehicle_id, reported_by, reported_at, note, returned_at |
| `fines` | vehicle_id, happened_at, amount_paise, reason, lesson_id, responsible_note, confirmed_at |

- A vehicle is out of service while it has a breakdown without `returned_at`.
- Papers are valid up to and including `due_on`. A late **service** raises an Attention Item but doesn't block the vehicle. The other four kinds do.

## Lessons

| Column | Notes |
|---|---|
| `person_id`, `enrolment_id` | enrolment is empty for a trial |
| `instructor_id`, `vehicle_id` | |
| `kind` | `trial`, `course`, `extra`, `test` |
| `starts_at`, `ends_at` | what the learner sees |
| `busy` | time range: the lesson plus the pick-up buffer before it |
| `has_pickup` | |
| `status` | see below |
| `uses_lesson` | set when the lesson is completed, missed or cancelled |
| `changed_by_school` | lets the learner move or cancel free of charge |
| `note` | from the instructor |

A **driving test** is stored as a lesson of kind `test`, because it also occupies an instructor, a vehicle and a learner. It never uses up a course lesson.

`lesson_changes` keeps each change: lesson_id, old and new instructor, vehicle and start, who made it, and why.

### Lesson states

```
 drafted ──accept──► confirmed ──► completed
    │                    ├───────► no_show
    └─lapse─► (deleted)  ├───────► cancelled_by_learner
                         └───────► cancelled_by_school
```

| Ending | `uses_lesson` |
|---|---|
| completed, no_show | true |
| cancelled_by_learner, 3 hours or more before | false |
| cancelled_by_learner, under 3 hours before | true, unless `changed_by_school` |
| cancelled_by_school | false |

Moving keeps the same row and stays `confirmed`.

**Lessons left** = included lessons − course lessons where `uses_lesson` is true.
**Still to schedule** = lessons left − upcoming drafted or confirmed course lessons.

### Preventing double bookings

Two layers:

1. Every booking takes a transaction lock for each date it touches, checks the Needs again, then saves.
2. The database refuses overlaps, whatever the code does:

```sql
CREATE EXTENSION btree_gist;

ALTER TABLE lessons ADD CONSTRAINT no_instructor_overlap
  EXCLUDE USING gist (instructor_id WITH =, busy WITH &&)
  WHERE (status IN ('drafted','confirmed','completed','no_show'))
  DEFERRABLE INITIALLY DEFERRED;
-- the same again for vehicle_id and for person_id
```

They are deferred so that two lessons can swap vehicles in one approval.

In Django, write these as `ExclusionConstraint` with `deferrable=Deferrable.DEFERRED`, and add `BtreeGistExtension` in a migration that runs before them.

## Progress and licence

| Table | Main columns |
|---|---|
| `skills` | vehicle_type, name, position |
| `skill_ratings` | lesson_id, skill_id, rating (`needs_work`, `getting_there`, `confident`) |
| `test_ready` | enrolment_id, instructor_id, confirmed_at |
| `licences` | person_id, kind (`learners`, `full`), number, issued_on, expires_on |
| `rto_tests` | person_id, kind (`learners`, `driving`), test_on, attempt, result (`pending`, `passed`, `failed`), lesson_id |
| `questions` | topic, text, image, options, answer |
| `practice_attempts` | person_id, score, passed, taken_at |

- A learner's current level for a skill is their latest rating.
- A learner's licence expires six calendar months after issue. The driving test opens 30 days after issue.

**Car skills:** steering, clutch and gears, braking, mirrors and signals, lane discipline, hill start, reverse parking, parallel parking, traffic junctions.
**Scooter skills:** balance, throttle control, braking, turning, signals and mirrors, figure of eight, traffic junctions.

## Money

| Table | Main columns |
|---|---|
| `charges` | person_id, enrolment_id, kind (`course`, `extra_lesson`, `refresher`, `licence_service`, `government_fee`), amount_paise, gst_paise |
| `payments` | person_id, amount_paise, method (`cash`, `card`, `upi`), received_at, received_by |

- **Balance** = charges − payments.
- School prices include GST: `gst = round(amount × 18 / 118)`. For Car Learner, ₹7,500.00 is ₹6,355.93 plus ₹1,144.07 GST.
- Government fees have zero GST and their own section on the bill.

## Recovery, messages and sharing

| Table | Main columns |
|---|---|
| `recovery_plans` | cause (`breakdown`, `absence`), breakdown_id or leave_id, closed_at |
| `recovery_items` | plan_id, lesson_id, options (JSON, best first), chosen, decision_reason, applied_at |
| `messages` | person_id, lesson_id, kind, subject, body, email_status (`sent`, `failed`, `skipped`), seen_at |
| `share_links` | person_id, token (random), turned_off_at |
