import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { Link, useParams } from 'react-router'
import { BackLink, oneOf, TaskLink, UnsavedChanges, useEntryState, useQueryState } from '@/app/navigation'
import { lessonTime } from '@/features/learner/lessonTime'
import { lessonPath, useDay } from '@/features/office/queries'
import { api, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { addDays, capital, count, dateText, dayAndTime, isDate, isoDay, longDay, money, noon, paise, timeRange } from '@/shared/format'
import { Button } from '@/shared/ui/button'
import { Checkbox } from '@/shared/ui/checkbox'
import { DataTable } from '@/shared/ui/data-table'
import { Field } from '@/shared/ui/field'
import { Input } from '@/shared/ui/input'
import { Label } from '@/shared/ui/label'
import { NativeSelect } from '@/shared/ui/native-select'
import { Choices, Facts, Loaded, Notice, Outcome, PageHeader, Refusal, RowArrow, rowLink, Rows, Section, Tag, useChange } from '@/shared/ui/page'

type Vehicle = components['schemas']['Vehicle']
type Fine = components['schemas']['Fine']
type Paper = keyof Vehicle['due_dates']
type ExpenseKind = components['schemas']['VehicleExpense']['kind']

const papers: Record<Paper, string> = { insurance: 'Insurance', rc: 'RC', puc: 'PUC', permit: 'Permit', service: 'Service' }
const paperKeys = Object.keys(papers) as Paper[]
const reasons = { out_of_service: 'out of service', insurance: 'insurance runs out', rc: 'RC runs out', puc: 'PUC runs out', permit: 'permit runs out' }
const expenses: ExpenseKind[] = ['fuel', 'repair', 'insurance', 'service']
const wrongAmount = 'Enter an amount in rupees, with up to two decimal places.'
const naturally = new Intl.Collator('en', { numeric: true }).compare
const DUE_SOON = 14

/** The paper or service that comes first, whichever it is. */
function nextDue({ next_due: date, due_dates: dates }: Vehicle) {
  return date ? `${paperKeys.filter((key) => dates[key] === date).map((key) => papers[key]).join(', ')} · ${dateText(date)}` : 'No dates recorded'
}
const missing = ({ due_dates: dates }: Vehicle) => paperKeys.filter((key) => !dates[key])

function State({ vehicle }: { vehicle: Vehicle }) {
  return vehicle.out_of_service ? <Tag tone="urgent">Out of service</Tag> : <>In service</>
}

export function Vehicles() {
  const query = useQuery({ queryKey: ['vehicles'], queryFn: () => unwrap(api.GET('/api/vehicles')), refetchInterval: 15_000 })
  const today = useDay('').data?.now
  const [params, update] = useQueryState()
  const status = oneOf(params.get('status'), ['in', 'out', 'due'], '')
  const [q, setQ] = useEntryState('find')
  const soon = today && addDays(isoDay(today), DUE_SOON)
  const due = (vehicle: Vehicle) => Boolean(soon && vehicle.next_due && vehicle.next_due <= soon)
  const rank = (vehicle: Vehicle) => vehicle.out_of_service ? 0 : due(vehicle) ? 1 : 2
  const plain = (text: string) => text.toLowerCase().replace(/[\s-]/g, '')
  return <div className="mx-auto grid max-w-6xl gap-4">
    <PageHeader title="Fleet" actions={<Button asChild variant="outline"><TaskLink back="Fleet" id="fleet-costs" to="/office/business?view=fleet&period=month">Costs and breakdowns</TaskLink></Button>} />
    <div className="flex flex-wrap items-end gap-3">
      <Field label="Find by name or registration" className="w-72 max-w-full">{(control) => <Input {...control} type="search" value={q} onChange={(event) => setQ(event.target.value)} />}</Field>
      <Field label="Show" className="w-60">{(control) => <NativeSelect {...control} value={status} onChange={(event) => update({ status: event.target.value })}>
        <option value="">All vehicles</option><option value="out">Out of service</option><option value="in">In service</option><option value="due">Due within {DUE_SOON} days or overdue</option></NativeSelect>}</Field>
    </div>
    <Loaded query={query} what="vehicles">{(all) => {
      const rows = all.filter((row) => (!q || plain(row.name).includes(plain(q)) || plain(row.registration).includes(plain(q)))
        && (!status || (status === 'due' ? due(row) : row.out_of_service === (status === 'out'))))
        .sort((a, b) => rank(a) - rank(b) || naturally(a.name, b.name))
      return <>
        <p role="status" className="text-muted-foreground">{count(rows.length, 'vehicle')}</p>
        {rows.length === 0 ? <div className="grid justify-items-start gap-2"><p>{all.length ? 'No vehicle matches.' : 'No vehicles recorded yet.'}</p>
          {(q || status) && <Button variant="outline" onClick={() => { setQ(''); update({ status: null }) }}>Clear search and filters</Button>}</div>
          : <DataTable label="Vehicles" columns={[{ name: 'Vehicle', plain: true }, { name: 'Type' }, { name: 'Registration' }, { name: 'Status' }, { name: 'Next due' }]} rows={rows.map((row) => ({ key: row.id, cells: [
            <TaskLink key="name" back="Fleet" id={`vehicle-${row.id}`} to={`/office/vehicles/${row.id}`} className="inline-flex min-h-9 items-center font-medium text-primary underline max-md:min-h-11">{row.name}</TaskLink>,
            capital(row.type), row.registration, <State key="state" vehicle={row} />,
            <span key="due">{nextDue(row)} {today && row.next_due && row.next_due < isoDay(today) && <Tag tone="urgent">Overdue</Tag>}</span>,
          ] }))} />}
      </>
    }}</Loaded>
  </div>
}

function Papers({ vehicle, asked, today }: { vehicle: Vehicle; asked: Paper | ''; today?: string }) {
  const [, update] = useQueryState()
  const [date, setDate] = useState('')
  const save = useChange((paper: Paper) => unwrap(api.PUT('/api/vehicles/{id}', { params: { path: { id: vehicle.id } }, body: { due_dates: { [paper]: date } } })), {
    onSuccess: () => { setDate(''); update({ paper: null }) },
  })
  const state = (paper: Paper) => {
    const due = vehicle.due_dates[paper]
    if (!due) return 'Not recorded'
    return `${paper === 'service' ? 'Due' : 'Valid until'} ${dateText(due)}${today && due < today ? ' · overdue' : ''}`
  }
  return <Section id="papers" title="Papers and service">
    <UnsavedChanges when={date !== '' && !save.isPending} />
    {save.isSuccess && !asked && <Outcome title={`${papers[save.variables]} date saved`} />}
    <p>A vehicle can’t take lessons after its insurance, RC, PUC or permit runs out. A late service doesn’t stop lessons.</p>
    <ul className="divide-y border-y">{paperKeys.map((paper) => <li key={paper} id={`paper-${paper}`} className="grid gap-2 px-1 py-2">
      <div className="flex flex-wrap items-center justify-between gap-2"><p><b>{papers[paper]}</b> · {state(paper)}</p>
        {asked !== paper && <Button variant="outline" onClick={() => { save.reset(); setDate(''); update({ paper }) }}>{vehicle.due_dates[paper] ? 'Renew' : 'Record'}<span className="sr-only"> {papers[paper]}</span></Button>}</div>
      {asked === paper && <form className="flex flex-wrap items-end gap-2 pb-2" onSubmit={(event) => { event.preventDefault(); if (!save.isPending) save.mutate(paper) }}>
        <Field label={paper === 'service' ? 'Next service due' : `New ${papers[paper]} expiry date`}>{(control) => <Input {...control} type="date" required value={date} onChange={(event) => setDate(event.target.value)} />}</Field>
        <Button type="submit" disabled={save.isPending}>{save.isPending ? 'Saving…' : 'Save date'}</Button>
        <Button type="button" variant="ghost" onClick={() => { setDate(''); update({ paper: null }) }}>Cancel</Button>
        <div className="w-full"><Refusal error={save.error} /></div>
      </form>}
    </li>)}</ul>
  </Section>
}

function Expenses({ vehicle, today }: { vehicle: Vehicle; today?: string }) {
  const empty = { kind: '', amount: '', date: '' }
  const [values, setValues] = useState(empty)
  const [wrong, setWrong] = useState('')
  const save = useChange((amount: number) => unwrap(api.POST('/api/vehicles/{id}/expenses', {
    params: { path: { id: vehicle.id } }, body: { kind: values.kind as ExpenseKind, amount_paise: amount, spent_on: values.date },
  })), { onSuccess: () => setValues(empty) })
  const set = (patch: Partial<typeof values>) => { save.reset(); setWrong(''); setValues({ ...values, ...patch }) }
  return <Section id="expenses" title="Record expense">
    <UnsavedChanges when={Object.values(values).some(Boolean) && !save.isPending} />
    {save.data && <Outcome title={`${capital(save.data.kind)}, ${money(save.data.amount_paise)} recorded`} />}
    <form className="grid max-w-3xl items-start gap-3 sm:grid-cols-3" onSubmit={(event) => {
      event.preventDefault()
      const amount = paise(values.amount)
      if (amount) save.mutate(amount); else setWrong(wrongAmount)
    }}>
      <Field label="Type">{(control) => <NativeSelect {...control} required value={values.kind} onChange={(event) => set({ kind: event.target.value })}>
        <option value="" disabled>Choose</option>{expenses.map((kind) => <option key={kind} value={kind}>{capital(kind)}</option>)}</NativeSelect>}</Field>
      <Field label="Amount (₹)" error={wrong}>{(control) => <Input {...control} inputMode="decimal" required value={values.amount} onChange={(event) => set({ amount: event.target.value })} />}</Field>
      <Field label="Spent on">{(control) => <Input {...control} type="date" required max={today} value={values.date} onChange={(event) => set({ date: event.target.value })} />}</Field>
      <div className="grid justify-items-start gap-2 sm:col-span-3"><Refusal error={save.error} /><Button type="submit" disabled={save.isPending}>{save.isPending ? 'Saving…' : 'Record expense'}</Button></div>
    </form>
    <h3>Recorded · {money(vehicle.cost_this_month_paise)} this month</h3>
    {vehicle.expenses.length === 0 ? <p>No expenses recorded yet.</p> : <ul className="divide-y border-y tabular-nums">{vehicle.expenses.map((row) =>
      <li key={row.id} className="flex justify-between gap-3 py-1.5"><span>{dateText(row.spent_on)} · {capital(row.kind)}</span><span>{money(row.amount_paise)}</span></li>)}</ul>}
  </Section>
}

/** The lesson is only a suggestion. Nobody is responsible until Office confirms it. */
function Responsible({ fine, vehicle }: { fine: Fine; vehicle: Vehicle }) {
  const suggested = fine.suggested_lesson
  const [mode, setMode] = useState<'' | 'lesson' | 'note'>('')
  const [lessonId, setLessonId] = useState('')
  const [note, setNote] = useState('')
  const confirm = useChange((body: components['schemas']['FineConfirm']) => unwrap(api.POST('/api/fines/{id}/confirm', { params: { path: { id: fine.id } }, body })))
  return <div className="grid gap-2">
    <p>Nobody is recorded as responsible yet. {suggested ? <>At that time it was with <b>{suggested.instructor.name}</b>, for {suggested.learner.name}’s lesson at {dayAndTime(suggested.starts_at)}
      {suggested.pickup_starts_at && `, with pick-up from ${dayAndTime(suggested.pickup_starts_at)}`}.</> : 'No lesson matches that time.'}</p>
    {mode === '' ? <div className="flex flex-wrap gap-2">
      {suggested && <Button disabled={confirm.isPending} onClick={() => confirm.mutate({ lesson_id: Number(suggested.id) })}>Confirm {suggested.instructor.name}’s lesson</Button>}
      <Button variant="outline" onClick={() => setMode('lesson')}>Choose {suggested ? 'another' : 'a'} lesson</Button><Button variant="outline" onClick={() => setMode('note')}>Someone else</Button>
    </div> : <form className="grid max-w-xl gap-2" onSubmit={(event) => { event.preventDefault(); confirm.mutate(mode === 'lesson' ? { lesson_id: Number(lessonId) } : { responsible_note: note }) }}>
      {mode === 'lesson' ? <Field label="Lesson">{(control) => <NativeSelect {...control} required value={lessonId} onChange={(event) => setLessonId(event.target.value)}>
        <option value="" disabled>Choose a lesson</option>{vehicle.lessons.map((row) => <option key={row.id} value={row.id}>{dayAndTime(row.starts_at)} · {row.learner.name} with {row.instructor.name}</option>)}</NativeSelect>}</Field>
        : <Field label="Who had the vehicle?">{(control) => <Input {...control} required value={note} onChange={(event) => setNote(event.target.value)} />}</Field>}
      <div className="flex flex-wrap gap-2"><Button type="submit" disabled={confirm.isPending}>Confirm responsibility</Button><Button type="button" variant="ghost" onClick={() => setMode('')}>Back</Button></div>
    </form>}
    <Refusal error={confirm.error} />
  </div>
}

function Fines({ vehicle }: { vehicle: Vehicle }) {
  const empty = { time: '', amount: '', reason: '' }
  const [values, setValues] = useState(empty)
  const [wrong, setWrong] = useState('')
  const save = useChange((amount: number) => unwrap(api.POST('/api/fines', { body: {
    vehicle_id: Number(vehicle.id), happened_at: `${values.time}:00+05:30`, amount_paise: amount, reason: values.reason,
  } })), { onSuccess: () => setValues(empty) })
  const set = (patch: Partial<typeof values>) => { save.reset(); setWrong(''); setValues({ ...values, ...patch }) }
  return <Section id="fines" title="Record fine">
    <UnsavedChanges when={Object.values(values).some(Boolean) && !save.isPending} />
    {save.isSuccess && <Outcome title="Fine recorded"><p>Confirm below who had the vehicle.</p></Outcome>}
    <form className="grid max-w-3xl items-start gap-3 sm:grid-cols-3" onSubmit={(event) => {
      event.preventDefault()
      const amount = paise(values.amount)
      if (amount) save.mutate(amount); else setWrong(wrongAmount)
    }}>
      <Field label="When (IST)">{(control) => <Input {...control} type="datetime-local" required value={values.time} onChange={(event) => set({ time: event.target.value })} />}</Field>
      <Field label="Amount (₹)" error={wrong}>{(control) => <Input {...control} inputMode="decimal" required value={values.amount} onChange={(event) => set({ amount: event.target.value })} />}</Field>
      <Field label="Reason">{(control) => <Input {...control} required value={values.reason} onChange={(event) => set({ reason: event.target.value })} />}</Field>
      <div className="grid justify-items-start gap-2 sm:col-span-3"><Refusal error={save.error} /><Button type="submit" disabled={save.isPending}>{save.isPending ? 'Saving…' : 'Record fine'}</Button></div>
    </form>
    <h3>Recorded fines ({vehicle.fines.length})</h3>
    {vehicle.fines.length > 0 && <ul className="divide-y border-y">{vehicle.fines.map((fine) => <li key={fine.id} className="grid gap-2 py-3">
      <p><b>{money(fine.amount_paise)}</b> · {fine.reason} · {dayAndTime(fine.happened_at)}</p>
      {fine.confirmed_at ? <p>Responsible: {fine.lesson ? `${fine.lesson.instructor.name}, in ${fine.lesson.learner.name}’s lesson` : fine.responsible_note}. Confirmed {dayAndTime(fine.confirmed_at)}.</p>
        : <Responsible fine={fine} vehicle={vehicle} />}</li>)}</ul>}
  </Section>
}

function ByDay({ vehicle, date }: { vehicle: Vehicle; date: string }) {
  const lessons = vehicle.affected_lessons
  const dates = [...new Set(lessons.map((row) => isoDay(row.starts_at)))].sort((a, b) => Number(b === date) - Number(a === date) || a.localeCompare(b))
  return <Section id="conflicts" title={lessons.length ? `${count(lessons.length, 'booked lesson')} to rearrange` : 'Affected lessons'}>
    {date && !dates.includes(date) && <p>Nothing is affected on {longDay(noon(date))} any more.</p>}
    {lessons.length === 0 ? <p>{vehicle.name} can take every lesson booked in it.</p> : <p>These lessons stay confirmed until you change them. Today’s are decided together in the incident, if there is one.</p>}
    {dates.map((value) => <div key={value} className="grid gap-1"><h3>{longDay(noon(value))}</h3><Rows>{lessons.filter((row) => isoDay(row.starts_at) === value).map((row) => <li key={row.id}>
      <TaskLink back={vehicle.name} id={`conflict-${row.id}`} to={lessonPath(row.id, value)} className={rowLink}><span>{timeRange(row.starts_at, row.ends_at)} · {row.learner.name} · {row.instructor.name} <span className="text-muted-foreground">· {row.reasons.map((reason) => reasons[reason]).join(', ')}</span></span><RowArrow /></TaskLink></li>)}</Rows></div>)}
  </Section>
}

const breakdownText = (row: components['schemas']['VehicleBreakdown']) => `Reported ${dayAndTime(row.reported_at)}${row.note ? ` · ${row.note}` : ''} · ${row.returned_at ? `returned ${dayAndTime(row.returned_at)}` : 'still out'}`

function ServiceStatus({ vehicle }: { vehicle: Vehicle }) {
  const [checked, setChecked] = useState(false)
  const back = useChange(() => unwrap(api.POST('/api/vehicles/{vehicle_id}/return', { params: { path: { vehicle_id: vehicle.id } } })), { onSuccess: () => setChecked(false) })
  const open = vehicle.breakdowns.filter((row) => !row.returned_at)
  return <Section id="service-status" title={vehicle.out_of_service ? 'Out of service' : 'In service'}>
    {back.isSuccess && !vehicle.out_of_service && <Outcome title={`${vehicle.name} is back in service`}><p>Lessons that were already moved stay moved.</p></Outcome>}
    {vehicle.out_of_service && <>
      {open.map((row) => <p key={row.id}>{breakdownText(row)}{row.recovery_plan_id && <> · <TaskLink back={vehicle.name} id={`incident-${row.id}`} className="text-primary underline" to={`/office/recovery-plans/${row.recovery_plan_id}`}>Open incident</TaskLink></>}</p>)}
      <p>Returning {vehicle.name} doesn’t undo anything. Lessons already moved stay moved, and lessons still booked in it can go ahead.</p>
      <Label className="flex min-h-9 items-center gap-2 font-normal"><Checkbox checked={checked} onCheckedChange={(value) => setChecked(value === true)} />{vehicle.name} is repaired and safe to drive</Label>
      <Refusal error={back.error} />
      <Button className="justify-self-start" disabled={!checked || back.isPending} onClick={() => back.mutate()}>{back.isPending ? 'Returning…' : `Return ${vehicle.name} to service`}</Button>
    </>}
    <h3>Breakdowns ({vehicle.breakdown_count})</h3>
    {vehicle.breakdowns.length === 0 ? <p>None recorded.</p> : <ul className="divide-y border-y">{vehicle.breakdowns.map((row) => <li key={row.id} className="py-2">{breakdownText(row)}
      {row.recovery_plan_id && <> · <TaskLink back={vehicle.name} id={`breakdown-${row.id}`} className="text-primary underline" to={`/office/recovery-plans/${row.recovery_plan_id}`}>Incident</TaskLink></>}</li>)}</ul>}
  </Section>
}

function Usage({ vehicle }: { vehicle: Vehicle }) {
  const [all, setAll] = useState(false)
  const rows = vehicle.lessons.toSorted((a, b) => b.starts_at.localeCompare(a.starts_at))
  return <Section id="usage" title="Who used it and when">
    {rows.length === 0 ? <p>No lessons in this vehicle yet.</p> : <Rows>{(all ? rows : rows.slice(0, 20)).map((row) => <li key={row.id}>
      <TaskLink back={vehicle.name} id={`usage-${row.id}`} to={lessonPath(row.id, isoDay(row.starts_at))} className={rowLink}>{lessonTime(row.starts_at, row.ends_at)} · {row.learner.name} with {row.instructor.name}<RowArrow /></TaskLink></li>)}</Rows>}
    {!all && rows.length > 20 && <Button variant="outline" className="justify-self-start" onClick={() => setAll(true)}>Show {rows.length - 20} more</Button>}
  </Section>
}

const tasks = ['papers', 'expenses', 'fines', 'usage', 'conflicts', 'service-status'] as const
type Task = typeof tasks[number] | ''

export function VehiclePage() {
  const { vehicleId = '' } = useParams()
  const [params, update] = useQueryState()
  const now = useDay('').data?.now
  const today = now && isoDay(now)
  const query = useQuery({
    queryKey: ['vehicle', vehicleId], queryFn: () => unwrap(api.GET('/api/vehicles/{id}', { params: { path: { id: vehicleId } } })), refetchInterval: 15_000,
  })
  const task = oneOf<Task>(params.get('task'), tasks, '')
  const date = params.get('date')
  const data = query.data
  return <div className="mx-auto grid max-w-5xl gap-5">
    <PageHeader back={<BackLink to="/office/vehicles" label="Fleet" />} title={data?.name ?? 'Vehicle'} context={data && <>{capital(data.type)} · {data.model} · {data.registration} · <State vehicle={data} /></>} />
    <Loaded query={query} what="this vehicle">{(vehicle) => {
      const incident = vehicle.breakdowns.find((row) => !row.returned_at && row.recovery_plan_id)
      const affected = vehicle.affected_lessons.length
      const open = vehicle.fines.filter((row) => !row.confirmed_at).length
      return <>
        <Choices label="Task" value={task} onChange={(value) => update({ task: value, paper: null, date: null }, { push: true })} options={[
          ['', 'Overview'], ['papers', 'Papers and service'], ['conflicts', `Affected lessons (${affected})`], ['expenses', 'Expenses'], ['fines', `Fines${open ? ` (${open} to confirm)` : ''}`], ['usage', 'Usage'], ['service-status', 'Service status'],
        ]} />
        {task === '' && <>
          {affected > 0 && <Notice tone="warning"><p><b>{count(affected, 'booked lesson')}</b> can’t go ahead in {vehicle.name} as things are.</p></Notice>}
          <Facts facts={[
            ['Status', vehicle.out_of_service ? 'Out of service' : 'In service'],
            ['Incident', incident ? <Link key="incident" className="text-primary underline" to={`/office/recovery-plans/${incident.recovery_plan_id}`}>Open incident from {dayAndTime(incident.reported_at)}</Link> : null],
            ['Next due', nextDue(vehicle)], ['Not recorded', missing(vehicle).map((key) => papers[key]).join(', ') || null],
            ['Cost this month', money(vehicle.cost_this_month_paise)], ['Breakdowns', vehicle.breakdown_count],
          ]} />
        </>}
        {task === 'papers' && <Papers vehicle={vehicle} today={today} asked={oneOf(params.get('paper'), paperKeys, '' as Paper | '')} />}
        {task === 'expenses' && <Expenses vehicle={vehicle} today={today} />}
        {task === 'fines' && <Fines vehicle={vehicle} />}
        {task === 'usage' && <Usage vehicle={vehicle} />}
        {task === 'conflicts' && <ByDay vehicle={vehicle} date={isDate(date) ? date : ''} />}
        {task === 'service-status' && <ServiceStatus vehicle={vehicle} />}
      </>
    }}</Loaded>
  </div>
}
