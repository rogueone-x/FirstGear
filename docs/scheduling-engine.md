# Scheduling engine

The heart of the product. One set of rules, used in three places: drafting a course, moving a lesson and building a Recovery Plan.

## Interface

```ts
findSlots(request, school) -> { options: Option[], closest: NearMiss[] }

type Request = {
  learner,                     // licences, "can't" and "prefer" times, tests, last instructor
                               // and vehicle, lessons left and days they had lessons
  vehicleType, licenceKind,    // licenceKind is "full" for Refresher, otherwise "learners"
  minutes, hasPickup,
  firstDay, lastDay,           // dates to search, both included
  near?: Time,                 // "as close as possible to this"
  replacing?: LessonId,        // ignore this lesson when checking clashes
  idealDay?: Date,             // where even spacing would put it
}
type Option   = { instructor, vehicle, start, score, reason }   // best first
type NearMiss = { instructor, vehicle, start, breaks: Need[] }  // only when options is empty
```

`school` is a snapshot: instructors, shifts, leave, vehicles, papers and existing lessons for the window. The caller loads it, so the engine itself does no reading or writing. It is `find_slots` in `backend/scheduling/engine.py`. The points and other settings are in `backend/config/school.py`.

## Steps

1. **Generate** every start on a 15-minute mark in the window, for every instructor and vehicle of the right type. For a driving test, check only the RTO appointment time. When first booking it, consider only the practised car.
2. **Discard** any that break a Need.
3. **Score** the rest on Preferences.
4. **Return** the best, each with a reason in plain words.
5. If none are left, return the 3 closest near misses and the Needs each would break: those breaking only Needs that [Office may override](#needs-never-broken) first, then fewest broken Needs, then ranked like options. None is ever applied automatically.

## Needs: never broken

| Code | Rule |
|---|---|
| `INSTRUCTOR_FREE` | No overlap with the instructor's busy time, buffer included |
| `VEHICLE_FREE` | No overlap with the vehicle's busy time, buffer included |
| `LEARNER_FREE` | No overlap with the learner's other lessons, buffer included |
| `ONE_A_DAY` | At most one lesson or driving test a day per learner |
| `VEHICLE_TYPE` | Scooter or car, as the course requires |
| `VEHICLE_FIT` | In service, and papers valid on that date |
| `INSTRUCTOR_QUALIFIED` | Teaches that vehicle type |
| `INSTRUCTOR_ON_SHIFT` | Whole busy time is inside the shift, and outside breaks and leave |
| `WOMAN_INSTRUCTOR` | If the learner marked it a must |
| `LEARNER_AVAILABLE` | Outside the learner's "can't" times |
| `LICENCE_VALID` | Learner's licence issued and not expired on that date, or a full licence for Refresher |
| `OPENING_HOURS` | Starts at 6 AM or later and ends by 8 PM |

A pick-up adds 15 busy minutes directly **before** the lesson.

Office can place a lesson by hand. Clashes, vehicle fitness and licence rules still apply. Office may knowingly override only `LEARNER_AVAILABLE`, `WOMAN_INSTRUCTOR` and `ONE_A_DAY`, after seeing a warning and agreeing it with the learner. With those in `override`, `find_slots` and `check_slot` also give slots that break them, named in `breaks` and ranked after all that break none.

## Preferences: scored out of 100

| Preference | Points | Full marks when | Reason shown |
|---|---|---|---|
| Preferred time | 40 | Inside a "prefer" time; partial within 2 hours of one | "Your usual time" |
| Same instructor | 25 | Taught their last lesson | "Same instructor" |
| Even spacing | 15 | On the ideal date; falls with distance from it | "Well spaced" |
| Same vehicle | 10 | Used in their last lesson | "Same car" |
| Short travel | 10 | Instructor's previous lesson is in the same pick-up area | "Instructor is nearby" |

- **Preferred time** falls evenly to nothing 2 hours away. A time that is near but not inside says "Close to your usual time".
- **Even spacing** falls to nothing after 3 days. The ideal date is the lesson's own date when moving it. For a new lesson, it is the next date when those still to schedule are spread up to the day before the [deadline](#priority).
- **Last lesson** means the latest one that has started and wasn't missed or cancelled. Driving tests don't count.
- **Short travel** needs a pick-up on both lessons.

With `near` set, closeness to that time replaces the preferred-time score, and falls to nothing 2 hours away in the same way. The reason is "The time you asked for" or "Close to the time you asked for". Equal scores go to the closest time first. Ties go to the earlier start, then the lower id, so results are always repeatable.

The reason joins the two highest-scoring preferences: "Same instructor, your usual time". With none, it is "Meets all your needs".

## Priority

```
priority = lessons left ÷ max(1, days left)
```

Days left counts to the first of these that applies:

1. The booked driving test, if it hasn't been taken.
2. Licence issue + 30 days, unless that has passed.
3. The learner's licence expiry.

Then:

- Halve it if the learner has had lessons on each of the last 3 days or more. The run can end today or yesterday.
- Refresher learners are fixed at 0.5.

| Learner | Lessons left | Days left | Priority |
|---|---|---|---|
| Nearly done | 1 | 10 | 0.10 |
| Refresher | any | none | 0.50 |
| Falling behind | 15 | 20 | 0.75 |
| Falling behind, 3 days in a row | 15 | 20 | 0.375 |

**Where it applies:** whenever several learners are placed together, highest first, then lowest id. `place_together` does this, and treats each choice as taken before placing the next. That means Recovery Plans and drafting schedules for several learners at once. A learner booking for themselves is first come, first served. A confirmed lesson is never taken from anyone.

## Use 1: draft a course

Starts when a learner's licence is recorded, or on enrolment if they already have one.

1. The target is the day before the booked driving test or the earliest possible test date. Once the earliest date has passed and no test is booked, use the existing Priority deadline (licence expiry). Refresher has no test deadline and uses full-licence expiry as its target.
2. Spread the lessons still to schedule evenly between tomorrow and the target, skipping dates already occupied by the learner's lessons or tests. These are the ideal dates.
3. Place each in date order, searching 3 days either side of its ideal date within the drafting window. The held lesson or pick-up must start at or after the draft expires.
4. If the target is too close to fit them all at one a day, continue past it, up to the licence's expiry.
5. Save as `drafted`. They hold their slots for 24 hours.
6. Lessons that can't be placed stay unscheduled, are shown in the learner's draft and Office's draft results, and each raises an Attention Item. That includes lessons for which no day is left before the licence expires, which are tried on the last day. Office sees the [closest options](api-contract.md#unplaced-lessons) with the Need each breaks, and may place one after agreeing any overridable Need with the learner.

The learner accepts all of them in one tap. They can move a drafted lesson before accepting, or move a confirmed lesson after acceptance.

## Use 2: move a lesson

1. Refuse a learner if it is past the Cutoff, unless the school changed the lesson. Office has no Cutoff.
2. Search 7 days either side, never in the past, with `replacing` set to this lesson. Office searches any one day at a time.
3. Show the best option selected, and the rest below it.
4. On confirm, check again and swap in one transaction. The old slot is kept until the new one is secured.

If the learner picks a full time, search with `near` set and offer the 3 closest.

## Use 3: Recovery Plan

Covers the affected lessons for the rest of that day.

1. Take affected lessons in Priority order.
2. For each, search in rounds and stop at the first that finds something:

| Round | Breakdown | Absence |
|---|---|---|
| 1 | Same instructor and time, another vehicle | Same vehicle and time, another instructor |
| 2 | Same time, another instructor and vehicle | Same time, another instructor and vehicle |
| 3 | Another time today | Another time today |
| 4 | Another day, within 7 days | Another day, within 7 days |

3. Choose the best option and treat it as taken before placing the next lesson. Keep up to 3 alternatives.
4. Leave `chosen` empty, with a reason, when:
   - it is a driving test in a reserved car, whether the car or the instructor is lost, or
   - nothing meets every Need.
5. If it is too late for a replacement to arrive on time (start minus the pick-up buffer has passed), skip rounds 1 and 2. Look for the earliest time from now, plus the buffer. That is why Rohan's 6:15 lesson becomes 6:30.

A driving test keeps its time, because the RTO sets it, so only rounds 1 and 2 are tried for it.

**Order within a round:** by score, as for any search. Equal scores go to the time of day closest to the lesson's own. When it is too late (step 5), the earliest time today comes first, then the score. Alternatives at another time or with another instructor come before those that only change the vehicle again.

**Reason:** compares the fix with the lesson it replaces, such as "Same instructor, same time", "The earliest time today" or "Another day". It doesn't give Preferences, because those compare with the learner's last lesson, which may have been with someone else.

This is `repair_lessons` in `backend/scheduling/engine.py`. It only proposes: every affected lesson also keeps its old slot until Office approves.

When Office changes one choice, the fixes not yet applied are checked again (`fixes_that_hold`): all of them must be possible at once, with every moving lesson's old slot free, so two lessons can swap. On approval, see [Recovery Plans in the API](api-contract.md#recovery-plans).

## Examples to test

| Situation | Expected |
|---|---|
| 15 learners want 7 AM, 9 instructors available | At most 9 placed; 6 get nearby alternatives |
| Learner needs a woman instructor, none free | No options; near misses break `WOMAN_INSTRUCTOR` |
| Pick-up lesson at 7:00, instructor busy until 6:50 | Refused: the buffer starts at 6:45 |
| Insurance valid to the 17th | Bookable on the 17th, not on the 18th |
| Car 7 fails, Arjun's driving test is in it | Others get fixes; Arjun's needs a decision |
| Two lessons swap vehicles in one approval | Both succeed |
