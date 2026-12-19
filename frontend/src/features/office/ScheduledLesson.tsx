import { useState } from 'react'
import { Link, useParams } from 'react-router'
import { BackLink, useQueryState } from '@/app/navigation'
import { kindText, statusText } from '@/features/learner/LessonDetails'
import { lessonTime } from '@/features/learner/lessonTime'
import { CancelByHand, MoveByHand } from '@/features/office/ChangeLesson'
import { useDay, type DayLesson } from '@/features/office/queries'
import { clockTime, isDate, longDay, noon, timeRange } from '@/shared/format'
import { Button } from '@/shared/ui/button'
import { CallLink, Facts, Loaded, Outcome, PageHeader } from '@/shared/ui/page'

type Done = { title: string; name: string; learnerId: string; phone?: string }

/** One lesson on one day. Its date is in the address, because that is the day it is read from. */
export function ScheduledLesson() {
  const { lessonId = '' } = useParams()
  const [params] = useQueryState()
  const asked = params.get('date')
  const date = isDate(asked) ? asked : ''
  const day = useDay(date, date !== '')
  const [doing, setDoing] = useState<'move' | 'cancel' | null>(null)
  const [done, setDone] = useState<Done | null>(null)
  const lesson = day.data?.lessons.find((row) => row.id === lessonId)
  const schedule = `/office?view=schedule${date && `&date=${date}`}`
  const back = <BackLink to={schedule} label="Schedule" />
  const finish = (row: DayLesson, what: string, phone?: string) => {
    setDoing(null)
    setDone({ title: what, name: row.learner.name, learnerId: row.learner.id, phone })
  }

  if (!lesson) {
    return <div className="mx-auto grid max-w-4xl gap-4">
      <PageHeader back={back} title={done ? `${done.name}’s lesson` : 'Scheduled lesson'} />
      {done ? <Told done={done} />
        : date === '' ? <p>This link has no date, so we can’t tell which day to look at. <Link className="underline" to={schedule}>Open the schedule</Link></p>
        : <Loaded query={day} what="the lesson">{() => <>
          <p>This lesson is no longer on {longDay(noon(date))}. It may have moved or been cancelled.</p>
          <Button asChild variant="outline" className="justify-self-start"><Link to={schedule}>Open that day</Link></Button>
        </>}</Loaded>}
    </div>
  }
  const { now } = day.data!
  const isTest = lesson.kind === 'test'
  const started = new Date(lesson.starts_at) <= new Date(now)
  const canChange = ['drafted', 'confirmed'].includes(lesson.status) && !started
  return (
    <div className="mx-auto grid max-w-5xl gap-5">
      <PageHeader back={back} title={lesson.learner.name}
        context={`${kindText(lesson.kind)} · ${longDay(lesson.starts_at)}, ${timeRange(lesson.starts_at, lesson.ends_at)}`} />
      <div className="grid items-start gap-6 lg:grid-cols-[20rem_minmax(0,1fr)]">
        <div className="grid gap-3">
          <Facts facts={[
            ['Status', statusText(lesson.status)], ['Instructor', lesson.instructor.name], ['Vehicle', lesson.vehicle.name],
            ['Pick-up', lesson.pickup_address ? `${lesson.pickup_address}${lesson.pickup_starts_at ? `, setting off at ${clockTime(lesson.pickup_starts_at)}` : ''}` : 'Not arranged'],
            ['Note', lesson.note || null],
          ]} />
          <Link className="text-primary underline" to={`/office/learners/${lesson.learner.id}`}>Open {lesson.learner.name}’s record</Link>
        </div>
        <div className="grid gap-4">
          {done && <Told done={done} />}
          {doing === 'move' && <MoveByHand lesson={lesson} now={now} onClose={() => setDoing(null)}
            onMoved={(option, phone) => finish(lesson, `${isTest ? 'Test car' : 'Lesson'} moved to ${lessonTime(option.starts_at, option.ends_at)} with ${option.instructor.name} in ${option.vehicle.name}`, phone)} />}
          {doing === 'cancel' && <CancelByHand lesson={lesson} onClose={() => setDoing(null)}
            onCancelled={(phone) => finish(lesson, isTest ? 'Car reservation cancelled. The RTO appointment still stands' : 'Lesson cancelled', phone)} />}
          {doing === null && (canChange
            ? <div className="flex flex-wrap gap-2">
              <Button onClick={() => { setDone(null); setDoing('move') }}>{isTest ? 'Change vehicle or instructor' : 'Move lesson'}</Button>
              <Button variant="outline" onClick={() => { setDone(null); setDoing('cancel') }}>{isTest ? 'Cancel car reservation' : 'Cancel lesson'}</Button>
            </div>
            : !done && <p>{started ? 'This has started or is over, so it can’t be moved or cancelled.' : 'Nothing more can be changed here.'}</p>)}
        </div>
      </div>
    </div>
  )
}

function Told({ done: { title, name, phone, learnerId } }: { done: Done }) {
  return <>
    <Outcome title={title} tone={phone ? 'warning' : 'success'}>
      <p>{phone ? `The email to ${name} could not be sent. Office to call.` : `In-app notice created and email sent to ${name}.`}</p>
      {phone && <CallLink name={name} phone={phone} primary />}
    </Outcome>
    <Link className="justify-self-start text-primary underline" to={`/office/learners/${learnerId}/schedule`}>See {name}’s schedule</Link>
  </>
}
