# Build plan

28 work packages, each small enough to become one ticket or a few. Story numbers refer to the [spec](../.scratch/firstgear-mvp/spec.md).

## Four lanes

| Lane | Focus |
|---|---|
| **A: Scheduling** | Engine, lessons, Recovery Plans |
| **B: Office** | Today, vehicles, Business |
| **C: Learner** | Learner app, bills, practice tests |
| **D: Foundations** | Setup, seed data, instructor app, enrolment, licence |

Lanes are a starting point. When yours is blocked, take the next unblocked package from any lane.

## Order

```
 W00 setup ─► W01 data + seed ─┬─► W02 engine ─┬─► W03 draft a course
                               │               ├─► W04 move and cancel
                               │               └─► W07 recovery plan ─► W08 Office Today
                               ├─► W05 learner profile
                               ├─► W10 instructor today
                               └─► most of Tier 2
```

**The critical path is W00 → W01 → W02 → W07 → W08.** A delay there delays the demo, so staff it first. W08 can start early against the sample Recovery Plan in the [API contract](api-contract.md#recovery-plans).

## Checkpoints

These are time boxes to steer by, not estimates. Adjust them to how your team works.

| By hour | Must be true | If not |
|---|---|---|
| 2 | Everyone can run the app, log in as each role and load seed data | Stop and fix it together |
| 8 | The engine returns correct slots through the API | Lane B or D joins lane A |
| 12 | Car 7's plan can be approved on screen, end to end | Pause Tier 2 until it works |
| 18 | Tier 2 finished; nothing new starts in Tier 2 | Cut to the thinnest versions |
| 21 | Feature freeze. Fixes only | No exceptions |
| 24 | Video recorded and submitted | |

Plan sleep into the middle. Tired people break the engine.

## Tier 1: the demo fails without it

| ID | Package | Lane | Stories | Blocked by | Done when |
|---|---|---|---|---|---|
| W00 | Project setup and login | D | 1, 2 | none | Each role logs in to its own empty home, a learner can't read another's data, and tests run against PostgreSQL with a fake clock and mailer |
| W01 | Core tables and seed data | D | none | W00 | The `monday` snapshot loads, and the database refuses an overlapping lesson |
| W02 | Scheduling engine | A | 9, 10, 12, 13 | W01 | `GET /slots` returns ranked options with reasons, and every Need has a test |
| W03 | Draft and accept a course | A, C | 6, 7, 8, 11 | W02, W12 | Recording a licence drafts the course, and the learner accepts it in one tap |
| W04 | See free times, move, cancel | A, C | 15–24 | W02 | Cutoff tests pass, and a learner can move a lesson on a phone |
| W05 | Learner Needs and Preferences | C | 3, 4, 5 | W01 | Saved choices change what `GET /slots` returns |
| W06 | Attention Items and unplaced lessons | A, B | 14 | W02 | An unplaceable lesson appears with its closest options and goes once placed |
| W07 | Breakdown and Recovery Plan | A | 25, 27, 29, 30, 33–35 | W02 | The Car 7 scene passes through the API, including a partial approval and a stale fix |
| W08 | Office Today | B | 26, 28, 31, 32, 37, 38 | W06, W07 | Car 7 is solved on screen, matching the prototype |
| W09 | Lesson change messages | D | 36 | W07 | Approving sends one email and one banner per learner, and a failed email is shown |
| W10 | Instructor Today and lesson notes | D | 39–43 | W01 | A lesson is completed with ratings in under 20 seconds, and the learner sees them |
| W11 | Shifts, breaks and leave | B | 44 | W01 | A changed shift changes available slots |
| W12 | Learner's licence dates | D | 45–47 | W01 | Dates are right at day 29, day 30 and six months |

## Tier 2: completes the story

| ID | Package | Lane | Stories | Blocked by | Done when |
|---|---|---|---|---|---|
| W13 | Enquiry, trial and enrolment | D | 48–52 | W02, W06 | An enquiry becomes a learner with nothing typed twice |
| W14 | Documents and signature | C | 53–55 | W13 | Uploaded and signed on a phone, then checked by Office |
| W15 | Learner list, search and next step | B, C | 56–58 | W12, W13, W18 | Search finds by name or phone, and Home shows one correct next step |
| W16 | Driving tests and reserved car | D | 59–62 | W02, W06, W12 | A test reserves the practised car, and swapping it asks Office |
| W17 | Vehicle papers, services and costs | B | 63–66 | W02, W06 | Expired insurance removes a vehicle from slots |
| W18 | Bills and payments | C | 67–71 | W01, W06 | GST and government fees are correct, and part payments leave the right balance |
| W19 | Day-before reminders | D | 72 | W09 | Moving the clock to 6 PM sends tomorrow's reminders once |
| W20 | Business view | B | 73–77 | W13, W16, W17, W18 | Every figure matches a hand count of the seed data |

## Tier 3: smallest version, built last

| ID | Package | Lane | Stories | Blocked by | Done when |
|---|---|---|---|---|---|
| W21 | Extra lessons | A | 78 | W04, W18 | Booking one adds ₹450 to the bill |
| W22 | Checklist and practice tests | C | 79–81 | W01 | Three passes in a row marks a learner Theory-Ready |
| W23 | Test-Ready, retest and passing | D | 82, 85, 86 | W16, W21 | A fail leads to extra lessons and a new date, and a pass to the next course |
| W24 | Shared progress link | C | 83, 84 | W10, W15 | It opens without login and stops working once turned off |
| W25 | Tracing a fine | B | 87, 88 | W17 | Vehicle and time find the lesson, and Office confirms |
| W26 | Instructor pay and export | B | 89, 90 | W10, W20 | Pay equals completed hours × rate, and the CSV opens |
| W27 | Demo polish and video | all | none | W08, W20 | The checklist in [demo and seed data](demo-and-seed.md#before-filming) is complete |

W27 starts at the feature freeze, even if some of Tier 3 is unfinished.

## If time runs short

Cut from the bottom, in this order:

1. Export (keep print to PDF)
2. Next course offer and review request
3. Practice tests, down to 5 questions
4. Payment and document screens, down to Office-only forms
5. The instructor view of the day board

**Never cut:** the engine, the Recovery Plan, Office Today, moving a lesson, or the parent link. The problem statement asks for the last one directly, and it is one page.

## A package is done when

- [ ] Its "done when" check passes, shown to one other person
- [ ] It works through the API with the fake clock, with tests for any rule it adds
- [ ] Loading, empty and error states exist
- [ ] Wording follows the glossary
- [ ] Any change to the API or data model is in the docs
- [ ] The Car 7 scene still works

## Biggest risks

| Risk | What to do |
|---|---|
| The engine is late and blocks everyone | Agree the API shapes in hour 1. Build screens against sample responses |
| The plan on screen doesn't match the seed story | Run the Car 7 test on every merge |
| Four people edit the same files | One module or feature folder per package |
| Email fails while filming | Show the in-app banner, and keep a backup recording |
| Tier 2 grows | Build the "MVP version" listed in the [mental model](ux-mental-model.md#9-scope-for-24-hours) and stop there |

## Decisions to confirm with the team

Treated as settled in these documents. Change them early or not at all.

| Decision | Where |
|---|---|
| React, Django and PostgreSQL | [Architecture](architecture.md#stack) |
| One test seam: the HTTP API | [Spec](../.scratch/firstgear-mvp/spec.md) |
| Office Today uses layout C, with parts of B | [Screens](screens.md#today-1) |
| Scoring points, and Priority values | [Scheduling engine](scheduling-engine.md#preferences-scored-out-of-100) |
| Drafted schedules hold their slots for 24 hours | [Scheduling engine](scheduling-engine.md#use-1-draft-a-course) |
| Which Needs Office may override by hand | [Scheduling engine](scheduling-engine.md#needs-never-broken) |
| Three theory classes in the car courses | [Data model](data-model.md#courses) |
| Email address required to enrol | [Spec](../.scratch/firstgear-mvp/spec.md) |
