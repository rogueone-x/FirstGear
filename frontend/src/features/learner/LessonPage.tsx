import { useState } from 'react'
import { Link, useParams } from 'react-router'
import { BackLink, oneOf, TaskLink, useQueryState } from '@/app/navigation'
import { useDraft } from '@/features/learner/courseDraft'
import { ChangeFacts, lessonStatus, pickup } from '@/features/learner/LessonCard'
import { kindText } from '@/features/learner/LessonDetails'
import { MoveLesson } from '@/features/learner/MoveLesson'
import { useHome, useSchedule, type Lesson } from '@/features/learner/queries'
import { api, unwrap } from '@/shared/api/client'
import { longDay, timeRange } from '@/shared/format'
import { Button } from '@/shared/ui/button'
import { Facts, Loaded, Notice, Outcome, PageHeader, Refusal, useChange } from '@/shared/ui/page'
import { useMe } from '@/shared/useMe'

/** What cancelling costs, exactly as the server works it out for this lesson now. */
function consequence(lesson: Lesson) {
  if (lesson.kind === 'extra') return lesson.cancel_keeps_charge ? 'The charge for this extra lesson stays on your bill.' : 'The charge for this extra lesson is removed from your bill.'
  return lesson.cancel_uses_lesson ? 'This still uses one of your lessons.' : 'No lesson is used. You can book it again.'
}

export function LessonPage() {
  const { lessonId = '' } = useParams()
  const id = useMe().data?.learner?.id
  const [schedule, draft, home] = [useSchedule(id), useDraft(id), useHome()]
  const [params, update] = useQueryState()
  const task = oneOf(params.get('task'), ['move', 'cancel'], '' as 'move' | 'cancel' | '')
  const [done, setDone] = useState<string | null>(null)
  const lesson = [...schedule.data?.upcoming ?? [], ...schedule.data?.past ?? [],
    ...(draft.data?.status === 'ready' ? draft.data.lessons : [])].find((row) => row.id === lessonId)
  const banner = home.data?.banners.find((row) => row.lesson_id === lessonId)
  const seen = useChange((messageId: string) => unwrap(api.POST('/api/messages/{message_id}/seen', { params: { path: { message_id: messageId } } })))
  const cancel = useChange((row: Lesson) => unwrap(api.POST('/api/lessons/{lesson_id}/cancel', {
    params: { path: { lesson_id: row.id } },
    body: { expected_uses_lesson: row.cancel_uses_lesson, expected_keeps_charge: row.cancel_keeps_charge },
  })), {
    onSuccess(result, row) {
      setDone(`Lesson cancelled. ${row.kind === 'extra' ? consequence(row) : result.uses_lesson ? 'This used one lesson.' : 'No lesson was used.'}`)
      update({ task: null })
    },
  })
  const back = <BackLink to="/learner/lessons" label="Schedule" />

  if (!lesson) return <div className="grid gap-4">
    <PageHeader back={back} title="Lesson" />
    {done && <Outcome title={done} />}
    <Loaded query={schedule} what="your schedule">{() => !done && !draft.isPending && <p>This lesson isn’t available. It may have lapsed or been removed.</p>}</Loaded>
    <Button asChild variant="outline" className="justify-self-start"><Link to="/learner/lessons">Open Schedule</Link></Button>
  </div>

  const changed = lesson.changed_by_school && lesson.changed_from
  const canAct = lesson.can_move || lesson.can_cancel
  return (
    <div className="grid gap-4">
      <PageHeader back={back} title={kindText(lesson.kind)} context={`${longDay(lesson.starts_at)}, ${timeRange(lesson.starts_at, lesson.ends_at)}`} />
      {done && <Outcome title={done} />}
      {changed && <Notice tone="warning">
        <h2>The school changed this</h2>
        <ChangeFacts lesson={lesson} />
        {canAct && <p>You can {lesson.can_move && lesson.can_cancel ? 'move or cancel' : lesson.can_move ? 'move' : 'cancel'} it free of charge.</p>}
        {banner && <>
          <Button variant="outline" className="justify-self-start" disabled={seen.isPending} onClick={() => seen.mutate(banner.id)}>Mark change as seen</Button>
          <Refusal error={seen.error} />
        </>}
      </Notice>}
      {!changed && banner && <Notice>
        <p className="whitespace-pre-line">{banner.text}</p>
        <Link className="justify-self-start underline" to="/learner/lessons">See scheduled lessons</Link>
        <Button variant="outline" className="justify-self-start" disabled={seen.isPending} onClick={() => seen.mutate(banner.id)}>Mark as seen</Button>
      </Notice>}
      <div className="grid items-start gap-5 sm:grid-cols-[minmax(0,1fr)_minmax(0,1.3fr)]">
        <Facts className="sm:grid-cols-1" facts={[['Status', lessonStatus(lesson)], ['Instructor', lesson.instructor.name], ['Vehicle', lesson.vehicle.name], ['Pick-up', pickup(lesson)]]} />
        <div className="grid gap-3">
          {task === 'move' && lesson.can_move && <MoveLesson lessonId={lesson.id} onClose={() => update({ task: null })}
            onMoved={() => { setDone('Lesson moved. No lesson was used.'); update({ task: null }) }} />}
          {task === 'cancel' && lesson.can_cancel && <Notice tone="warning">
            <h2>Cancel this lesson?</h2>
            <p>{consequence(lesson)}</p>
            <Refusal error={cancel.error} />
            {cancel.isError && <p>Check what cancelling means now, then confirm again.</p>}
            <div className="flex flex-wrap gap-2">
              <Button variant="destructive" disabled={cancel.isPending || schedule.isFetching} onClick={() => cancel.mutate(lesson)}>{cancel.isPending ? 'Cancelling…' : 'Cancel lesson'}</Button>
              <Button variant="outline" disabled={cancel.isPending} onClick={() => { cancel.reset(); update({ task: null }) }}>Keep lesson</Button>
            </div>
          </Notice>}
          {!task && (canAct ? <div className="flex flex-wrap gap-2">
            {lesson.can_move && <Button onClick={() => { setDone(null); update({ task: 'move' }) }}>Move lesson</Button>}
            {lesson.can_cancel && <Button variant="outline" onClick={() => { setDone(null); update({ task: 'cancel' }) }}>Cancel lesson</Button>}
          </div> : lesson.kind === 'test' ? <p>The RTO sets the test time. Contact Office about changes. <TaskLink back="this event" id="test-details" className="underline" to="/learner/course/test">Test details</TaskLink></p>
            : ['confirmed', 'drafted'].includes(lesson.status) && <p>This can’t be changed here any more. Contact Office.</p>)}
          {!task && !lesson.can_move && lesson.can_cancel && <p className="text-[.8125rem] text-muted-foreground">You can only move a lesson up to 3 hours before it starts.</p>}
        </div>
      </div>
    </div>
  )
}
