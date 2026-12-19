# 23: Record and follow up an Enquiry

**What to build:** Office records an Enquiry in one short form, and nobody who contacts the school is forgotten.

**Blocked by:** 09 (Attention Items, starting with licence dates)

**Status:** done

**Source:** build plan W13; stories 48, 49, 50

- [x] The form takes name, phone, email, source, vehicle wanted, licence status and pick-up address
- [x] A known phone number opens the existing record, however the number was typed
- [x] An Enquiry with no follow-up raises an Attention Item after 24 hours, and not before
- [x] Recording a follow-up clears the item
- [x] Sneha's item appears in the `monday` snapshot

Verified through PostgreSQL API tests, including all three self-reported licence
statuses, the 24-hour boundary and Sneha's Monday snapshot. Rendered form tests
confirmed that new records display the submitted status and duplicate phones open
the original record without changing its status.
