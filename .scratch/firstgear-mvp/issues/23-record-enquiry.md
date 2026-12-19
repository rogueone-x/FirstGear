# 23: Record and follow up an Enquiry

**What to build:** Office records an Enquiry in one short form, and nobody who contacts the school is forgotten.

**Blocked by:** 09 (Attention Items, starting with licence dates)

**Status:** ready-for-agent

**Source:** build plan W13; stories 48, 49, 50

- [ ] The form takes name, phone, email, source, vehicle wanted, licence status and pick-up address
- [x] A known phone number opens the existing record, however the number was typed
- [x] An Enquiry with no follow-up raises an Attention Item after 24 hours, and not before
- [x] Recording a follow-up clears the item
- [x] Sneha's item appears in the `monday` snapshot

Licence-status input remains open: the shared people-model field is awaiting Amala.
Other criteria were verified through PostgreSQL API tests and a rendered form
test confirming that a duplicate phone opens the existing record.
