# 09: Attention Items, starting with licence dates

**What to build:** Office Today opens with a row of Attention Items, most urgent first. The first rules cover licence dates: a Learner's Licence about to run out, and a learner who can now take the driving test. Later tickets add their own rules to the same list.

**Blocked by:** 02 (Load the Monday snapshot)

**Status:** ready-for-agent

**Source:** build plan W06, W16; story 60

- [ ] Items are calculated from current state when read, so one disappears when its cause is fixed
- [ ] Each item has a stable key, urgency, title, detail, deadline and suggested action
- [ ] A Learner's Licence raises an item 30 days before it expires, and not at 31
- [ ] A learner with no driving test booked raises an item from day 30 after issue, and not at day 29
- [ ] Kiran's item appears in the `monday` snapshot
- [ ] With nothing to fix, the screen says "Nothing needs fixing"
- [ ] Adding a rule doesn't require changing existing rules
