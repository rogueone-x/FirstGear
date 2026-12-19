# First Gear – Driving School Management System

First Gear is a centralized platform for managing driving school operations, including learner enrollment, lesson scheduling, progress tracking, licence processing, fleet management, and finances. It simplifies daily operations, reduces manual work, and improves coordination between learners, instructors, and administrative staff.

## Team 60

- **Abhijith R Pillai** – Team Leader
- Aadith Anil – Member
- Amala B – Member
- Ajul T.M – Member

## About this build

A web app that runs a driving school: from a person's first enquiry to the day they pass their driving test. Built by four people in a 24-hour hackathon, as a functional prototype with a demo video.

**The idea in one line:** a learner's **Journey** and the school's **Day** meet at the **Lesson**, and anything that threatens either becomes an **Attention Item** with a suggested fix.

## Read in this order

| # | Document | Answers |
|---|---|---|
| 1 | [PROBLEM_STATEMENT.md](PROBLEM_STATEMENT.md) | What were we asked for? |
| 2 | [GLOSSARY.md](GLOSSARY.md) | What do our words mean? |
| 3 | [UX mental model](docs/ux-mental-model.md) | How should it feel, and why? |
| 4 | [Spec](.scratch/firstgear-mvp/spec.md) | What must it do? 90 user stories |
| 5 | [Architecture](docs/architecture.md) | How do the parts fit together? |
| 6 | [Data model](docs/data-model.md) | What do we store? |
| 7 | [Scheduling engine](docs/scheduling-engine.md) | How are slots chosen and repaired? |
| 8 | [API contract](docs/api-contract.md) | How do the screens talk to the server? |
| 9 | [Screens](docs/screens.md) | What is on each screen, in every state? |
| 10 | [Build plan](docs/build-plan.md) | Who builds what, in which order? |
| 11 | [Demo and seed data](docs/demo-and-seed.md) | What do we show, and with what data? |

[docs/adr/](docs/adr/) records decisions that would otherwise look odd. [Suggestion.md](Suggestion.md) is the team's original proposal, kept for reference: where it differs, the documents above win.

## If two documents disagree

The problem statement wins, then the spec, then the rest. Fix the one that is wrong instead of working around it.

## Running it

You need Docker. Once, copy the settings: `cp .env.example .env`. Then one command starts the database, API and web app:

```
docker compose up --build
```

Open http://localhost:5173. With `DEMO_MODE=true` there is a login for each role, all with the password `firstgear-demo`: `learner@example.com`, `instructor@example.com` and `office@example.com`.

| To | Run |
|---|---|
| Run the tests | `docker compose exec api pytest -p no:cacheprovider` |
| Lint the API code you changed | `docker compose exec api ruff check --no-cache <app>` |
| Check types and lint the web app | `docker compose exec web npm run typecheck`, then `npm run lint` |
| Add a migration | `docker compose exec api python manage.py makemigrations` |
| Rebuild frontend dependencies with a fresh volume | `docker compose up -d --build --no-deps --renew-anon-volumes web` |

The frontend image verifies Rolldown, TypeScript and Oxlint after installing the
locked dependencies. If npm skips a required native package, the build retries
installation and fails if verification still does not pass. Use the fresh-volume
command above to replace an existing incomplete dependency installation.

After changing the API, regenerate the front-end types and keep both generated files:

```
docker compose exec -T api python manage.py spectacular --format openapi-json > frontend/openapi.json
cd frontend && npm run types
```

## Test data

To fill the database with a busy month at FirstGear, ending today:

```
docker compose exec api python manage.py seed_data
```

It stops if the database already has data. Add `--reset` to **delete everything** and start again,
which is also how to bring the dates up to date on a later day. It needs `DEMO_MODE=true`.

Every seeded person can log in with the password `firstgear-demo`. Office, Suresh (instructor) and
Priya (learner) use the emails above. Everyone else is their name at `example.invalid`, such as
`deepa@example.invalid`.

| Scene in the problem statement | Look at |
|---|---|
| A nervous beginner calls | Enquiries: Sneha (forgotten), Rahul (trial tomorrow), Meghna (trial done, ready to join), Karan (just turned 18). Ishaan has just enrolled: no documents, and lessons to accept |
| The 7 AM rush | 15 learners before 9 AM, today and tomorrow. Vikram called in sick, Car 11 is at the garage, Kavya must have a woman instructor, Rohan has a pick-up, Yash is on Extra Lessons. Yesterday: Manoj cancelled late, Zoya in time, Om didn't show up |
| Lesson 12 of 20 | Priya: weak at reverse parking and hill start, Suresh goes on leave in 4 days, and her parent has a progress link. Aarav to Juhi take the online test next week, and 4 of the 10 are Theory-Ready |
| Licence to test day | Kiran's licence is running out, Lata's has expired, Nikhil can book, Arjun's test is tomorrow in Car 7, Harsh still owes, Varun failed, Tanvi passed |
| Car 7 won't start | Log in as Suresh before his lessons start and report it. Car 5's service, Scooter 4's insurance and Car 12's PUC need attention. Two fines are unsettled: Car 2's matches a lesson, Car 9's doesn't |
| The end of the month | Business: about four months of fees, payments, dues, running costs, breakdowns and test results |

The data uses the real clock. If you set the demo clock, restart the API to go back to real time.
For filming, use the [fixed snapshots](docs/demo-and-seed.md) instead.

## Learner's Licence dates

Office opens **People**, selects a person, then **Licence and tests**, and records their licence number and issue
date. The learner sees the earliest driving-test date and the last valid day under
**Course → Licence and tests**. Office's learner list highlights licences expiring within 30 days
and licences already expired. Refresher learners use a full licence instead.

`docker compose up --build` also starts the licence-reminder worker. It emails learners
when the 30-day waiting period ends, expiry approaches, or their licence has expired.
Set `SMTP_URL` in `.env` to deliver email; with it empty, messages print in the worker's
log. Failed delivery is shown on the Office learner page and retried automatically.

```sh
docker compose exec api python manage.py migrate
docker compose exec api pytest -p no:cacheprovider tests/test_licence_dates.py tests/test_licence_reminders.py
docker compose exec api python manage.py send_licence_reminders
docker compose logs licence-reminders
```

Use `send_licence_reminders` for a manual reminder pass; the worker runs automatically
every minute. See the [licence API contract](docs/api-contract.md#licence-dates-ticket-18)
for date rules and the booking integration function.

## Prototype

`prototype/office-today/index.html` is a throwaway mock-up of the Car 7 breakdown. Open it in a browser. Use it as a reference for layout and behaviour, and don't copy its code.

## Tickets

The work is split into 46 tickets in `.scratch/firstgear-mvp/issues/`. Take any ticket whose blockers are done, lowest number first. They came from the [build plan](docs/build-plan.md); where the two differ on what blocks what, follow the tickets.

[TIMELINE.md](TIMELINE.md) shows who builds which ticket, and when.
