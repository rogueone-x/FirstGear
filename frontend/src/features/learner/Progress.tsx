import { BookOpenCheck, Check, ChevronRight, MessageSquareText, Share2 } from 'lucide-react'
import { cn } from 'cn'
import { Link, Navigate, useLocation } from 'react-router'
import { BackLink, TaskLink } from '@/app/navigation'
import { labels, weakest, type Skill } from '@/features/skillLevels'
import { useLicenceDates } from '@/features/learner/licenceDates'
import { Sharing } from '@/features/share/Sharing'
import { api, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { shortDay } from '@/shared/format'
import { Button } from '@/shared/ui/button'
import { Loaded, PageHeader, Refusal, RowArrow, rowLink, Rows, Section, useChange } from '@/shared/ui/page'
import { Progress as ProgressBar } from '@/shared/ui/progress'
import { useMe } from '@/shared/useMe'
import { useProgress } from './useProgress'

type ProgressData = components['schemas']['Progress']

export function Checklist({ items, editable = false }: {
  items: components['schemas']['Progress']['checklist']; editable?: boolean
}) {
  const save = useChange(({ id, done }: { id: string; done: number }) => unwrap(api.PUT('/api/checklist/{item_id}', {
    params: { path: { item_id: id } }, body: { done },
  })))
  if (!items.length) return null
  return <Section id="checklist-title" title="Course checklist">
    {items.map(({ id, kind, done, total }) => <div key={id} className="flex items-center gap-2">
      <div className="mr-auto grid flex-1 gap-2"><span className="first-letter:uppercase">{kind.replace('_', ' ')} {done} of {total}</span>
        <ProgressBar aria-label={kind.replace('_', ' ')} value={total ? done / total * 100 : 0} />
      </div>
      {editable && [-1, 1].map(delta => <Button key={delta} variant="outline" className="size-11"
        aria-label={`${delta > 0 ? 'Add' : 'Undo'} ${kind.replace('_', ' ')}`}
        disabled={save.isPending || done + delta < 0 || done + delta > total}
        onClick={() => save.mutate({ id, done: done + delta })}>{delta > 0 ? '+' : '−'}</Button>)}
    </div>)}
    <Refusal error={save.error} />
  </Section>
}

function SkillList({ skills, learner, showVehicle = false }: {
  skills: Skill[]
  learner: boolean
  showVehicle?: boolean
}) {
  return <ul className={cn('divide-y', learner && !showVehicle ? 'rounded-lg border bg-card px-3' : 'border-y')}>
    {skills.map((skill) => (
      <li key={skill.id} className={cn('flex justify-between gap-3 py-2', learner && 'items-start')}>
        <span>{skill.name}{showVehicle && <> <span className="text-muted-foreground">· {skill.vehicle_type}</span></>}</span>
        {skill.rating && <b className={cn(showVehicle && 'font-medium', learner && 'flex shrink-0 items-center gap-1.5 text-[.8125rem]')}>
          {learner && skill.rating === 'confident' && <Check aria-hidden className="size-3.5 shrink-0 text-muted-foreground" />}
          {labels[skill.rating]}
        </b>}
      </li>
    ))}
  </ul>
}

/** The latest note, what to work on, and the rest of the skills on request. */
export function SkillSummary({ data: { skills, notes }, learner = false }: { data: ProgressData; learner?: boolean }) {
  const focus = weakest(skills)
  const allSkills = skills.length > focus.length
  const olderNotes = notes.length > 1
  const detailsClass = cn('group', learner && 'rounded-lg border bg-card')
  const summaryClass = cn('min-h-11 cursor-pointer py-2 font-semibold', learner &&
    'flex list-none items-center gap-2 px-3 [&::-webkit-details-marker]:hidden')
  return <>
    <Section id="focus-title" title="Work on next">
      {skills.length === 0 ? <p>Skills and notes appear here after the first rated lesson.</p>
        : focus.length === 0 ? <p>Every rated skill is Confident.</p>
        : <SkillList skills={focus} learner={learner} />}
      {notes[0] && <p className={learner ? 'grid gap-1 rounded-lg border bg-card p-3' : undefined}>
        <span className={cn('block text-[.8125rem] text-muted-foreground', learner && 'flex items-center gap-2')}>
          {learner && <MessageSquareText aria-hidden className="size-4 shrink-0" />}
          <span>Latest note · {notes[0].instructor}, {shortDay(notes[0].starts_at)}</span>
        </span>
        <span className="whitespace-pre-wrap">{notes[0].note}</span></p>}
    </Section>
    {(allSkills || olderNotes) && <div className={learner ? 'grid gap-3' : 'contents'}>
      {allSkills && <details className={detailsClass}>
        <summary className={summaryClass}>
          All skills ({skills.length})
          {learner && <ChevronRight aria-hidden className="ml-auto size-4 shrink-0 text-muted-foreground group-open:rotate-90" />}
        </summary>
        <div className={learner ? 'px-3 pb-2' : undefined}><SkillList skills={skills} learner={learner} showVehicle /></div>
      </details>}
      {olderNotes && <details className={detailsClass}>
        <summary className={summaryClass}>
          Older notes ({notes.length - 1})
          {learner && <ChevronRight aria-hidden className="ml-auto size-4 shrink-0 text-muted-foreground group-open:rotate-90" />}
        </summary>
        <ul className={cn('divide-y border-y', learner && 'mx-3 mb-2')}>{notes.slice(1).map((note) => <li key={note.starts_at} className="py-2">
          <span className="block text-[.8125rem] text-muted-foreground">{note.instructor}, {shortDay(note.starts_at)}</span><span className="whitespace-pre-wrap">{note.note}</span></li>)}</ul>
      </details>}
    </div>}
  </>
}

export function Progress() {
  const { hash } = useLocation()
  const id = useMe().data?.learner?.id
  const [progress, licence] = [useProgress(id), useLicenceDates(id)]
  if (hash === '#practice') return <Navigate replace to="/learner/progress/practice" />
  return <div className="grid gap-5">
    <PageHeader title="Progress" />
    <Loaded query={progress} what="your progress">{(data) => <>
      <SkillSummary data={data} learner />
      {data.test_ready && <p>Driving test readiness: <b>{data.test_ready.confirmed_by ? `confirmed by ${data.test_ready.confirmed_by}` : 'not confirmed yet'}</b>. <Link className="underline" to="/learner/course/test">Test details</Link></p>}
      {(licence.data?.has_licence_track !== false || data.sharing) && <div className="rounded-lg border bg-card px-3 [&>ul]:border-y-0">
        <Rows>
          {licence.data?.has_licence_track !== false && <li><TaskLink back="Progress" id="practise" to="/learner/progress/practice" className={rowLink}>
            <BookOpenCheck aria-hidden className="size-5 shrink-0 text-muted-foreground" />
            <span className="min-w-0 flex-1">Practise for Learner’s Licence test</span><RowArrow />
          </TaskLink></li>}
          {data.sharing && <li><TaskLink back="Progress" id="share" to="/learner/progress/share" className={rowLink}>
            <Share2 aria-hidden className="size-5 shrink-0 text-muted-foreground" />
            <span className="min-w-0 flex-1">Share progress{data.sharing.url && <span className="text-muted-foreground"> · link is on</span>}</span><RowArrow />
          </TaskLink></li>}
        </Rows>
      </div>}
      <Checklist items={data.checklist} />
    </>}</Loaded>
  </div>
}

export function Share() {
  const progress = useProgress(useMe().data?.learner?.id)
  return <div className="grid gap-4">
    <PageHeader back={<BackLink to="/learner/progress" label="Progress" />} title="Share progress" />
    <Loaded query={progress} what="what would be shared">{(data) => data.sharing ? <Sharing data={data.sharing} /> : <p>Sharing starts once you join a course.</p>}</Loaded>
  </div>
}
