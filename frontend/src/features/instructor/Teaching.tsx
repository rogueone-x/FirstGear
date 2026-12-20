import { Car, Check, ClipboardCheck, ListChecks, MapPin, MessageSquareText, TriangleAlert, UserX } from 'lucide-react'
import { useState } from 'react'
import { useNavigate } from 'react-router'
import { TaskLink } from '@/app/navigation'
import { kindText, statusText } from '@/features/learner/LessonDetails'
import type { Lesson } from '@/features/instructor/queries'
import { labels, weakest } from '@/features/skillLevels'
import { api, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { clockTime } from '@/shared/format'
import { Button } from '@/shared/ui/button'
import { CallLink, Notice, Outcome, Refusal, Tag, useChange } from '@/shared/ui/page'

export function When({ lesson }: { lesson: Lesson }) {
  return <div className="grid grid-cols-[auto_minmax(0,1fr)] items-start gap-3">
    <div className="grid gap-0.5 tabular-nums">
      <time dateTime={lesson.starts_at} className="text-xl font-semibold">{clockTime(lesson.starts_at)}</time>
      <p className="text-[.8125rem] text-muted-foreground">Ends {clockTime(lesson.ends_at)}</p>
    </div>
    <div className="grid gap-1 border-l pl-3">
      <h3 className="text-[1.0625rem]">{lesson.learner.name}</h3>
      <Tag><LessonStatus lesson={lesson} /></Tag>
    </div>
  </div>
}

export function LessonStatus({ lesson, unrecorded }: { lesson: Lesson; unrecorded?: boolean }) {
  return <span className="inline-flex items-center gap-1.5">
    {lesson.status === 'confirmed' && !unrecorded && <Check aria-hidden className="size-3.5 shrink-0" />}
    {unrecorded ? 'Not recorded yet' : statusText(lesson.status)}
  </span>
}

export function Marks({ lesson }: { lesson: Lesson }) {
  if (!lesson.changed_by_school && !lesson.new_to_you && lesson.kind === 'course') return null
  return <div className="flex flex-wrap gap-1.5">
    {lesson.kind !== 'course' && <Tag>{kindText(lesson.kind)}</Tag>}
    {lesson.changed_by_school && <Tag tone="warning">Changed by Office</Tag>}
    {lesson.new_to_you && <Tag>New to you</Tag>}
  </div>
}

/** Who to meet, where, and what to work on. */
export function Meet({ lesson, showVehicle = false }: { lesson: Lesson; showVehicle?: boolean }) {
  const focus = weakest(lesson.skills)
  const facts = [
    { label: 'Pick-up', icon: MapPin, text: lesson.pickup_address || 'Not arranged. Meet at the school' },
    { label: 'Vehicle', icon: Car, text: showVehicle ? lesson.vehicle.name : null },
    { label: 'Last note', icon: MessageSquareText, text: lesson.last_note },
    { label: 'Focus', icon: ListChecks, text: focus.map((skill) => `${skill.name} · ${labels[skill.rating!].toLowerCase()}`).join(', ') },
  ]
  return <>
    <dl className="grid grid-cols-[auto_minmax(0,1fr)] gap-x-3 gap-y-2">
      {facts.map(({ label, icon: Icon, text }) => text && <div key={label} className="col-span-2 grid grid-cols-subgrid">
        <dt className="flex items-start gap-2 text-[.8125rem] text-muted-foreground">
          <Icon aria-hidden className="mt-0.5 size-4 shrink-0" />{label}
        </dt>
        <dd className="whitespace-pre-wrap">{text}</dd>
      </div>)}
    </dl>
    <div><CallLink name={lesson.learner.name} phone={lesson.phone} /></div>
  </>
}

/** Reports this lesson's own vehicle, after naming what that does. */
export function ReportBreakdown({ vehicle, startOpen = false }: { vehicle: components['schemas']['Ref']; startOpen?: boolean }) {
  const [open, setOpen] = useState(startOpen)
  const navigate = useNavigate()
  const report = useChange(() => unwrap(api.POST('/api/vehicles/{vehicle_id}/breakdown', { params: { path: { vehicle_id: vehicle.id } } })), {
    onSuccess(result) {
      // Only the person who reported it can follow it. Anyone else just learns that Office knows.
      if (result.reported_by_you) void navigate(`/instructor/incidents/${result.recovery_plan_id}`, { state: { back: 'Today' } })
    },
  })
  if (report.data && !report.data.reported_by_you) {
    return <Outcome title={`${vehicle.name} was already reported`}><p>It is out of service and Office is dealing with it. Check Today for changes to your lessons.</p></Outcome>
  }
  if (!open) return <Button variant="outline" onClick={() => setOpen(true)}><TriangleAlert aria-hidden />Report breakdown</Button>
  return <Notice tone="urgent" className="w-full" aria-label={`Report ${vehicle.name}`}>
    <p><b>Report {vehicle.name}?</b> It goes out of service until Office returns it. Office then decides what happens to its lessons.</p>
    <Refusal error={report.error} />
    <div className="flex flex-wrap gap-2">
      <Button variant="destructive" disabled={report.isPending} onClick={() => report.mutate()}>{report.isPending ? 'Reporting…' : `Report ${vehicle.name}`}</Button>
      <Button variant="outline" disabled={report.isPending} onClick={() => setOpen(false)}>Cancel</Button>
    </div>
  </Notice>
}

/** Finishing or a no-show, which only open the task. Neither records anything by itself. */
export function RecordActions({ lesson, started, back }: { lesson: Lesson; started: boolean; back: string }) {
  if (lesson.status !== 'confirmed') return null
  if (!started) return <p className="text-[.8125rem] text-muted-foreground">You can record this lesson once it starts at {clockTime(lesson.starts_at)}.</p>
  return <>
    <Button asChild><TaskLink back={back} id={`complete-${lesson.id}`} to={`/instructor/lessons/${lesson.id}?task=complete`}><ClipboardCheck aria-hidden />Complete lesson</TaskLink></Button>
    <Button asChild variant="outline"><TaskLink back={back} id={`no-show-${lesson.id}`} to={`/instructor/lessons/${lesson.id}?task=no-show`}><UserX aria-hidden />Mark no-show</TaskLink></Button>
  </>
}
