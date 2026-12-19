import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useProgress } from './useProgress'
import { Practice } from './Practice'
import { StepTarget } from './StepTarget'
import { Sharing } from '../share/Sharing'
import { TestReady } from '../TestReady'
import type { components } from '@/shared/api/schema'
import { labels } from '@/features/skillLevels'
import { api, unwrap } from '@/shared/api/client'
import { Button } from '@/shared/ui/button'
import { useMe } from '@/shared/useMe'

const date = new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium', timeZone: 'Asia/Kolkata' })

export function Checklist({ items, editable = false }: {
  items: components['schemas']['Progress']['checklist']; editable?: boolean
}) {
  const cache = useQueryClient()
  const save = useMutation({
    mutationFn: ({ id, done }: { id: string; done: number }) => unwrap(api.PUT('/api/checklist/{item_id}', {
      params: { path: { item_id: id } }, body: { done },
    })),
    onSuccess: () => cache.invalidateQueries({ queryKey: ['progress'] }),
  })
  if (!items.length) return null
  return <section className="grid gap-2 rounded-lg border p-4">
    <h2 className="font-semibold">Course checklist</h2>
    {items.map(({ id, kind, done, total }) => <div key={id} className="flex items-center gap-2">
      <span className="mr-auto first-letter:uppercase">{kind.replace('_', ' ')} {done} of {total}</span>
      {editable && [-1, 1].map(delta => <Button key={delta} variant="outline" className="size-11"
        aria-label={`${delta > 0 ? 'Add' : 'Undo'} ${kind.replace('_', ' ')}`}
        disabled={save.isPending || done + delta < 0 || done + delta > total}
        onClick={() => save.mutate({ id, done: done + delta })}>{delta > 0 ? '+' : '−'}</Button>)}
    </div>)}
    {save.isError && <p role="alert">{save.error.message}</p>}
  </section>
}

export function Progress() {
  const id = useMe().data?.learner?.id
  const progress = useProgress(id)
  return (
    <div className="grid gap-4">
      <h1 className="text-2xl font-semibold">Progress</h1>
      {progress.isPending && <p role="status">Loading your progress…</p>}
      {progress.isError && <div role="alert">
        <p>Could not load progress. {progress.error.message}</p>
        <Button variant="outline" className="min-h-11" onClick={() => void progress.refetch()}>Try again</Button>
      </div>}
      {progress.data && <>
        <Checklist items={progress.data.checklist} />
        {id && <TestReady id={id} />}
        <StepTarget id="practice"><Practice /></StepTarget>
        {progress.data.sharing && <Sharing data={progress.data.sharing} />}
        <section>
          <h2 className="mb-2 font-semibold">Skill ratings</h2>
          {!progress.data.skills.length && <p>Your skills will appear here after your first rating.</p>}
          <ul className="divide-y">
            {progress.data.skills.map(skill => (
              <li key={skill.id} className="flex items-center justify-between gap-2 py-3">
                <span>{skill.name}<small className="block capitalize text-muted-foreground">{skill.vehicle_type}</small></span>
                <span className="shrink-0 rounded-lg bg-muted px-2 py-1 text-sm font-medium">{labels[skill.rating!]}</span>
              </li>
            ))}
          </ul>
        </section>
        <section>
          <h2 className="mb-2 font-semibold">Instructor notes</h2>
          {!progress.data.notes.length && <p>No notes yet.</p>}
          <ul className="grid gap-2">
            {progress.data.notes.map(row => <li key={row.starts_at} className="rounded-lg border p-3">
              <p className="text-sm text-muted-foreground">{row.instructor} · {date.format(new Date(row.starts_at))}</p>
              <p className="mt-1 whitespace-pre-wrap wrap-anywhere">{row.note}</p>
            </li>)}
          </ul>
        </section>
      </>}
    </div>
  )
}
