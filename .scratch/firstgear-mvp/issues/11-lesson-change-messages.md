# 11: Lesson change messages

**What to build:** When Office approves a fix, the learner gets an email and sees a banner on Home before stepping outside.

**Blocked by:** 07 (Adjust and approve a Recovery Plan)

**Status:** done

**Source:** build plan W09; story 36

- [x] Approving sends one email and one banner per affected learner, and none to anyone else
- [x] Nothing is sent before approval, and approving twice sends nothing more
- [x] The message gives the old and new details in plain words, and the banner opens the lesson
- [x] A learner can dismiss the banner
- [x] A failed email doesn't undo the change; Office sees who wasn't reached, with a Call button
- [x] Learner Home refreshes every 15 seconds
- [x] Other modules can send messages the same way

Verified locally: 455 backend tests passed, including Recovery Plan delivery,
repeat approval, learner-only dismissal, and email failure. Frontend build passed.
