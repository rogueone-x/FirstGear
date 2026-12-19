# 24: Bills and payments

**What to build:** Office records payments and government fees. The learner sees a clear bill showing what they have paid and what they still owe.

**Blocked by:** 09 (Attention Items, starting with licence dates)

**Status:** done

**Source:** build plan W18; stories 67, 68, 69, 71

- [x] Office records cash, card and UPI payments, and adds government fees and licence services
- [x] The bill shows the school fee, GST, payments and balance, with government fees in their own section without GST
- [x] ₹7,500 breaks into ₹6,355.93 plus ₹1,144.07 GST, with a test
- [x] Part payments leave the right balance, and an unpaid balance never blocks lessons
- [x] An unpaid balance raises an Attention Item 7 days before the driving test, and Office can email a reminder from it
- [x] Harsh's ₹3,750 item appears in the `monday` snapshot, and Priya is half paid
- [x] The bill prints cleanly, and a learner can see only their own

Verified locally: 433 backend tests and the frontend build passed. Chromium smoke
tests with mocked API responses covered the Office payment and reminder flow,
the learner bill at 360 px, and the print layout.
