import { useQuery } from '@tanstack/react-query'
import { labels } from '@/features/skillLevels'
import { api, unwrap } from '@/shared/api/client'
import { Button } from '@/shared/ui/button'
import { useMe } from '@/shared/useMe'

const date = new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium', timeZone: 'Asia/Kolkata' })

export function Progress() {
  const id = useMe().data?.learner?.id
  const progress = useQuery({
    queryKey: ['progress', id],
    enabled: !!id,
    queryFn: ({ signal }) => unwrap(api.GET('/api/learners/{learner_id}/progress', {
      params: { path: { learner_id: id! } }, signal,
    })),
    refetchInterval: 15_000,
  })
  return (
    <div className="grid gap-4">
      <h1 className="text-2xl font-semibold">Progress</h1>
      {progress.isPending && <p role="status">Loading your progress…</p>}
      {progress.isError && <div role="alert">
        <p>Could not load progress. {progress.error.message}</p>
        <Button variant="outline" className="min-h-11" onClick={() => void progress.refetch()}>Try again</Button>
      </div>}
      {progress.data && <>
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
