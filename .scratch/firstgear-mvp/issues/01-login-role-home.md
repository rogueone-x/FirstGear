# 01: Log in to your role's home

**What to build:** A Learner, Instructor or Office user logs in and lands on their own, still empty, home screen. This is the walking skeleton every other ticket builds on: database, API, web app and tests running together. Build on the Django and React projects already in the repo.

**Already there:** empty Django apps and a blank Vite app. Settings still use SQLite, register none of the project's apps, and `.env.example` is empty.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

**Source:** build plan W00; stories 1, 2

- [ ] The project's apps and REST Framework are registered, and the database is PostgreSQL in development and tests
- [ ] A custom user model that logs in by email is in place before the first migration
- [ ] Settings and secrets come from the environment, and `.env.example` lists every variable in the architecture doc without real values
- [ ] One command starts the database, API and web app
- [ ] Each role logs in and lands on its own home, with the navigation listed for that role in the screens doc
- [ ] Access is checked on the server: a wrong role gets `NOT_ALLOWED`, and no login gets `NOT_LOGGED_IN`
- [ ] A learner asking for another learner's data is refused, with a test
- [ ] Tests run through the HTTP API against real PostgreSQL, with a replaceable clock and a captured mailer
- [ ] Nothing reads the system time directly
- [ ] Errors follow the shape in the API contract, and front-end types are generated from the API
