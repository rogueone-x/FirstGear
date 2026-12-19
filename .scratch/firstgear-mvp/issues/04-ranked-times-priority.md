# 04: Ranked times, reasons and Priority

**What to build:** Free times come back best first, each with a plain-language reason such as "Same instructor, your usual time". When nothing meets every Need, the closest options come back instead, each naming the Needs it would break. The engine can also order several learners by Priority.

**Blocked by:** 03 (Free times that respect every Need)

**Status:** done

**Source:** build plan W02; stories 8, 10, 14, 18

- [x] Options are scored on the Preferences and points in the scheduling engine doc, and the weights live in config
- [x] The reason joins the two highest-scoring Preferences
- [x] With `near` set, closeness to that time replaces the preferred-time score
- [x] Ties always resolve the same way: earlier start, then lower id
- [x] Near misses appear only when there are no options, and none is ever applied automatically
- [x] Priority matches the worked examples in the scheduling engine doc, including halving after 3 days in a row and 0.5 for Refresher
- [x] When learners are placed together, the more urgent one gets the contested slot and no confirmed lesson is displaced
- [x] With 15 learners wanting 7 AM and 9 instructors available, at most 9 are placed and the rest get nearby alternatives
