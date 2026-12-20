import { useState, type ReactNode } from 'react'
import { Link, Navigate, useLocation, useParams } from 'react-router'
import { BackLink, oneOf, TaskLink, useQueryState, useTaskState } from '@/app/navigation'
import { balanceText, latestDriving, nextTestStep, TestState } from '@/features/TestState'
import { useBill } from '@/features/learner/bill'
import { useDraft } from '@/features/learner/courseDraft'
import { Documents } from '@/features/learner/Documents'
import { DraftedSchedule } from '@/features/learner/DraftedSchedule'
import { useLearnerProfile } from '@/features/learner/learnerProfile'
import { LessonRows } from '@/features/learner/LessonCard'
import { kindText } from '@/features/learner/LessonDetails'
import { useLicenceDates } from '@/features/learner/licenceDates'
import { PreferencesEditor } from '@/features/learner/Preferences'
import { Checklist, SkillSummary } from '@/features/learner/Progress'
import { joiningState, useJoining } from '@/features/learner/queries'
import { useProgress } from '@/features/learner/useProgress'
import { Invitation } from '@/features/office/Invitation'
import { LearnerRepeatEnquiry } from '@/features/office/RepeatEnquiry'
import { lessonPath, useLearnerLessons, useLearnerSummary } from '@/features/office/queries'
import { TestReady } from '@/features/TestReady'
import { labels, weakest } from '@/features/skillLevels'
import { api, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { count, dayAndTime, isoDay } from '@/shared/format'
import { Button } from '@/shared/ui/button'
import { CallLink, Facts, Loaded, Notice, Outcome, PageHeader, Refusal, RowArrow, rowLink, Rows, Section, useChange } from '@/shared/ui/page'

type Summary = components['schemas']['LearnerList']

/** Who a page is about, above whatever it is for. */
export function LearnerRecord({ part, children }: { part?: string; children: (learner: Summary) => ReactNode }) {
  const { learnerId = '' } = useParams()
  const summary = useLearnerSummary(learnerId)
  const learner = summary.data
  const back = part ? <BackLink to={`/office/learners/${learnerId}`} label={learner?.name ?? 'Learner'} /> : <BackLink to="/office/people?view=learners" label="People" />
  if (learner && !learner.course) return <Navigate replace to={`/office/learners/enquiries/${learnerId}`} />
  return <div className="mx-auto grid max-w-5xl gap-5 print:max-w-none">
    <div className="print:hidden"><PageHeader back={back} title={learner ? `${learner.name}${part ? ` · ${part}` : ''}` : part ?? 'Learner'}
      context={learner?.course} actions={learner && <CallLink name={learner.name} phone={learner.phone} />} /></div>
    {/^\d+$/.test(learnerId) && learner !== null ? <Loaded query={summary} what="this learner">{(data) => data && children(data)}</Loaded>
      : <p>There is no such learner. <Link className="text-primary underline" to="/office/people">Open People</Link></p>}
  </div>
}

type Task = { title: string; detail?: string; to: string }

/** What Office has to do for a learner next. The learner's own tasks follow from the same facts. */
function Overview({ learner: { id, name } }: { learner: Summary }) {
  const arrived = useTaskState()?.done
  const [licence, bill, joining, progress, draft, lessons] = [useLicenceDates(id), useBill(id), useJoining(id), useProgress(id), useDraft(id), useLearnerLessons(id)]
  const base = `/office/learners/${id}`
  const state = (query: { isError: boolean }) => query.isError ? 'Couldn’t check' : 'Checking…'
  const joins = joining.data?.course ? joiningState(joining.data) : null
  const step = licence.data?.has_licence_track ? nextTestStep(licence.data) : null
  const held = draft.data?.status === 'ready' ? draft.data : null
  const next = lessons.data?.upcoming[0]
  const tasks: Task[] = []
  if (step?.by === 'Office') tasks.push({ title: step.title, detail: step.detail, to: `${base}/tests${step.task ? `?task=${step.task}` : ''}` })
  if (joins && joins.unchecked > 0) tasks.push({ title: `Office to check ${count(joins.unchecked, 'document')}`, to: `${base}/joining` })
  if (draft.data?.status !== 'ready' && draft.data?.still_to_schedule && !draft.data.road_lesson_notice) {
    tasks.push({ title: `Office to draft ${count(draft.data.still_to_schedule, 'lesson')}`, to: `${base}/schedule` })
  }
  const failed = [licence, joining, draft].some((query) => query.isError)
  const focus = progress.data && weakest(progress.data.skills)[0]
  const parts: [string, string, string][] = [
    ['schedule', 'Schedule', next ? `Next ${dayAndTime(next.starts_at)}${held ? ` · ${held.lessons.length} held` : ''}` : held ? `${count(held.lessons.length, 'lesson')} held until ${dayAndTime(held.expires_at!)}`
      : lessons.data && draft.data ? `Nothing booked${draft.data.still_to_schedule ? ` · ${draft.data.still_to_schedule} to schedule` : ''}` : state(lessons.isError ? lessons : draft)],
    ['progress', 'Progress', progress.data ? focus ? `Work on ${focus.name} · ${labels[focus.rating!].toLowerCase()}` : progress.data.skills.length ? 'Every rated skill is Confident' : 'No lesson rated yet' : state(progress)],
    ['joining', 'Joining', joining.data ? !joins ? 'No active course' : joins.missing > 0 ? `${joins.missing} of ${joins.total} still to come` : joins.unchecked > 0 ? `${joins.unchecked} to check` : 'Complete' : state(joining)],
    ['tests', licence.data?.has_licence_track === false ? 'Licence' : 'Licence and tests', licence.data ? step?.title ?? (licence.data.licence ? 'Full licence recorded' : 'Full licence not recorded') : state(licence)],
    ['bill', 'Bill', bill.data ? balanceText(bill.data) : state(bill)],
  ]
  return <>
    {arrived === 'enrolled' && <Outcome title={`${name} is enrolled`} />}
    {arrived === 'existing' && <Notice role="status"><p><b>This phone number is already on record</b> as {name}, so no enquiry was made.</p></Notice>}
    <LearnerRepeatEnquiry learnerId={id} />
    <Invitation learnerId={id} />
    <div className="grid items-start gap-6 lg:grid-cols-2">
      <div className="grid gap-5">
        <Section id="next-title" title="Next for Office">
          {failed && <p role="alert" className="text-destructive">We couldn’t check everything, so something may be missing here.</p>}
          {tasks.length === 0 ? !failed && <p className="text-muted-foreground">Nothing for Office to do right now.</p>
            : <Rows>{tasks.map((task, index) => <li key={task.title}><TaskLink back={name} id={`task-${index}`} to={task.to} className={rowLink}>
              <span className="grid"><span className="font-medium">{task.title}</span>{task.detail && <span className="text-[.8125rem] text-muted-foreground">{task.detail}</span>}</span><RowArrow /></TaskLink></li>)}</Rows>}
        </Section>
        <Section id="booking-title" title="Next booking">
          {next ? <p><TaskLink back={name} id="next-booking" className="text-primary underline" to={lessonPath(next.id, isoDay(next.starts_at))}>{dayAndTime(next.starts_at)}</TaskLink> · {kindText(next.kind)} · {next.instructor.name} · {next.vehicle.name}</p>
            : <p>{lessons.data ? 'Nothing booked.' : state(lessons)}</p>}
        </Section>
      </div>
      <nav aria-label={`${name}’s record`}><Rows>{parts.map(([path, title, value]) => <li key={path}><TaskLink back={name} id={`part-${path}`} to={`${base}/${path}`} className={rowLink}>
        <span className="grid"><span className="font-medium">{title}</span><span className="text-[.8125rem] text-muted-foreground">{value}</span></span><RowArrow /></TaskLink></li>)}
        <li><TaskLink back={name} id="part-enquiry" to={`/office/learners/enquiries/${id}?task=history`} className={rowLink}>Previous enquiry<RowArrow /></TaskLink></li></Rows></nav>
    </div>
    {licence.data?.has_licence_track && latestDriving(licence.data)?.result === 'pending' && <Section id="test-title" title="Driving test">
      <TestState dates={licence.data} bill={bill} readiness={{ data: progress.data && progress.data.test_ready, isError: progress.isError }} />
    </Section>}
  </>
}

export function Learner() {
  const { learnerId } = useParams()
  // Where reminders used to link, before booking a test had its own page.
  if (useLocation().hash === '#book-test') return <Navigate replace to={`/office/learners/${learnerId}/tests?task=appointment`} />
  return <LearnerRecord>{(learner) => <Overview key={learner.id} learner={learner} />}</LearnerRecord>
}

function DraftCourse({ id }: { id: string }) {
  const draft = useDraft(id)
  const make = useChange(() => unwrap(api.POST('/api/drafts', { body: { learner_ids: [id] } })))
  const result = make.data?.[0]
  if (!draft.data) return <Loaded query={draft} what="the draft">{() => null}</Loaded>
  const { status, still_to_schedule: remaining, road_lesson_notice: notice } = draft.data
  return <Section id="draft-title" title="Course lessons">
    {status !== 'ready' && <p>{remaining === null ? 'No active course.' : remaining === 0 ? 'All included lessons are placed.' : `${count(remaining, 'lesson')} still to schedule.`} {notice}</p>}
    {status !== 'ready' && Boolean(remaining) && !notice && <Button className="justify-self-start" disabled={make.isPending} onClick={() => make.mutate()}>{make.isPending ? 'Drafting…' : `Draft ${count(remaining!, 'lesson')}`}</Button>}
    <Refusal error={make.error} />
    {result && result.status !== 'ready' && <p role="status">No lessons could be held. Check availability below, or place lessons from Today.</p>}
    {result?.status === 'ready' && Boolean(result.still_to_schedule) && <p role="status">{result.still_to_schedule} couldn’t be placed. They are in Today, under Needs action.</p>}
    <DraftedSchedule learnerId={id} office />
  </Section>
}

const weekdays = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']

function Availability({ id }: { id: string }) {
  const profile = useLearnerProfile(id)
  const [params, update] = useQueryState()
  const editing = params.get('task') === 'availability'
  return <Section id="availability-title" title="Availability and pick-up" actions={<Button variant="outline" onClick={() => update({ task: editing ? null : 'availability' })}>{editing ? 'Close' : 'Edit availability'}</Button>}>
    <Loaded query={profile} what="availability">{(data) => editing
      ? <PreferencesEditor key={id} profile={data} lessonPath={(lesson, startsAt) => lessonPath(lesson, isoDay(startsAt))} />
      : <Facts facts={[
        ['Pick-up', data.pickup_address || 'Not recorded'],
        ['Instructor', data.woman_instructor_must ? 'Needs a woman instructor' : null],
        ['Can’t do', times(data.availability, 'cant') || 'No times recorded'],
        ['Prefers', times(data.availability, 'prefer') || null],
      ]} />}</Loaded>
  </Section>
}

const times = (rows: components['schemas']['Profile']['availability'], kind: string) => rows.filter((row) => row.kind === kind)
  .sort((a, b) => a.weekday - b.weekday || a.from_time.localeCompare(b.from_time))
  .map((row) => `${weekdays[row.weekday]} ${row.from_time.slice(0, 5)}–${row.to_time.slice(0, 5)}`).join(', ')

const FIRST = 7

function Schedule({ learner: { id } }: { learner: Summary }) {
  const lessons = useLearnerLessons(id)
  const [all, setAll] = useState(false)
  const to = (lesson: components['schemas']['LearnerLesson']) => lessonPath(lesson.id, isoDay(lesson.starts_at))
  return <div className="grid items-start gap-6 lg:grid-cols-2">
    <div className="grid gap-5">
      <Loaded query={lessons} what="lessons">{({ upcoming, past }) => <>
        <Section id="upcoming-title" title={`Confirmed (${upcoming.length})`}>
          {upcoming.length === 0 ? <p>Nothing confirmed.</p> : <LessonRows office lessons={all ? upcoming : upcoming.slice(0, FIRST)} back="this schedule" to={to} />}
          {!all && upcoming.length > FIRST && <Button variant="outline" className="justify-self-start" onClick={() => setAll(true)}>Show {upcoming.length - FIRST} more</Button>}
        </Section>
        <details><summary className="min-h-9 cursor-pointer py-2 font-semibold">Past and cancelled ({past.length})</summary>
          {past.length === 0 ? <p>None.</p> : <LessonRows office lessons={past} back="this schedule" to={to} />}</details>
      </>}</Loaded>
    </div>
    <div className="grid gap-5"><DraftCourse id={id} /><Availability id={id} /></div>
  </div>
}

export const LearnerSchedule = () => <LearnerRecord part="Schedule">{(learner) => <Schedule key={learner.id} learner={learner} />}</LearnerRecord>

function Progress({ learner: { id } }: { learner: Summary }) {
  const progress = useProgress(id)
  return <Loaded query={progress} what="progress">{(data) => <div className="grid items-start gap-6 lg:grid-cols-2">
    <div className="grid gap-5"><SkillSummary data={data} /></div>
    <div className="grid gap-5"><Checklist items={data.checklist} editable /><TestReady id={id} /></div>
  </div>}</Loaded>
}

export const LearnerProgress = () => <LearnerRecord part="Progress">{(learner) => <Progress key={learner.id} learner={learner} />}</LearnerRecord>

export function LearnerJoining() {
  const [params] = useQueryState()
  const focus = oneOf(params.get('document'), ['id', 'address', 'photo', 'signature'], '')
  return <LearnerRecord part="Joining">{(learner) => <Documents key={learner.id} id={learner.id} office focus={focus} />}</LearnerRecord>
}
