# 01: Log in to your role's home

**What to build:** A Learner, Instructor or Office user logs in and lands on their own, still empty, home screen. This is the walking skeleton every other ticket builds on: database, API, web app and tests running together. Build on the Django and React projects already in the repo.

**Already there:** empty Django apps and a blank Vite app. Settings still use SQLite, register none of the project's apps, and `.env.example` is empty.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

**Source:** build plan W00; stories 1, 2

- [x] The project's apps and REST Framework are registered, and the database is PostgreSQL in development and tests
- [x] A custom user model that logs in by email is in place before the first migration
- [x] Settings and secrets come from the environment, and `.env.example` lists every variable in the architecture doc without real values
- [x] One command starts the database, API and web app
- [x] Each role logs in and lands on its own home, with the navigation listed for that role in the screens doc
- [x] Access is checked on the server: a wrong role gets `NOT_ALLOWED`, and no login gets `NOT_LOGGED_IN`
- [x] A learner asking for another learner's data is refused, with a test
- [x] Tests run through the HTTP API against real PostgreSQL, with a replaceable clock and a captured mailer
- [ ] Nothing reads the system time directly
- [x] Errors follow the shape in the API contract, and front-end types are generated from the API

## Comments

**2026-12-19, checked at commit 460ad5e.** Started from a clean copy with an empty database: 28 API tests pass, and all three roles were walked through in a browser. 9 of 10 criteria pass.

Still open: "Nothing reads the system time directly". All of our own code uses `common.clock`, but the login token library checks expiry against real time. This is deliberate, so that setting the demo clock logs nobody out, and it is recorded in `docs/architecture.md`. Aadith needs to accept that exception. Then tick the box and set the status to `done`.
