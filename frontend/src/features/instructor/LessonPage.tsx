import { Car, ClipboardCheck, MessageSquareText, UserX } from 'lucide-react'
import { useState } from 'react'
import { Link, useParams } from 'react-router'
import { BackLink, oneOf, UnsavedChanges, useQueryState } from '@/app/navigation'
import { hasStarted, isOver, useToday, type Lesson } from '@/features/instructor/queries'
import { LessonStatus, Marks, Meet, RecordActions, ReportBreakdown } from '@/features/instructor/Teaching'
import { labels, weakest, type Rating } from '@/features/skillLevels'
import { TestReady } from '@/features/TestReady'
import { api, unwrap } from '@/shared/api/client'
import { clockTime, count, timeRange } from '@/shared/format'
import { Button } from '@/shared/ui/button'
import { Label } from '@/shared/ui/label'
import { NativeSelect } from '@/shared/ui/native-select'
import { Loaded, Notice, Outcome, PageHeader, Refusal, Tag, useChange } from '@/shared/ui/page'
import { Textarea } from '@/shared/ui/textarea'

const levels = Object.keys(labels) as Rating[]

/** Only a skill that gets a level is recorded. The suggested ones are a reminder, not an answer. */
function Complete({ lesson, onDone, onClose }: { lesson: Lesson; onDone: (text: string) => void; onClose: () => void }) {
  const [shown, setShown] = useState(() => weakest(lesson.skills).map((skill) => skill.id))
  const [ratings, setRatings] = useState<Partial<Record<string, Rating>>>({})
  const [note, setNote] = useState('')
  const rows = Object.entries(ratings).flatMap(([skill_id, rating]) => rating ? [{ skill_id, rating }] : [])
  const save = useChange(() => unwrap(api.POST('/api/lessons/{lesson_id}/complete', {
    params: { path: { lesson_id: lesson.id } }, body: { ratings: rows, note },
  })), { onSuccess: () => onDone(`Lesson with ${lesson.learner.name} completed${rows.length ? `, ${count(rows.length, 'skill')} rated` : ', with no ratings'}`) })
  const others = lesson.skills.filter((skill) => !shown.includes(skill.id))
  return <form className="grid gap-4" onSubmit={(event) => { event.preventDefault(); if (!save.isPending) save.mutate() }}>
    <UnsavedChanges when={(rows.length > 0 || note !== '') && !save.isPending && !save.isSuccess} />
    <div className="grid gap-1">
      <h2 className="flex items-center gap-2"><ClipboardCheck aria-hidden className="size-5 shrink-0 text-muted-foreground" />Complete lesson</h2>
      <p>Rate only what you taught.</p>
    </div>
    {shown.length > 0 && <div className="divide-y rounded-lg border bg-card px-3">{shown.map((id) => {
      const skill = lesson.skills.find((row) => row.id === id)!
      return <div key={id} role="group" aria-labelledby={`skill-${id}`} className="grid gap-2 py-3">
        <span id={`skill-${id}`} className="font-medium">{skill.name}{skill.rating && <span className="font-normal text-muted-foreground"> · last: {labels[skill.rating].toLowerCase()}</span>}</span>
        <div className="grid grid-cols-3 gap-1">{levels.map((level) => <Button key={level} type="button" aria-pressed={ratings[id] === level}
          variant={ratings[id] === level ? 'default' : 'outline'} className="px-1"
          onClick={() => setRatings({ ...ratings, [id]: ratings[id] === level ? undefined : level })}>{labels[level]}</Button>)}</div>
      </div>
    })}</div>}
    {others.length > 0 && <div className="grid gap-1"><Label htmlFor="other-skill">Add another skill</Label>
      <NativeSelect id="other-skill" value="" onChange={(event) => setShown([...shown, event.target.value])}>
        <option value="" disabled>Choose a skill</option>{others.map((skill) => <option key={skill.id} value={skill.id}>{skill.name}</option>)}
      </NativeSelect></div>}
    <div className="grid gap-1"><Label htmlFor="lesson-note"><MessageSquareText aria-hidden className="size-4 shrink-0 text-muted-foreground" />Note for {lesson.learner.name} (optional)</Label>
      <Textarea id="lesson-note" rows={2} maxLength={10000} value={note} aria-describedby="lesson-note-help" onChange={(event) => setNote(event.target.value)} />
      <p id="lesson-note-help" className="text-[.8125rem] text-muted-foreground">{lesson.learner.name}, Office and other instructors can read it.</p></div>
    <Refusal error={save.error} />
    <div className="flex flex-wrap gap-2">
      <Button type="submit" disabled={save.isPending}>{save.isPending ? 'Saving…' : rows.length ? 'Save ratings and complete' : 'Complete without ratings'}</Button>
      <Button type="button" variant="outline" disabled={save.isPending} onClick={onClose}>Not yet</Button>
    </div>
  </form>
}

function NoShow({ lesson, onDone, onClose }: { lesson: Lesson; onDone: (text: string) => void; onClose: () => void }) {
  const usesOne = lesson.kind === 'course'
  const mark = useChange(() => unwrap(api.POST('/api/lessons/{lesson_id}/no-show', { params: { path: { lesson_id: lesson.id } } })), {
    onSuccess: (result) => onDone(`No-show recorded for ${lesson.learner.name}. ${result.uses_lesson ? 'It used one included lesson.' : 'No included lesson was used.'}`),
  })
  return <Notice tone="warning">
    <h2 className="flex items-start gap-2"><UserX aria-hidden className="mt-0.5 size-5 shrink-0" />Mark {lesson.learner.name} as a no-show?</h2>
    <p>{usesOne ? 'This uses one of their included lessons.' : 'This doesn’t use an included lesson.'} You can’t undo it here. If they may still come, call them first.</p>
    <Refusal error={mark.error} />
    <div className="flex flex-wrap gap-2">
      <Button disabled={mark.isPending} onClick={() => mark.mutate()}>{mark.isPending ? 'Saving…' : 'Mark no-show'}</Button>
      <Button variant="outline" disabled={mark.isPending} onClick={onClose}>Go back</Button>
    </div>
  </Notice>
}

export function LessonPage() {
  const { lessonId = '' } = useParams()
  const today = useToday()
  const [params, update] = useQueryState()
  const task = oneOf(params.get('task'), ['complete', 'no-show', 'breakdown', 'readiness'], '')
  const [done, setDone] = useState<string | null>(null)
  const lesson = today.data?.lessons.find((row) => row.id === lessonId)
  const back = <BackLink to="/instructor" label="Today" />
  const next = today.data?.lessons.find((row) => row.status === 'confirmed' && row.id !== lessonId && !isOver(row, today.data.now))
  const finish = (text: string) => { setDone(text); update({ task: null }) }
  const close = () => update({ task: null })

  if (!lesson) return <div className="grid gap-4"><PageHeader back={back} title="Lesson" />
    <Loaded query={today} what="this lesson">{() => <>
      <p>This lesson isn’t on your list today. Office may have moved it to another instructor or time.</p>
      <Button asChild className="justify-self-start"><Link to="/instructor">Go to Today</Link></Button>
    </>}</Loaded></div>

  const started = hasStarted(lesson, today.data!.now)
  const canRecord = lesson.status === 'confirmed' && started
  return <div className="grid gap-4">
    <PageHeader back={back} title={lesson.learner.name} context={timeRange(lesson.starts_at, lesson.ends_at)} />
    {done && <Outcome title={done}>{next ? <Link className="underline" to={`/instructor/lessons/${next.id}`}>Next: {clockTime(next.starts_at)}, {next.learner.name}</Link>
      : <Link className="underline" to="/instructor">Back to Today</Link>}</Outcome>}
    <div className="flex flex-wrap items-center gap-x-3 gap-y-2 rounded-lg border bg-card p-3">
      <span className="flex items-center gap-2 border-r pr-3">
        <Car aria-hidden className="size-4 shrink-0 text-muted-foreground" />{lesson.vehicle.name}
      </span>
      <Tag><LessonStatus lesson={lesson} /></Tag>
      <Marks lesson={lesson} />
    </div>
    {task === 'complete' && canRecord ? <Complete key={lesson.id} lesson={lesson} onDone={finish} onClose={close} />
      : task === 'no-show' && canRecord ? <NoShow lesson={lesson} onDone={finish} onClose={close} />
      : <>
        <div className="grid gap-3 rounded-lg border bg-card p-3">
          <Meet lesson={lesson} />
          <div className="flex flex-wrap items-center gap-2 border-t pt-3">
            <RecordActions lesson={lesson} started={started} back={lesson.learner.name} />
            <ReportBreakdown key={lesson.vehicle.id} vehicle={lesson.vehicle} startOpen={task === 'breakdown'} />
          </div>
        </div>
        {lesson.status !== 'no_show' && lesson.kind !== 'trial' && <TestReady id={lesson.learner.id} />}
      </>}
  </div>
}
