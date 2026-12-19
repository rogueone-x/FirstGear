# 34: Business: income and dues

**What to build:** The owner, logged in as Office, sees how much the school earned, from where, and who still owes money. This ticket also creates the three months of seeded history behind Business.

**Blocked by:** 24 (Bills and payments)

**Status:** done

**Source:** build plan W20; stories 73, 74

- [x] Income is shown by course, extra lessons, licence services and refresher lessons, and by cash, card and UPI
- [x] Government fees are kept apart from the school's income
- [x] A switch changes between today, this week and this month, and every figure names its period
- [x] A list shows who owes money and how much
- [x] History comes from a script with a fixed random seed, so figures are identical on every load, and includes the mix in the demo and seed doc
- [x] Every figure matches a hand count of the seed data
- [x] With no data, it says "Not enough data yet" instead of 0

Verified on PostgreSQL: 487 backend tests pass, including HTTP hand counts for
three months and the Monday snapshot, repeated loads, role access, local period
boundaries, dues and the empty response; the Car 7 scene also passes separately.
The Office Business screen uses the generated API type; its frontend build and
lint pass. School charges and unallocated payment receipts are labeled as
different measures; government charges are separate. Export remains ticket 44.
