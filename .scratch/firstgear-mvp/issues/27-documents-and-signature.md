# 27: Documents and signature

**What to build:** A new learner uploads their ID, address proof and photo and signs the enrolment form on their phone. Office checks them.

**Blocked by:** 25 (Enrol an Enquiry)

**Status:** done

**Source:** build plan W14; stories 53, 54, 55

- [x] All three uploads and the signature work on a phone
- [x] Wrong file types and oversized files are refused with a clear message
- [x] Files can be opened only by the learner who owns them and by Office, with a test
- [x] Office marks each document as checked, and the record shows who did so and when
- [x] The learner sees what is missing, waiting or checked, and isn't asked again

Verified in 360px touch emulation and `test_documents.py` (including duplicate upload, access, rejection and audit checks).
