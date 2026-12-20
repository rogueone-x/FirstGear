# FirstGear

The operations of FirstGear Driving School, from a person's first contact to the day they pass their driving test.

## Language

### People

**Enquiry**:
A person who has contacted the school but not enrolled in a course, including anyone who has only taken a **Trial Lesson**. On enrolling, the same person becomes a **Learner**.
_Avoid_: Lead, prospect

**Repeat Enquiry**:
What a person already on record, whether an **Enquiry** or a **Learner**, sends through the public form. It waits for **Office** to handle it and never changes their record.
_Avoid_: Duplicate, second enquiry

**Learner**:
A person enrolled in a course.
_Avoid_: Student, customer, applicant

**Instructor**:
A person who teaches **Lessons** and records how each **Learner** did.
_Avoid_: Teacher, trainer, driver

**Office**:
The people who run the school, including the owner. They handle enquiries, fees, licence paperwork, vehicles and disruptions.
_Avoid_: Admin, staff, owner (as a separate role)

### Time

**Journey**:
One person's path through the school, from **Enquiry** to passed test.
_Avoid_: Pipeline, funnel

**Day**:
Everything the school has scheduled between 6 AM and 8 PM on one date, across all instructors and vehicles.
_Avoid_: Timetable, roster

**Lesson**:
One person taught by one instructor, in one vehicle, at one time. It is where a **Journey** meets a **Day**.
_Avoid_: Session, class, appointment

**Trial Lesson**:
A **Lesson** taken by an **Enquiry** before deciding whether to enrol.
_Avoid_: Demo, free lesson

**Extra Lesson**:
A **Lesson** taken after a course's included lessons are used up, charged at a set price.
_Avoid_: Add-on, top-up

### Scheduling

**Need**:
A condition that a **Lesson** must never break, such as a woman instructor marked as a must, or a time the **Learner** can't do.
_Avoid_: Hard constraint, requirement

**Preference**:
A condition that scheduling meets as far as possible but may give up, such as a favoured time or the same **Instructor** as last time.
_Avoid_: Soft constraint, need

**Cutoff**:
The moment 3 hours before a **Lesson** starts. After it, the **Lesson** can no longer be moved, and cancelling it uses it up.
_Avoid_: Cooldown, grace period

**Priority**:
How urgently a **Learner** needs open slots: lessons remaining divided by days left until their driving test. It is lowered for a **Learner** who has had lessons several days in a row, and never takes a confirmed **Lesson** from someone else.
_Avoid_: Rank, score, urgency

**Waiting List**:
The **Learners** who want a slot that is currently full. A freed slot is offered to them in order of **Priority**.
_Avoid_: Queue, standby

### Progress

**Training Track**:
The part of a **Journey** that covers theory, **Lessons** and readiness for the driving test.

**Licence Track**:
The part of a **Journey** that covers documents, the **Learner's Licence**, the waiting period and the driving test.
_Avoid_: RTO process, paperwork

**Payment Track**:
The part of a **Journey** that covers what has been paid and what is still owed.

**Learner's Licence**:
The temporary licence that must be issued before any **Lesson** on the road. It is a document, not a **Learner**, and many **Learners** do not have one yet.
_Avoid_: LL, learner licence, permit

**Skill Rating**:
An **Instructor's** judgement of one driving skill after a **Lesson**: Needs work, Getting there or Confident.
_Avoid_: Score, grade, marks

**Theory-Ready**:
Having passed enough practice tests to take the online test for a **Learner's Licence**.
_Avoid_: Test-ready

**Test-Ready**:
Confirmed by an **Instructor** as able to take the RTO driving test. **Skill Ratings** can suggest it, but never grant it.
_Avoid_: Ready, theory-ready

### Disruption

**Unplaced Lesson**:
A course lesson that drafting found no slot for, which waits for Office to place it at the closest slot, once any **Need** it breaks is agreed with the **Learner**. It is not a **Lesson** until it is placed.
_Avoid_: Failed lesson, orphan lesson

**Attention Item**:
Something that has broken, or will soon break, a **Journey** or a **Day**, with someone responsible for it, a deadline and a suggested fix.
_Avoid_: Alert, notification, ticket

**Recovery Plan**:
A proposed set of changes to the **Lessons** affected by a disruption, which takes effect only once the office approves it.
_Avoid_: Reshuffle, auto-reassignment
