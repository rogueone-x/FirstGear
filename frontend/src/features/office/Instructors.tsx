import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router'
import { BackLink, oneOf, TaskLink, UnsavedChanges, useQueryState, useTaskState } from '@/app/navigation'
import { HoursStatement, MonthInput } from '@/features/instructor/Hours'
import { lessonPath, useDay } from '@/features/office/queries'
import { api, ApiError, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { capital, clockTime, count, dayAndTime, isDate, isMonth, isoDay, longDay, noon, paise } from '@/shared/format'
import { Button } from '@/shared/ui/button'
import { Checkbox } from '@/shared/ui/checkbox'
import { Field } from '@/shared/ui/field'
import { Input } from '@/shared/ui/input'
import { Label } from '@/shared/ui/label'
import { NativeSelect } from '@/shared/ui/native-select'
import { CallLink, Choices, Facts, Loaded, Notice, Outcome, PageHeader, Refusal, RowArrow, rowLink, Rows, Section, useChange } from '@/shared/ui/page'

type Instructor = components['schemas']['Instructor']
type Leave = components['schemas']['Leave']
type Shift = components['schemas']['ShiftInput']
type VehicleType = components['schemas']['InstructorInput']['vehicle_types'][number]

const days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
const ist = (value: string) => new Date(Date.parse(value) + 5.5 * 3_600_000).toISOString().slice(0, 16)
const leaveText = (leave: Leave) => `${dayAndTime(leave.starts_at)} to ${dayAndTime(leave.ends_at)}${leave.reason ? ` · ${leave.reason}` : ''}`
const overlaps = (lesson: { starts_at: string; ends_at: string }, leave: Leave) =>
  Date.parse(lesson.starts_at) < Date.parse(leave.ends_at) && Date.parse(lesson.ends_at) > Date.parse(leave.starts_at)
const named = (error: Error | null, field: string) => error instanceof ApiError && error.field === field ? error.message : undefined

/** Who an instructor is and when they work. A change here never moves a lesson that is already booked. */
function Profile({ instructor, onSaved }: { instructor?: Instructor; onSaved: (result: Instructor) => void }) {
  const [initial] = useState(() => ({
    name: instructor?.name ?? '', phone: instructor?.phone ?? '', isWoman: instructor?.is_woman ?? false,
    rate: instructor ? String(instructor.hourly_rate_paise / 100) : '',
    types: (instructor?.vehicle_types ?? []) as VehicleType[],
    shifts: (instructor?.shifts ?? []).map((shift): Shift => ({
      weekday: shift.weekday, start_time: shift.start_time.slice(0, 5), end_time: shift.end_time.slice(0, 5),
      break_start: shift.break_start?.slice(0, 5) ?? null, break_end: shift.break_end?.slice(0, 5) ?? null,
    })),
  }))
  const [values, setValues] = useState(initial)
  const [wrong, setWrong] = useState({ rate: '', types: '' })
  const save = useChange((rate: number) => {
    const body = {
      name: values.name, phone: values.phone, is_woman: values.isWoman, vehicle_types: values.types, hourly_rate_paise: rate,
      shifts: values.shifts.map((shift) => ({ ...shift, break_start: shift.break_start || null, break_end: shift.break_end || null })),
    }
    return instructor ? unwrap(api.PUT('/api/instructors/{id}', { params: { path: { id: instructor.id } }, body })) : unwrap(api.POST('/api/instructors', { body }))
  }, { onSuccess: onSaved })
  const set = (patch: Partial<typeof values>) => { save.reset(); setWrong({ rate: '', types: '' }); setValues({ ...values, ...patch }) }
  const shift = (index: number, patch: Partial<Shift>) => set({ shifts: values.shifts.map((row, at) => at === index ? { ...row, ...patch } : row) })
  return <form className="grid gap-5" onSubmit={(event) => {
    event.preventDefault()
    const rate = /^0+(\.0{1,2})?$/.test(values.rate.trim()) ? 0 : paise(values.rate)
    const problems = { rate: rate === null ? 'Enter an amount in rupees, with up to two decimal places.' : '', types: values.types.length ? '' : 'Choose at least one.' }
    setWrong(problems)
    if (rate !== null && !problems.types && !save.isPending) save.mutate(rate)
  }}>
    <UnsavedChanges when={JSON.stringify(values) !== JSON.stringify(initial) && !save.isPending && !save.isSuccess} />
    <div className="grid max-w-2xl items-start gap-3 sm:grid-cols-2">
      <Field label="Name" error={named(save.error, 'name')}>{(control) => <Input {...control} required maxLength={100} value={values.name} onChange={(event) => set({ name: event.target.value })} />}</Field>
      <Field label="Phone (optional)" error={named(save.error, 'phone')}>{(control) => <Input {...control} type="tel" value={values.phone} onChange={(event) => set({ phone: event.target.value })} />}</Field>
      <Field label="Pay per hour (₹)" error={wrong.rate || named(save.error, 'hourly_rate_paise')}>{(control) => <Input {...control} inputMode="decimal" required value={values.rate} onChange={(event) => set({ rate: event.target.value })} />}</Field>
      <fieldset className="grid gap-1" aria-describedby="types-error"><legend className="text-sm font-medium">Teaches</legend>
        <div className="flex gap-4">{(['car', 'scooter'] as const).map((type) => <Label key={type} className="flex min-h-9 items-center gap-2 font-normal"><Checkbox checked={values.types.includes(type)}
          onCheckedChange={(checked) => set({ types: checked === true ? [...values.types, type] : values.types.filter((row) => row !== type) })} />{capital(type)}</Label>)}</div>
        <p id="types-error" className="text-[.8125rem] text-destructive empty:hidden">{wrong.types}</p></fieldset>
      <Label className="flex min-h-9 items-center gap-2 font-normal sm:col-span-2"><Checkbox checked={values.isWoman} onCheckedChange={(checked) => set({ isWoman: checked === true })} />Woman instructor, for learners who need one</Label>
    </div>
    <fieldset className="grid gap-3"><legend className="mb-1 text-[1.0625rem] font-semibold">Weekly shifts</legend>
      <p>Times are in India Standard Time. Changing a shift leaves booked lessons confirmed. We list any that no longer fit.</p>
      {values.shifts.length === 0 && <p>No shifts. This instructor isn’t offered for lessons.</p>}
      {values.shifts.map((row, index) => <div key={index} role="group" aria-label={`Shift ${index + 1}, ${days[row.weekday]}`} className="grid grid-cols-2 items-end gap-2 border-t pt-3 sm:grid-cols-[10rem_repeat(4,minmax(6rem,1fr))_auto]">
        <Field label="Day" className="max-sm:col-span-2">{(control) => <NativeSelect {...control} value={row.weekday} onChange={(event) => shift(index, { weekday: Number(event.target.value) })}>
          {days.map((day, value) => <option key={day} value={value}>{day}</option>)}</NativeSelect>}</Field>
        {([['start_time', 'Starts'], ['end_time', 'Ends'], ['break_start', 'Break from'], ['break_end', 'Break to']] as const).map(([name, text]) =>
          <Field key={name} label={text}>{(control) => <Input {...control} type="time" required={name === 'start_time' || name === 'end_time'} value={row[name] ?? ''} onChange={(event) => shift(index, { [name]: event.target.value || null })} />}</Field>)}
        <Button type="button" variant="ghost" onClick={() => set({ shifts: values.shifts.filter((_, at) => at !== index) })}>Remove<span className="sr-only"> {days[row.weekday]} shift</span></Button>
      </div>)}
      <Button type="button" variant="outline" className="justify-self-start" onClick={() => set({ shifts: [...values.shifts, { weekday: 0, start_time: '', end_time: '', break_start: null, break_end: null }] })}>Add shift</Button>
    </fieldset>
    <Refusal error={save.error} />
    <Button type="submit" className="justify-self-start" disabled={save.isPending}>{save.isPending ? 'Saving…' : 'Save instructor'}</Button>
  </form>
}

function LeaveForm({ instructor, leave, onDone, onClose }: { instructor: Instructor; leave?: Leave; onDone: (result: components['schemas']['LeaveRecorded']) => void; onClose: () => void }) {
  const [initial] = useState({ from: leave ? ist(leave.starts_at) : '', to: leave ? ist(leave.ends_at) : '', reason: leave?.reason ?? '' })
  const [values, setValues] = useState(initial)
  const id = instructor.id
  const save = useChange(() => {
    const body = { starts_at: `${values.from}:00+05:30`, ends_at: `${values.to}:00+05:30`, reason: values.reason }
    return leave ? unwrap(api.PUT('/api/instructors/{id}/leave/{leave_id}', { params: { path: { id, leave_id: leave.id } }, body }))
      : unwrap(api.POST('/api/instructors/{id}/leave', { params: { path: { id } }, body }))
  }, { onSuccess: onDone })
  return <form className="grid max-w-2xl items-start gap-3 sm:grid-cols-2" onSubmit={(event) => { event.preventDefault(); if (!save.isPending) save.mutate() }}>
    <UnsavedChanges when={JSON.stringify(values) !== JSON.stringify(initial) && !save.isPending && !save.isSuccess} />
    <Field label="From (IST)" error={named(save.error, 'starts_at')}>{(control) => <Input {...control} type="datetime-local" required value={values.from} onChange={(event) => setValues({ ...values, from: event.target.value })} />}</Field>
    <Field label="To (IST)" error={named(save.error, 'ends_at')}>{(control) => <Input {...control} type="datetime-local" required min={values.from} value={values.to} onChange={(event) => setValues({ ...values, to: event.target.value })} />}</Field>
    <Field label="Reason (optional)" className="sm:col-span-2">{(control) => <Input {...control} value={values.reason} onChange={(event) => setValues({ ...values, reason: event.target.value })} />}</Field>
    <p className="sm:col-span-2">If this affects lessons today, we prepare replacements for you to approve. Lessons on later days stay confirmed, and we list them here to change one by one.</p>
    <div className="grid justify-items-start gap-2 sm:col-span-2"><Refusal error={save.error} />
      <div className="flex flex-wrap gap-2"><Button type="submit" disabled={save.isPending}>{save.isPending ? 'Saving…' : leave ? 'Save leave' : 'Record leave'}</Button>
        {leave && <Button type="button" variant="outline" disabled={save.isPending} onClick={onClose}>Cancel</Button>}</div></div>
  </form>
}

/** Booked lessons this instructor can't teach now, by day. Only today's can be given to a plan. */
function Conflicts({ instructor, date, leaveId }: { instructor: Instructor; date: string; leaveId: string }) {
  const navigate = useNavigate()
  const day = useDay('')
  const prepare = useChange((id: string) => unwrap(api.POST('/api/instructors/{id}/leave/{leave_id}/prepare-today', { params: { path: { id: instructor.id, leave_id: id } } })), {
    onSuccess: ({ recovery_plan_id: plan }) => { if (plan) void navigate(`/office/recovery-plans/${plan}`, { state: { back: instructor.name } }) },
  })
  const today = day.data && isoDay(day.data.now)
  const asked = instructor.leave.find((row) => row.id === leaveId)
  const lessons = instructor.affected_lessons
  const dates = [...new Set(lessons.map((row) => isoDay(row.starts_at)))].sort((a, b) => Number(b === date) - Number(a === date) || a.localeCompare(b))
  return <Section id="conflicts" title={lessons.length ? `${count(lessons.length, 'booked lesson')} to rearrange` : 'Affected lessons'}>
    {asked && <p>Leave: {leaveText(asked)}</p>}
    {leaveId && !asked && <p>That leave is no longer recorded.</p>}
    {date && !dates.includes(date) && <p>Nothing is affected on {longDay(noon(date))} any more.</p>}
    {lessons.length === 0 ? <p>Every booked lesson fits {instructor.name}’s shifts and leave.</p> : <p>These lessons stay confirmed until you change them.</p>}
    {prepare.data && !prepare.data.recovery_plan_id && <p role="status">No lesson today needs a replacement any more.</p>}
    <Refusal error={prepare.error} />
    {dates.map((value) => {
      const rows = lessons.filter((row) => isoDay(row.starts_at) === value)
      const leave = value === today && instructor.leave.find((item) => rows.some((row) => overlaps(row, item)))
      return <div key={value} className="grid gap-2"><h3>{value === today ? 'Today, ' : ''}{longDay(noon(value))}</h3>
        {leave && <Button className="justify-self-start" disabled={prepare.isPending} onClick={() => prepare.mutate(leave.id)}>{prepare.isPending ? 'Preparing…' : 'Prepare replacements for today'}</Button>}
        <Rows>{rows.map((row) => <li key={row.id}><TaskLink back={instructor.name} id={`conflict-${row.id}`} to={lessonPath(row.id, value)} className={rowLink}>
          <span>{clockTime(row.starts_at)} · {row.learner.name}{!instructor.leave.some((item) => overlaps(row, item)) && <span className="text-muted-foreground"> · outside their shifts</span>}</span><RowArrow /></TaskLink></li>)}</Rows></div>
    })}
  </Section>
}

function Hours({ instructor }: { instructor: Instructor }) {
  const [params, update] = useQueryState()
  const asked = params.get('month')
  const month = isMonth(asked) ? asked : ''
  const query = useQuery({ queryKey: ['office-instructor-hours', month], queryFn: () => unwrap(api.GET('/api/instructors/hours', { params: { query: month ? { month } : {} } })) })
  return <Section id="hours" title="Hours and pay">
    <MonthInput value={month || query.data?.month || ''} onChange={(value) => update({ month: value })} />
    <Loaded query={query} what="hours">{(data) => {
      const own = data.instructors.find((row) => row.instructor.id === instructor.id)
      return own ? <HoursStatement data={own} /> : <p>No hours for this month.</p>
    }}</Loaded>
    <Link className="justify-self-start text-primary underline" to="/office/business?view=pay&period=month">Pay for all instructors</Link>
  </Section>
}

function Overview({ instructor }: { instructor: Instructor }) {
  const day = useDay('')
  const now = day.data ? Date.parse(day.data.now) : null
  const next = now === null ? undefined : [...instructor.leave].sort((a, b) => a.starts_at.localeCompare(b.starts_at)).find((row) => Date.parse(row.ends_at) > now)
  return <div className="grid items-start gap-6 lg:grid-cols-2">
    <Facts facts={[
      ['Shift now', instructor.on_shift_now ? 'On shift' : 'Off shift'],
      ['Teaches', instructor.vehicle_types.map(capital).join(' and ')],
      ['Next leave', now === null ? day.isError ? 'Couldn’t check' : 'Checking…' : next ? leaveText(next) : 'None recorded'],
      ['Weekly shifts', instructor.shifts.length ? [...instructor.shifts].sort((a, b) => a.weekday - b.weekday || a.start_time.localeCompare(b.start_time)).map((row, index) =>
        <span key={index} className="block">{days[row.weekday]} {row.start_time.slice(0, 5)}–{row.end_time.slice(0, 5)}{row.break_start && `, break ${row.break_start.slice(0, 5)}–${row.break_end?.slice(0, 5)}`}</span>) : 'None'],
    ]} />
    <Section id="today-title" title={`Today (${instructor.todays_lessons.length})`}>
      {instructor.todays_lessons.length === 0 ? <p>No lessons today.</p> : <Rows>{instructor.todays_lessons.map((row) => <li key={row.id}>
        <TaskLink back={instructor.name} id={`today-${row.id}`} to={lessonPath(row.id, isoDay(row.starts_at))} className={rowLink}>{clockTime(row.starts_at)} · {row.learner.name}<RowArrow /></TaskLink></li>)}</Rows>}
    </Section>
  </div>
}

type Task = '' | 'leave' | 'conflicts' | 'profile' | 'hours'

function Record({ instructor }: { instructor: Instructor }) {
  const navigate = useNavigate()
  const arrived = useTaskState()?.done === 'created'
  const [params, update] = useQueryState()
  const task = oneOf<Task>(params.get('task'), ['leave', 'conflicts', 'profile', 'hours'], '')
  const [done, setDone] = useState('')
  const [round, setRound] = useState(0)
  const date = params.get('date')
  const leaveId = params.get('leave') ?? ''
  const affected = instructor.affected_lessons.length
  const editing = task === 'leave' ? instructor.leave.find((row) => row.id === leaveId) : undefined
  const saved = (text: string, count: number) => {
    setDone(text)
    setRound((current) => current + 1)
    update({ task: count > 0 ? 'conflicts' : null, leave: null, date: null })
  }
  return <>
    {arrived && !done && <Outcome title="Instructor added" />}
    {done && <Outcome key={round} title={done} />}
    <Choices label="Task" value={task} onChange={(value) => { setDone(''); update({ task: value, leave: null, date: null }, { push: true }) }}
      options={[['', 'Overview'], ['leave', 'Record leave'], ['conflicts', `Affected lessons (${affected})`], ['profile', 'Edit details and shifts'], ['hours', 'View hours']]} />
    {task !== 'conflicts' && affected > 0 && <Notice tone="warning"><p><b>{count(affected, 'booked lesson')}</b> no longer {affected === 1 ? 'fits' : 'fit'} {instructor.name}’s shifts or leave.</p>
      <Button variant="outline" className="justify-self-start" onClick={() => { setDone(''); update({ task: 'conflicts' }, { push: true }) }}>See affected lessons</Button></Notice>}
    {task === '' && <Overview instructor={instructor} />}
    {task === 'conflicts' && <Conflicts instructor={instructor} date={isDate(date) ? date : ''} leaveId={leaveId} />}
    {task === 'profile' && <Profile instructor={instructor} onSaved={(result) => saved('Instructor saved', result.affected_lessons.length)} />}
    {task === 'hours' && <Hours instructor={instructor} />}
    {task === 'leave' && <>
      <Section id="leave" title={editing ? 'Edit leave' : 'Record leave'}>
        <LeaveForm key={editing?.id ?? 'new'} instructor={instructor} leave={editing} onClose={() => update({ leave: null })} onDone={(result) => {
          if (result.recovery_plan_id) void navigate(`/office/recovery-plans/${result.recovery_plan_id}`, { state: { back: instructor.name, committed: true } })
          else saved('Leave saved', result.affected_lessons.length)
        }} />
      </Section>
      <Section id="recorded-leave" title={`Recorded leave (${instructor.leave.length})`}>
        {instructor.leave.length === 0 ? <p>None.</p> : <ul className="divide-y border-y">{instructor.leave.toSorted((a, b) => b.starts_at.localeCompare(a.starts_at)).map((row) => <li key={row.id} className="flex flex-wrap items-center justify-between gap-2 py-1">
          <span>{leaveText(row)}</span>{row.id !== leaveId && <Button variant="ghost" onClick={() => { setDone(''); update({ leave: row.id }) }}>Edit<span className="sr-only"> leave from {dayAndTime(row.starts_at)}</span></Button>}</li>)}</ul>}
      </Section>
    </>}
  </>
}

const back = <BackLink to="/office/people?view=instructors" label="People" />

export function InstructorPage() {
  const { instructorId = '' } = useParams()
  const query = useQuery({
    queryKey: ['instructors', instructorId],
    queryFn: () => unwrap(api.GET('/api/instructors/{id}', { params: { path: { id: instructorId } } })), refetchInterval: 15_000,
  })
  return <div className="mx-auto grid max-w-5xl gap-5">
    <PageHeader back={back} title={query.data?.name ?? 'Instructor'} context={query.data && 'Instructor'} actions={query.data && <CallLink name={query.data.name} phone={query.data.phone} />} />
    <Loaded query={query} what="this instructor">{(data) => <Record key={data.id} instructor={data} />}</Loaded>
  </div>
}

export function NewInstructor() {
  const navigate = useNavigate()
  return <div className="mx-auto grid max-w-5xl gap-5">
    <PageHeader back={back} title="Add instructor" />
    <Profile onSaved={(result) => void navigate(`/office/instructors/${result.id}`, { replace: true, state: { committed: true, done: 'created' } })} />
  </div>
}
