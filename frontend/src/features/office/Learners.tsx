import { Tracks } from '../Tracks'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router'
import { plainDate } from '@/features/learner/licenceDates'
import { LicenceLoadError } from '@/features/learner/LicenceDatesCard'
import { api, unwrap } from '@/shared/api/client'
import { Button } from '@/shared/ui/button'

const filters = { enquiries: 'Enquiries', waiting_for_licence: 'Waiting for licence', ready_for_test: 'Ready for test', owes_money: 'Owes money' }

export function Learners() {
  const [filter, setFilter] = useState<keyof typeof filters>()
  const queryClient = useQueryClient()
  const [selected, setSelected] = useState<string[]>([])
  const learners = useQuery({
    queryKey: ['learners', filter],
    queryFn: () => unwrap(api.GET('/api/learners', { params: { query: { filter } } })),
    refetchInterval: 15_000,
  })
  const expiring = learners.data?.filter((learner) => learner.licence_dates.expiry_warning)
  const draft = useMutation({
    mutationFn: (ids: string[]) => unwrap(api.POST('/api/drafts', { body: { learner_ids: ids } })),
    async onSuccess() {
      setSelected([])
      await queryClient.invalidateQueries({ queryKey: ['course-draft'] })
    },
  })

  return (
    <div className="mx-auto grid max-w-5xl gap-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold">Learners</h1>
        <Link className="inline-block py-2 font-medium text-primary underline" to="/office/learners/enquiries/new">
          New enquiry
        </Link>
      </div>
      <label>Show <select aria-label="Filter learners" className="h-11 rounded border bg-background px-3" value={filter ?? ''}
        onChange={event => {
          setSelected([])
          setFilter(event.target.value as keyof typeof filters || undefined)
        }}>
        <option value="">All learners and enquiries</option>
        {Object.entries(filters).map(([key, text]) => <option key={key} value={key}>{text}</option>)}
      </select></label>
      {learners.isPending && <p role="status">Loading learners…</p>}
      {learners.isError && <LicenceLoadError message={learners.error.message} retry={() => void learners.refetch()} />}
      {expiring && expiring.length > 0 && (
        <section className="rounded-lg border p-4" aria-labelledby="expiry-heading">
          <h2 id="expiry-heading" className="text-lg font-semibold">Licence expirations needing attention</h2>
          <ul className="mt-2 grid gap-2">
            {expiring.map(({ id, name, licence_dates: dates }) => (
              <li key={id}>
                <Link className="inline-block py-2 text-primary underline" to={`/office/learners/${id}`}>
                  {name} — {dates.expiry_warning === 'expired' ? 'expired' : 'expires'} {plainDate(dates.licence!.expires_on)}
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}
      {learners.data?.length === 0 && <p>No matching records.</p>}
      {draft.isError && <p role="alert">{draft.error.message}</p>}
      {draft.data && (
        <section className="grid gap-2 rounded-lg border p-4" aria-labelledby="draft-results">
          <h2 id="draft-results" className="font-semibold">Draft results</h2>
          <ul>
            {draft.data.map((result) => (
              <li key={result.learner.id}>
                <Link className="text-primary underline" to={`/office/learners/${result.learner.id}`}>
                  {result.learner.name}
                </Link>
                {' — '}{result.status === 'ready' ? `${result.lessons.length} drafted` : 'No draft waiting'}
                {result.still_to_schedule === null
                  ? ' · no active course'
                  : ` · ${result.still_to_schedule} still unscheduled`}
                {result.road_lesson_notice && ` · ${result.road_lesson_notice}`}
              </li>
            ))}
          </ul>
        </section>
      )}
      {learners.data && learners.data.length > 0 && (
        <section className="grid gap-3">
          <Button className="h-11 justify-self-start" disabled={!selected.length || draft.isPending}
            onClick={() => draft.mutate(selected)}>
            {draft.isPending ? 'Drafting…' : `Draft selected courses${selected.length ? ` (${selected.length})` : ''}`}
          </Button>
          <ul className="divide-y rounded-lg border">
            {learners.data.map((learner) => (
              <li key={learner.id} className="flex min-h-16 items-center gap-3 px-3">
                {learner.course && learner.licence_dates.road_lessons_bookable && (
                  <label className="grid size-11 shrink-0 place-items-center">
                    <input type="checkbox" aria-label={`Select ${learner.name} for drafting`}
                      checked={selected.includes(learner.id)} disabled={draft.isPending}
                      onChange={(event) => {
                        setSelected(event.target.checked
                          ? [...selected, learner.id] : selected.filter((id) => id !== learner.id))
                      }} />
                  </label>
                )}
                <Link to={`/office/learners/${learner.course ? '' : 'enquiries/'}${learner.id}`} className="flex min-h-16 flex-1 flex-wrap items-center justify-between gap-2 p-2 hover:bg-muted">
                  <span className="font-semibold text-primary">{learner.name}</span>
                  {learner.theory_ready && <span>Theory-Ready · online test</span>}
                  <span className="text-sm text-muted-foreground">{learner.phone}</span>
                  <span>{learner.course ?? 'Enquiry'}</span>
                  <Tracks tracks={learner.tracks} />
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  )
}
