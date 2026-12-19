import { useState } from 'react'
import { useDraft } from '@/features/learner/courseDraft'
import { MoveLesson } from '@/features/learner/MoveLesson'
import type { Lesson } from '@/features/learner/queries'
import { api, ApiError, unwrap } from '@/shared/api/client'
import { addDays, count, dayAndTime, isoDay, noon, shortDay, timeRange } from '@/shared/format'
import { Button } from '@/shared/ui/button'
import { Loaded, Notice, Outcome, Refusal, useChange } from '@/shared/ui/page'

/** The Monday of a lesson's week. */
function weekOf(lesson: Lesson) {
  const day = isoDay(lesson.starts_at)
  return addDays(day, -((new Date(`${day}T00:00:00Z`).getUTCDay() + 6) % 7))
}

/** Lessons held for a learner, every time in view, and one action to accept them all. */
export function DraftedSchedule({ learnerId, office = false }: { learnerId: string; office?: boolean }) {
  const draft = useDraft(learnerId)
  const [selected, select] = useState<string | null>(null)
  const [notice, setNotice] = useState('')
  const [accepted, setAccepted] = useState<number | null>(null)
  const accept = useChange(({ id }: { id: string; held: number }) => unwrap(api.POST('/api/learners/{learner_id}/draft/accept', {
    params: { path: { learner_id: learnerId } }, body: { draft_id: id },
  })), { onSuccess: (_, { held }) => setAccepted(held) })

  return <Loaded query={draft} what="the draft">{({ id, status, expires_at: expiresAt, lessons, still_to_schedule: remaining }) => {
    const left = remaining ? `${remaining} still to schedule.` : 'All included lessons are placed.'
    const lapsed = status === 'lapsed' || (accept.error instanceof ApiError && accept.error.code === 'DRAFT_LAPSED')
    if (accepted !== null) return <Outcome title={`${count(accepted, 'lesson')} confirmed`}><p>{left}</p></Outcome>
    if (lapsed) return <Notice tone="warning"><p>{office ? 'The last draft lapsed before it was accepted. Draft the course again.' : 'These held lessons have lapsed, so they can’t be accepted. Contact Office about a new draft.'}</p></Notice>
    if (status !== 'ready' || !id || !expiresAt) return office ? null : <p>No lessons are being held for you.</p>
    const weeks = [...new Set(lessons.map(weekOf))]
    const editing = lessons.some((lesson) => lesson.id === selected)
    return <div className="grid gap-4">
      <div className="grid gap-2 rounded-lg border p-3">
        <p><b>{count(lessons.length, 'lesson')} held until {dayAndTime(expiresAt)} IST.</b> {left}</p>
        {lessons[0] && <p className="text-muted-foreground">First: {dayAndTime(lessons[0].starts_at)}. Accepting confirms all the times below together.</p>}
        <Button className="justify-self-start" disabled={accept.isPending || editing} onClick={() => accept.mutate({ id, held: lessons.length })}>
          {accept.isPending ? 'Confirming…' : `Accept ${count(lessons.length, 'lesson')}`}
        </Button>
        {editing && <p className="text-[.8125rem]">Finish changing the time below first.</p>}
        <Refusal error={accept.error} />
        <p role="status" className="empty:hidden">{notice}</p>
      </div>
      {weeks.map((week) => <section key={week} aria-label={`Week of ${shortDay(noon(week))}`}>
        <h2 className="pb-1">Week of {shortDay(noon(week))}</h2>
        <ul className="divide-y border-y">{lessons.filter((lesson) => weekOf(lesson) === week).map((lesson) => <li key={lesson.id} id={`held-${lesson.id}`} className="py-1">
          <div className="flex flex-wrap items-center justify-between gap-x-3">
            <span className="tabular-nums">{shortDay(lesson.starts_at)}, {timeRange(lesson.starts_at, lesson.ends_at)} <span className="text-muted-foreground">· {lesson.instructor.name} · {lesson.vehicle.name}</span></span>
            {lesson.can_move && selected !== lesson.id && <Button variant="ghost" disabled={accept.isPending || editing}
              onClick={() => { accept.reset(); setNotice(''); select(lesson.id) }}>Change time<span className="sr-only"> of {dayAndTime(lesson.starts_at)}</span></Button>}
          </div>
          {selected === lesson.id && <div className="py-2"><MoveLesson lessonId={lesson.id} onClose={() => select(null)}
            onMoved={() => { select(null); setNotice('Time changed. The hold still ends at the same time.') }} /></div>}
        </li>)}</ul>
      </section>)}
    </div>
  }}</Loaded>
}
