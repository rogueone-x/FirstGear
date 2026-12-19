import { Link, Navigate, useLocation } from 'react-router'
import { BackLink, TaskLink } from '@/app/navigation'
import { labels, weakest } from '@/features/skillLevels'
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

/** The latest note, what to work on, and the rest of the skills on request. */
export function SkillSummary({ data: { skills, notes } }: { data: ProgressData }) {
  const focus = weakest(skills)
  return <>
    <Section id="focus-title" title="Work on next">
      {skills.length === 0 ? <p>Skills and notes appear here after the first rated lesson.</p>
        : focus.length === 0 ? <p>Every rated skill is Confident.</p>
        : <ul className="divide-y border-y">{focus.map((skill) => <li key={skill.id} className="flex justify-between gap-3 py-2"><span>{skill.name}</span><b>{labels[skill.rating!]}</b></li>)}</ul>}
      {notes[0] && <p><span className="block text-[.8125rem] text-muted-foreground">Latest note · {notes[0].instructor}, {shortDay(notes[0].starts_at)}</span>
        <span className="whitespace-pre-wrap">{notes[0].note}</span></p>}
    </Section>
    {skills.length > focus.length && <details><summary className="min-h-11 cursor-pointer py-2 font-semibold">All skills ({skills.length})</summary>
      <ul className="divide-y border-y">{skills.map((skill) => <li key={skill.id} className="flex justify-between gap-3 py-2"><span>{skill.name} <span className="text-muted-foreground">· {skill.vehicle_type}</span></span><b className="font-medium">{labels[skill.rating!]}</b></li>)}</ul></details>}
    {notes.length > 1 && <details><summary className="min-h-11 cursor-pointer py-2 font-semibold">Older notes ({notes.length - 1})</summary>
      <ul className="divide-y border-y">{notes.slice(1).map((note) => <li key={note.starts_at} className="py-2">
        <span className="block text-[.8125rem] text-muted-foreground">{note.instructor}, {shortDay(note.starts_at)}</span><span className="whitespace-pre-wrap">{note.note}</span></li>)}</ul></details>}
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
      <SkillSummary data={data} />
      {data.test_ready && <p>Driving test readiness: <b>{data.test_ready.confirmed_by ? `confirmed by ${data.test_ready.confirmed_by}` : 'not confirmed yet'}</b>. <Link className="underline" to="/learner/course/test">Test details</Link></p>}
      <Rows>
        {licence.data?.has_licence_track !== false && <li><TaskLink back="Progress" id="practise" to="/learner/progress/practice" className={rowLink}>Practise for Learner’s Licence test<RowArrow /></TaskLink></li>}
        {data.sharing && <li><TaskLink back="Progress" id="share" to="/learner/progress/share" className={rowLink}>Share progress{data.sharing.url && ' · link is on'}<RowArrow /></TaskLink></li>}
      </Rows>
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
