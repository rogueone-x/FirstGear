import { Card } from '@/shared/ui/card'
import { ErrorMessage, Loading } from '@/shared/ui/feedback'
import { Label } from '@/shared/ui/label'
import { NativeSelect } from '@/shared/ui/native-select'
import { Checkbox } from '@/shared/ui/checkbox'
import { Tracks } from '../Tracks'
import { UserPlus } from 'lucide-react'
import { Badge } from '@/shared/ui/badge'
import { Empty, EmptyDescription } from '@/shared/ui/empty'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/shared/ui/table'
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
        <h1>Learners</h1>
        <Button asChild>
          <Link to="/office/learners/enquiries/new"><UserPlus />New enquiry</Link>
        </Button>
      </div>
      <Label className="max-w-xs">Show <NativeSelect aria-label="Filter learners" value={filter ?? ''}
        onChange={event => {
          setSelected([])
          setFilter(event.target.value as keyof typeof filters || undefined)
        }}>
        <option value="">All learners and enquiries</option>
        {Object.entries(filters).map(([key, text]) => <option key={key} value={key}>{text}</option>)}
      </NativeSelect></Label>
      {learners.isPending && <Loading>Loading learners…</Loading>}
      {learners.isError && <LicenceLoadError message={learners.error.message} retry={() => void learners.refetch()} />}
      {expiring && expiring.length > 0 && (
        <Card asChild className="grid gap-3 p-4 sm:p-5"><section aria-labelledby="expiry-heading">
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
        </section></Card>
      )}
      {learners.data?.length === 0 && <Empty className="border bg-card p-6"><EmptyDescription>No matching records.</EmptyDescription></Empty>}
      {draft.isError && <ErrorMessage>{draft.error.message}</ErrorMessage>}
      {draft.data && (
        <Card asChild className="grid gap-3 p-4 sm:p-5"><section aria-labelledby="draft-results">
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
        </section></Card>
      )}
      {learners.data && learners.data.length > 0 && (
        <section className="grid gap-3">
          <Button className="h-11 justify-self-start" disabled={!selected.length || draft.isPending}
            onClick={() => draft.mutate(selected)}>
            {draft.isPending ? 'Drafting…' : `Draft selected courses${selected.length ? ` (${selected.length})` : ''}`}
          </Button>
          <Card className="py-0">
            <Table>
              <TableHeader className="bg-muted/60">
                <TableRow>
                  <TableHead className="w-12"><span className="sr-only">Select for drafting</span></TableHead>
                  <TableHead>Name</TableHead>
                  <TableHead>Phone</TableHead>
                  <TableHead>Course</TableHead>
                  <TableHead>Tracks</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
            {learners.data.map((learner) => (
              <TableRow key={learner.id}>
                <TableCell>
                {learner.course && learner.licence_dates.road_lessons_bookable && (
                  <Label className="grid size-11 shrink-0 place-items-center">
                    <Checkbox aria-label={`Select ${learner.name} for drafting`}
                      checked={selected.includes(learner.id)} disabled={draft.isPending}
                      onCheckedChange={(checked) => {
                        setSelected(checked === true
                          ? [...selected, learner.id] : selected.filter((id) => id !== learner.id))
                      }} />
                  </Label>
                )}
                </TableCell>
                <TableCell>
                  <Link to={`/office/learners/${learner.course ? '' : 'enquiries/'}${learner.id}`} className="inline-flex min-h-11 items-center font-semibold underline">
                    {learner.name}
                  </Link>
                  {learner.theory_ready && <div><Badge variant="secondary">Theory-Ready · online test</Badge></div>}
                </TableCell>
                <TableCell className="text-muted-foreground tabular-nums">{learner.phone}</TableCell>
                <TableCell><Badge variant="outline">{learner.course ?? 'Enquiry'}</Badge></TableCell>
                <TableCell><Tracks tracks={learner.tracks} /></TableCell>
              </TableRow>
            ))}
              </TableBody>
            </Table>
          </Card>
        </section>
      )}
    </div>
  )
}
