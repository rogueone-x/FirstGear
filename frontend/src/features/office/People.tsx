import { useQuery } from '@tanstack/react-query'
import { UserPlus } from 'lucide-react'
import { useState, type ReactNode } from 'react'
import { Link } from 'react-router'
import { oneOf, TaskLink, UnsavedChanges, useEntryState, useQueryState } from '@/app/navigation'
import { api, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { count, dateText } from '@/shared/format'
import { Button } from '@/shared/ui/button'
import { Checkbox } from '@/shared/ui/checkbox'
import { DataTable } from '@/shared/ui/data-table'
import { Field } from '@/shared/ui/field'
import { Input } from '@/shared/ui/input'
import { Label } from '@/shared/ui/label'
import { NativeSelect } from '@/shared/ui/native-select'
import { Choices, Loaded, PageHeader, Refusal, Section, Tag, useChange } from '@/shared/ui/page'

type Person = components['schemas']['LearnerList']
type View = 'learners' | 'enquiries' | 'instructors'
type Filter = keyof typeof filters

const filters = {
  waiting_for_licence: 'Waiting for licence', ready_for_test: 'Driving readiness confirmed',
  owes_money: 'Owes money', expiring: 'Licence expiring or expired',
}
const recordLink = 'inline-flex min-h-9 items-center font-medium text-primary underline max-md:min-h-11'

/** Whether a person is the one typed in, by part of the name or by digits of the phone number. */
function matches(q: string, name: string, phone = '') {
  const text = q.trim().toLowerCase()
  const digits = text.replace(/\D/g, '')
  return !text || name.toLowerCase().includes(text) || (digits !== '' && !/[a-z]/.test(text) && phone.replace(/\D/g, '').includes(digits))
}

function Find({ label, value, onChange, children }: { label: string; value: string; onChange: (value: string) => void; children?: ReactNode }) {
  return <div className="flex flex-wrap items-end gap-3">
    <Field label={label} className="w-72 max-w-full">{(control) => <Input {...control} type="search" maxLength={100} value={value} onChange={(event) => onChange(event.target.value)} />}</Field>
    {children}
  </div>
}

function None({ clear, enquiry }: { clear?: () => void; enquiry?: string }) {
  return <div className="grid justify-items-start gap-2"><p>Nobody matches.</p><div className="flex flex-wrap gap-2">
    {clear && <Button variant="outline" onClick={clear}>Clear search and filters</Button>}
    {enquiry !== undefined && <Button asChild variant="outline"><Link to="/office/learners/enquiries/new" state={{ prefill: enquiry }}>New enquiry</Link></Button>}
  </div></div>
}

const usePeople = (filter?: Exclude<Filter, 'expiring'> | 'enquiries') => useQuery({
  queryKey: ['learners', filter ?? 'all'],
  queryFn: () => unwrap(api.GET('/api/learners', { params: { query: { filter } } })),
  refetchInterval: 15_000,
})

/** What drafting did for each person, including when it did nothing. */
function Drafted({ results }: { results: components['schemas']['Draft'][] }) {
  return <Section id="draft-results" title="Draft results">
    <ul className="divide-y border-y">{results.map((result) => <li key={result.learner.id} className="py-2">
      <TaskLink back="People" id={`drafted-${result.learner.id}`} className="text-primary underline" to={`/office/learners/${result.learner.id}/schedule`}>{result.learner.name}</TaskLink>
      {' · '}{result.status === 'ready' ? `${count(result.lessons.length, 'lesson')} held` : 'No lessons could be held'}
      {result.still_to_schedule === null ? ' · no active course' : result.still_to_schedule > 0 ? ` · ${result.still_to_schedule} still to schedule` : ' · all included lessons placed'}
      {result.road_lesson_notice && ` · ${result.road_lesson_notice}`}
    </li>)}</ul>
  </Section>
}

function Learners({ filter, onFilter }: { filter: Filter | ''; onFilter: (filter: string) => void }) {
  const [q, setQ] = useEntryState('find')
  const people = usePeople(filter === 'expiring' || !filter ? undefined : filter)
  const [drafting, setDrafting] = useState(false)
  const [selected, setSelected] = useState<string[]>([])
  const draft = useChange((ids: string[]) => unwrap(api.POST('/api/drafts', { body: { learner_ids: ids } })), {
    onSuccess: () => { setSelected([]); setDrafting(false) },
  })
  return <>
    <UnsavedChanges when={selected.length > 0}>You have selected {count(selected.length, 'learner')} for drafting. Leaving clears the selection.</UnsavedChanges>
    <Find label="Find by name or phone" value={q} onChange={setQ}>
      <Field label="Show" className="w-64">{(control) => <NativeSelect {...control} value={filter} onChange={(event) => onFilter(event.target.value)}>
        <option value="">All learners</option>{Object.entries(filters).map(([key, text]) => <option key={key} value={key}>{text}</option>)}
      </NativeSelect>}</Field>
      {!drafting && <Button variant="outline" onClick={() => { draft.reset(); setDrafting(true) }}>Draft courses</Button>}
    </Find>
    {drafting && <div className="flex flex-wrap items-center gap-3 rounded-lg border bg-muted/50 p-3">
      <p className="mr-auto"><b>{count(selected.length, 'learner')} selected.</b> Drafting holds course lessons for 24 hours, until each learner accepts. Only people with a course and a licence valid today can be selected.</p>
      <Button disabled={!selected.length || draft.isPending} onClick={() => draft.mutate(selected)}>{draft.isPending ? 'Drafting…' : selected.length ? `Draft ${count(selected.length, 'course')}` : 'Draft courses'}</Button>
      <Button variant="outline" disabled={draft.isPending} onClick={() => { setSelected([]); setDrafting(false) }}>Cancel</Button>
    </div>}
    <Refusal error={draft.error} />
    {draft.data && <Drafted results={draft.data} />}
    <Loaded query={people} what="learners">{(all) => {
      const rows = all.filter((row) => row.course && matches(q, row.name, row.phone) && (filter !== 'expiring' || row.licence_dates.expiry_warning))
      return <>
        <p role="status" className="text-muted-foreground">{count(rows.length, 'learner')}{filter && ` · ${filters[filter].toLowerCase()}`}</p>
        {rows.length === 0 ? <None enquiry={q} clear={q || filter ? () => { setQ(''); onFilter('') } : undefined} />
          : <DataTable label="Learners" columns={[...(drafting ? [{ name: 'Select', plain: true }] : []), { name: 'Name', plain: true }, { name: 'Phone' }, { name: 'Course' }, { name: 'Training' }, { name: 'Licence' }, { name: 'Payment' }]}
            rows={rows.map((row) => ({ key: row.id, cells: [
              ...(drafting ? [row.licence_dates.road_lessons_bookable
                ? <Label key="select" className="grid size-9 place-items-center max-md:size-11"><Checkbox aria-label={`Select ${row.name} for drafting`} disabled={draft.isPending}
                  checked={selected.includes(row.id)} onCheckedChange={(checked) => setSelected(checked === true ? [...selected, row.id] : selected.filter((id) => id !== row.id))} /></Label>
                : <span key="select" className="text-[.8125rem] text-muted-foreground">No valid licence</span>] : []),
              <TaskLink key="name" back="People" id={`person-${row.id}`} className={recordLink} to={`/office/learners/${row.id}`}>{row.name}</TaskLink>,
              row.phone, row.course, row.tracks.training,
              <LicenceCell key="licence" person={row} />, row.tracks.payment,
            ] }))} />}
      </>
    }}</Loaded>
  </>
}

function LicenceCell({ person: { tracks, licence_dates: { expiry_warning: warning, licence } } }: { person: Person }) {
  return <span className="grid gap-0.5">{tracks.licence}
    {warning && licence && <Tag tone={warning === 'expired' ? 'urgent' : 'warning'}>{warning === 'expired' ? 'Expired' : 'Expires'} {dateText(licence.expires_on)}</Tag>}</span>
}

const interest = { car: 'Car', scooter: 'Scooter' } as Record<string, string>

function Enquiries() {
  const [q, setQ] = useEntryState('find')
  const people = usePeople('enquiries')
  return <>
    <Find label="Find by name or phone" value={q} onChange={setQ} />
    <Loaded query={people} what="enquiries">{(all) => {
      const rows = all.filter((row) => matches(q, row.name, row.phone))
      return <>
        <p role="status" className="text-muted-foreground">{count(rows.length, 'enquiry', 'enquiries')}</p>
        {rows.length === 0 ? <None enquiry={q} clear={q ? () => setQ('') : undefined} />
          : <DataTable label="Enquiries" columns={[{ name: 'Name', plain: true }, { name: 'Phone' }, { name: 'Wants to learn' }, { name: 'Licence on record' }]}
            rows={rows.map((row) => ({ key: row.id, cells: [
              <TaskLink key="name" back="People" id={`person-${row.id}`} className={recordLink} to={`/office/learners/enquiries/${row.id}`}>{row.name}</TaskLink>,
              row.phone, interest[row.wants] ?? 'Not recorded', row.licence_dates.licence ? `Valid until ${dateText(row.licence_dates.licence.expires_on)}` : 'None recorded',
            ] }))} />}
      </>
    }}</Loaded>
  </>
}

function Instructors() {
  const [q, setQ] = useEntryState('find')
  const staff = useQuery({ queryKey: ['instructors'], queryFn: () => unwrap(api.GET('/api/instructors')), refetchInterval: 15_000 })
  return <>
    <Find label="Find by name" value={q} onChange={setQ}><Button asChild variant="outline"><Link to="/office/business?view=pay&period=month">All hours and pay</Link></Button></Find>
    <Loaded query={staff} what="instructors">{(all) => {
      const rows = all.filter((row) => matches(q, row.name))
      return <>
        <p role="status" className="text-muted-foreground">{count(rows.length, 'instructor')}</p>
        {rows.length === 0 ? <None clear={q ? () => setQ('') : undefined} />
          : <DataTable label="Instructors" columns={[{ name: 'Name', plain: true }, { name: 'Shift now' }, { name: 'Lessons today', numeric: true }]}
            rows={rows.map((row) => ({ key: row.id, cells: [
              <TaskLink key="name" back="People" id={`instructor-${row.id}`} className={recordLink} to={`/office/instructors/${row.id}`}>{row.name}</TaskLink>,
              row.on_shift_now ? 'On shift' : 'Off shift', row.todays_lessons.length,
            ] }))} />}
      </>
    }}</Loaded>
  </>
}

/** Everyone the school deals with, one kind at a time. */
export function People() {
  const [params, update] = useQueryState()
  const view = oneOf<View>(params.get('view'), ['learners', 'enquiries', 'instructors'], 'learners')
  const filter = oneOf<Filter | ''>(params.get('filter'), Object.keys(filters) as Filter[], '')
  return <div className="mx-auto grid max-w-6xl gap-4">
    <PageHeader title="People" actions={view === 'instructors'
      ? <Button asChild><TaskLink back="People" id="add-instructor" to="/office/instructors/new"><UserPlus aria-hidden />Add instructor</TaskLink></Button>
      : <Button asChild><TaskLink back="People" id="new-enquiry" to="/office/learners/enquiries/new"><UserPlus aria-hidden />New enquiry</TaskLink></Button>} />
    <Choices label="Kind of person" value={view} onChange={(value) => update({ view: value, filter: null })}
      options={[['learners', 'Learners'], ['enquiries', 'Enquiries'], ['instructors', 'Instructors']]} />
    {view === 'learners' ? <Learners key={filter} filter={filter} onFilter={(value) => update({ filter: value })} />
      : view === 'enquiries' ? <Enquiries /> : <Instructors />}
  </div>
}
