# Architecture

One front end, one back end, one database. See the [spec](../.scratch/firstgear-mvp/spec.md) for what it must do.

```
 Browser: React + TypeScript
   /learner (phone)   /instructor (phone)   /office (desktop)   /p/:token (parent link)
        │ REST, JSON
 Django + Django REST Framework
   views ──► services ──► PostgreSQL
                │
                ├── Clock   (real, or set for the demo and tests)
                ├── Mailer  (SMTP, or captured in tests)
                └── Files   (local private folder)
```

## Stack

| Part | Choice |
|---|---|
| Front end | React, TypeScript, Vite, Tailwind, shadcn/ui |
| Data fetching and forms | TanStack Query, React Hook Form, Zod |
| Back end | Python, Django 5.2, Django REST Framework |
| API description | drf-spectacular (OpenAPI) |
| Database | PostgreSQL, Django ORM and migrations |
| Login | JWT (Simple JWT), Argon2 |
| Scheduled jobs | Django management commands, run on a timer by one small scheduler process |
| Tests | Pytest with pytest-django, against the HTTP API. Priority and placing learners together are tested on the engine itself |
| Running it | Docker Compose: database, API, web |

**Left out on purpose:** WebSockets (polling is enough), OR-Tools ([ADR 2](adr/0002-scored-slots-not-a-solver.md)), an event queue, Redis and microservices.

## Modules

| Module | Owns | May call |
|---|---|---|
| **Scheduling** | Finding and ranking slots | Nothing. It is given the state it needs |
| **Lessons** | Lesson states, the Cutoff, lessons left | Scheduling, Messages |
| **Disruption** | Breakdowns, absences, Recovery Plans | People, Scheduling, Lessons, Vehicles, Messages |
| **People** | Enquiries, learners, instructors, documents, Needs, Preferences | Lessons |
| **Journey** | Tracks, next step, licence dates, tests, Skill Ratings | Lessons, Money |
| **Vehicles** | Papers, services, expenses, fines | Lessons |
| **Money** | Charges, payments, bills, instructor pay | Lessons |
| **Attention** | Working out Attention Items | Reads all |
| **Messages** | Email and banners | Nothing |
| **Business** | Figures | Reads all |

Rules:

1. A module changes only its own tables. It asks another module to change theirs.
2. Scheduling never reads the database, sends messages or knows about HTTP. It takes plain Python objects, not Django models. That keeps it easy to reason about.
3. Nothing calls the system time directly. Everything uses the Clock, `common.clock.now()`, and Ruff rejects the usual ways around it. Models extend `common.models.Record` instead of using `auto_now`. Login tokens are the exception: they expire in real time, so setting the demo clock logs nobody out.
4. Figures that can be calculated aren't stored: lessons left, balance, Priority, next step and Attention Items.

## Layout

```
backend/
  config/        settings, urls
  common/        clock, error shape, base model
  <app>/         models.py  serializers.py  views.py  services.py  urls.py  migrations/
  scheduling/    also engine.py, the scheduling engine, with no Django imports
  tests/         tests through the HTTP API, with the fake clock
  manage.py  requirements.txt
frontend/
  src/
    app/         routes and role shells
    features/    learner/  instructor/  office/  share/
    shared/      api client, types, UI parts
docker-compose.yml
```

Views stay thin. Rules live in `services.py`, and a model's `save()` or a signal never hides one.

### Which app holds which module

| Module | Django app |
|---|---|
| Scheduling, Lessons | `scheduling` |
| Disruption, Attention | `automation` |
| People | `learners` (people, availability, share links), `crm` (follow-ups), `instructors`, `documents`, `courses` (courses, enrolments) |
| Journey | `licensing` (licences, RTO tests), `learning` (skills, checklist, practice tests, Test-Ready), `learners` (next step) |
| Vehicles | `fleet`, including breakdowns |
| Money | `finance` |
| Messages | `notifications` |
| Business | `analytics` |
| Login and roles | `accounts` |

An Enquiry and a Learner are the same person record, so it lives once, in `learners`. `automation` holds fixed rules, not a configurable rule builder.

### Django settings to get right first

- Set a custom user model that logs in by email **before the first migration**. Changing it later is painful.
- Use PostgreSQL everywhere, tests included. SQLite can't enforce the [overlap rules](data-model.md#preventing-double-bookings).
- Return the [error shape](api-contract.md#conventions) from one REST Framework exception handler.
- API paths have no trailing slash, as in the API contract.

Front-end types are generated from the OpenAPI output of drf-spectacular, so the two sides can't drift apart.

## Cross-cutting rules

| Topic | Rule |
|---|---|
| **Time** | Stored in UTC, shown in Asia/Kolkata. Shifts and "can't" times are local weekday and time |
| **Money** | Whole paise. Formatted only in the browser |
| **Concurrency** | See [data model](data-model.md#preventing-double-bookings) |
| **Access** | Checked on the server for every request. Hiding a button isn't access control |
| **Files** | Served only through the API, to the learner who owns them and to Office |
| **Email failure** | Recorded and shown to Office. Never undoes the action that triggered it |
| **Refreshing** | Office Today polls every 4 seconds (breakdowns appear within 5), Learner Home and Instructor Today every 15 |
| **Settings** | Prices, Cutoff, buffer, reminder timings and scoring weights live in one config file, `backend/config/school.py` |

## Scheduled jobs

| Job | When | Does |
|---|---|---|
| Day-before reminders | Daily from 6 PM IST | Compose `day-before-reminders` runs `python manage.py send_day_before_reminders --loop` every minute; omit `--loop` for one check. Emails tomorrow's confirmed lessons and pending tests once. |
| Lapse drafts | Hourly | Releases drafted schedules not accepted within 24 hours |

Attention Items need no job, because they are calculated when read.

## Environment variables

`DATABASE_URL`, `SECRET_KEY` (also signs the JWTs), `SMTP_URL`, `MAIL_FROM`, `FILES_DIR`, `APP_URL`, `DEMO_MODE`.

`DEMO_MODE` enables setting the clock and one-tap login as a seeded person. Keep it off anywhere real data is used.
