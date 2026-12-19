import { CalendarDays, Check, Plus } from 'lucide-react'
import { cn } from 'cn'
import { useState } from 'react'
import { Link, Navigate, useLocation } from 'react-router'
import { BackLink, TaskLink, useEntryState } from '@/app/navigation'
import { latestDriving, nextTestStep, testDate } from '@/features/TestState'
import { BookLesson } from '@/features/learner/BookLesson'
import { money } from '@/features/learner/bill'
import { useDraft } from '@/features/learner/courseDraft'
import { DraftedSchedule } from '@/features/learner/DraftedSchedule'
import { lessonStatus } from '@/features/learner/LessonCard'
import { kindText } from '@/features/learner/LessonDetails'
import { useLicenceDates } from '@/features/learner/licenceDates'
import { useHome, useSchedule, type Lesson } from '@/features/learner/queries'
import { api, unwrap } from '@/shared/api/client'
import { count, dateText, dayAndTime, isoDay, shortDay, timeRange } from '@/shared/format'
import { Button } from '@/shared/ui/button'
import { Loaded, Notice, Outcome, PageHeader, Refusal, RowArrow, rowLink, Rows, Section, Tag, useChange } from '@/shared/ui/page'
import { useMe } from '@/shared/useMe'

const FIRST = 7

/** What booking would be: one of the course's lessons, or an extra one at its price. Null if neither. */
function useBooking() {
  const id = useMe().data?.learner?.id
  const [draft, schedule] = [useDraft(id), useSchedule(id)]
  if (!draft.data || !schedule.data) return { draft, schedule, kind: undefined }
  const { still_to_schedule: remaining, road_lesson_notice: notice } = draft.data
  const price = remaining === 0 ? schedule.data.extra_price_paise : null
  const kind = notice ? null : (remaining ?? 0) > 0 ? 'course' as const : price ? 'extra' as const : null
  return { draft, schedule, kind, price, remaining, notice }
}

function Changes() {
  const home = useHome()
  const dismiss = useChange((id: string) => unwrap(api.POST('/api/messages/{message_id}/seen', { params: { path: { message_id: id } } })))
  if (!home.data?.banners.length) return null
  return <Section id="changes" title={`Messages and changes (${home.data.banners.length})`}>
    <ul className="grid gap-3">{home.data.banners.map((banner) => <li key={banner.id}><Notice tone={banner.kind === 'lesson-change' ? 'warning' : 'plain'}>
      <p className="whitespace-pre-line">{banner.text}</p>
      <div className="flex flex-wrap gap-2">
        {banner.lesson_id && <Button asChild variant="outline"><TaskLink back="Schedule" id={`banner-${banner.id}`} to={`/learner/lessons/${banner.lesson_id}`}>{banner.kind === 'lesson-change' ? 'View change' : 'View details'}</TaskLink></Button>}
        <Button variant="ghost" disabled={dismiss.isPending} onClick={() => dismiss.mutate(banner.id)}>Mark as seen</Button>
      </div>
    </Notice></li>)}</ul>
    <Refusal error={dismiss.error} />
  </Section>
}

function ScheduleRows({ lessons }: { lessons: Lesson[] }) {
  if (lessons.length === 0) return null

  return <Rows>{lessons.map((lesson) => {
    const [weekday, date] = shortDay(lesson.starts_at).split(', ')
    return <li key={lesson.id}>
      <TaskLink back="Schedule" id={`lesson-${lesson.id}`} to={`/learner/lessons/${lesson.id}`} className={rowLink}>
        <time dateTime={isoDay(lesson.starts_at)}
          className="flex w-14 shrink-0 flex-col justify-center self-stretch border-r pr-2 text-[.8125rem] leading-tight font-medium">
          <span>{weekday},</span><span>{date}</span>
        </time>
        <span className="flex min-w-0 flex-1 flex-col gap-1 min-[460px]:flex-row min-[460px]:items-center min-[460px]:gap-3">
          <span className="grid min-w-0 flex-1 gap-0.5">
            <span className="font-semibold tabular-nums">
              {timeRange(lesson.starts_at, lesson.ends_at)}{lesson.kind !== 'course' && ` · ${kindText(lesson.kind)}`}
            </span>
            <span className="text-[.8125rem] text-muted-foreground">{lesson.instructor.name} · {lesson.vehicle.name}</span>
            {lesson.changed_by_school && <Tag tone="warning">Changed by the school</Tag>}
          </span>
          <span className="flex items-center gap-1.5 text-[.8125rem] text-muted-foreground">
            {lesson.status === 'confirmed' && <Check aria-hidden className="size-4 shrink-0" />}
            {lessonStatus(lesson)}
          </span>
        </span>
        <RowArrow />
      </TaskLink>
    </li>
  })}</Rows>
}

export function Lessons() {
  const { hash } = useLocation()
  const { draft, schedule, kind, price, remaining, notice } = useBooking()
  const licence = useLicenceDates(useMe().data?.learner?.id)
  const [all, setAll] = useEntryState('all')
  const [past, setPast] = useEntryState('past')
  // Where earlier links and messages lead.
  const linked = /^#lesson-(\d+)$/.exec(hash)?.[1]
  if (linked) return <Navigate replace to={`/learner/lessons/${linked}`} />
  if (hash === '#book') return <Navigate replace to="/learner/lessons/book" />
  const test = licence.data && latestDriving(licence.data)
  const unreserved = test?.result === 'pending' && test.reservation !== 'reserved' ? test : null

  return (
    <div className="grid gap-5">
      <PageHeader title="Schedule" actions={kind && <Button asChild><TaskLink back="Schedule" id="find-lesson" to="/learner/lessons/book">
        <Plus aria-hidden />
        {kind === 'extra' ? `Find an extra lesson · ${money(price!)}` : 'Find a lesson'}</TaskLink></Button>} />
      {notice && <p>{notice}</p>}
      {draft.data?.status === 'ready' && draft.data.lessons.length > 0 && draft.data.expires_at && <Notice>
        <p><b>{count(draft.data.lessons.length, 'lesson')} held until {dayAndTime(draft.data.expires_at)} IST.</b>{' '}
          {remaining ? `${remaining} still to schedule.` : 'All included lessons are placed.'}</p>
        <Button asChild className="justify-self-start"><TaskLink back="Schedule" id="review-draft" to="/learner/lessons/draft">Review draft</TaskLink></Button>
      </Notice>}
      {draft.data?.status === 'lapsed' && <Notice tone="warning"><p>Your held lessons have lapsed. Contact Office about a new draft.</p></Notice>}
      <Changes />
      <Loaded query={schedule} what="your schedule">{({ upcoming, past: earlier }) => <>
        <Section id="upcoming-title" title="Coming up">
          {unreserved && <TaskLink back="Schedule" id="pending-test" to="/learner/course/test"
            className={cn(rowLink, 'rounded-lg border bg-card px-3')}>
            <span aria-hidden className="flex shrink-0 items-center self-stretch border-r pr-3">
              <CalendarDays className="size-5 text-muted-foreground" />
            </span>
            <span className="grid min-w-0 flex-1 gap-0.5">
              <time dateTime={testDate(unreserved)} className="text-[.8125rem] text-muted-foreground">{dateText(testDate(unreserved))}</time>
              <span className="font-semibold">Driving test</span>
              <span className="text-[.8125rem] text-muted-foreground">Not confirmed yet · {nextTestStep(licence.data!).title}</span>
            </span>
            <RowArrow />
          </TaskLink>}
          {upcoming.length === 0 && <p>Nothing is booked.{kind === null && remaining === null && ' Office can help you set up a course.'}</p>}
          <ScheduleRows lessons={all ? upcoming : upcoming.slice(0, FIRST)} />
          {!all && upcoming.length > FIRST && <Button variant="outline" className="justify-self-start" onClick={() => setAll('1')}>Show {upcoming.length - FIRST} more</Button>}
          {remaining === 0 && <p className="text-muted-foreground">No more included lessons to book.{price ? ` An extra lesson is ${money(price)} including GST.` : ''}</p>}
        </Section>
        <details open={past === '1'} onToggle={(event) => setPast(event.currentTarget.open ? '1' : '')}>
          <summary className="min-h-11 cursor-pointer py-2 font-semibold">Past lessons ({earlier.length})</summary>
          {earlier.length === 0 ? <p>No lesson history yet.</p>
             : <ScheduleRows lessons={earlier} />}
        </details>
      </>}</Loaded>
      <TaskLink back="Schedule" id="availability" to="/learner/preferences" className="inline-flex min-h-11 items-center justify-self-start text-primary underline">Availability and pick-up</TaskLink>
    </div>
  )
}

export function Book() {
  const id = useMe().data?.learner?.id
  const { draft, schedule, kind, price, remaining, notice } = useBooking()
  const [booked, setBooked] = useState<string | null>(null)
  return (
    <div className="grid gap-4">
      <PageHeader back={<BackLink to="/learner/lessons" label="Schedule" />} title="Find a lesson"
        context={kind === 'extra' ? `Extra lesson · ${money(price!)} including GST` : kind === 'course' ? `Included in your course · ${remaining} left to schedule` : undefined} />
      {booked ? <><Outcome title="Lesson confirmed"><p>{booked}</p></Outcome>
        <div className="flex flex-wrap gap-2"><Button asChild><Link to="/learner/lessons">See schedule</Link></Button>
          {kind && <Button variant="outline" onClick={() => setBooked(null)}>Find another</Button>}</div></>
        : kind && id && schedule.data ? <BookLesson key={kind} learnerId={id} today={schedule.data.today} kind={kind} price={price} onBooked={setBooked} />
        : kind === null ? <p>{notice ?? (remaining === 0 ? 'No more included lessons to book.' : 'Office can help you set up a course.')}</p>
        : <><Loaded query={schedule} what="your schedule">{() => null}</Loaded><Loaded query={draft} what="your course">{() => null}</Loaded></>}
    </div>
  )
}

export function DraftReview() {
  const id = useMe().data?.learner?.id
  return <div className="grid gap-4">
    <PageHeader back={<BackLink to="/learner/lessons" label="Schedule" />} title="Review draft" />
    {id && <DraftedSchedule learnerId={id} />}
  </div>
}
