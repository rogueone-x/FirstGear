import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useNavigate } from 'react-router'
import { HoursSummary } from '@/features/instructor/Hours'
import { api, ApiError, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { useToken } from '@/shared/session'

type Instructor = components['schemas']['Instructor']
type LeaveRecorded = components['schemas']['LeaveRecorded']
type Shift = components['schemas']['ShiftInput']
type VehicleType = components['schemas']['InstructorInput']['vehicle_types'][number]

const days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
const time = (value: string) => new Intl.DateTimeFormat('en-IN', {
  timeZone: 'Asia/Kolkata', dateStyle: 'medium', timeStyle: 'short',
}).format(new Date(value))
const localInput = (value: string) => {
  const parts = new Intl.DateTimeFormat('en-GB', {
    timeZone: 'Asia/Kolkata', year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
  }).formatToParts(new Date(value))
  const part = (type: string) => parts.find((item) => item.type === type)?.value ?? ''
  return `${part('year')}-${part('month')}-${part('day')}T${part('hour')}:${part('minute')}`
}

function Editor({ instructor, onSaved }: {
  instructor?: Instructor
  onSaved: (result: Instructor) => void
}) {
  const [name, setName] = useState(instructor?.name ?? '')
  const [phone, setPhone] = useState(instructor?.phone ?? '')
  const [rate, setRate] = useState(instructor?.hourly_rate_paise ?? 0)
  const [isWoman, setIsWoman] = useState(instructor?.is_woman ?? false)
  const [types, setTypes] = useState<VehicleType[]>(instructor?.vehicle_types as VehicleType[] ?? [])
  const [shifts, setShifts] = useState<Shift[]>(instructor?.shifts.map((shift) => ({
    weekday: shift.weekday, start_time: shift.start_time.slice(0, 5),
    end_time: shift.end_time.slice(0, 5),
    break_start: shift.break_start?.slice(0, 5) ?? null,
    break_end: shift.break_end?.slice(0, 5) ?? null,
  })) ?? [])
  const [leaveStart, setLeaveStart] = useState('')
  const [leaveEnd, setLeaveEnd] = useState('')
  const [reason, setReason] = useState('')
  const [editingLeave, setEditingLeave] = useState<string | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [affected, setAffected] = useState<Instructor['affected_lessons']>([])
  const queryClient = useQueryClient()
  const navigate = useNavigate()

  /** Leave that affects today's lessons opens their Recovery Plan. */
  async function saveLeave(save: () => Promise<LeaveRecorded>) {
    const { recovery_plan_id: planId, ...result } = await save()
    if (planId) {
      await queryClient.invalidateQueries({ queryKey: ['recovery-plan', planId] })
      void navigate(`/office/recovery-plans/${planId}`)
    }
    return result
  }

  async function run(action: () => Promise<Instructor>) {
    setBusy(true)
    setError('')
    try {
      const result = await action()
      setAffected(result.affected_lessons)
        onSaved(result)
        await queryClient.invalidateQueries({ queryKey: ['instructors'] })
        await queryClient.invalidateQueries({ queryKey: ['office-instructor-hours'] })
    } catch (failure) {
      setError(failure instanceof ApiError
        ? `${failure.message}${failure.field ? ` (${failure.field})` : ''}`
        : 'Could not save. Please try again.')
    } finally {
      setBusy(false)
    }
  }

  const fields = 'w-full rounded-md border bg-background px-3 py-2'
  return (
    <section className="space-y-6 rounded-lg border bg-card p-5" aria-label={instructor?.name ?? 'New instructor'}>
      <h2 className="text-xl font-semibold">{instructor?.name ?? 'New instructor'}</h2>
      {instructor && (
        <div>
          <p>{instructor.on_shift_now ? 'On shift now' : 'Off shift now'}</p>
          <h3 className="mt-3 font-semibold">Today's lessons</h3>
          {instructor.todays_lessons.length
            ? <ul>{instructor.todays_lessons.map((lesson) =>
              <li key={lesson.id}>{time(lesson.starts_at)} · {lesson.learner.name}</li>)}</ul>
            : <p>No lessons today.</p>}
        </div>
      )}
      <form className="space-y-4" onSubmit={(event) => {
        event.preventDefault()
        const body = {
          name, phone, is_woman: isWoman, vehicle_types: types,
          hourly_rate_paise: rate, shifts: shifts.map((shift) => ({
            ...shift,
            break_start: shift.break_start || null, break_end: shift.break_end || null,
          })),
        }
        void run(() => instructor
          ? unwrap(api.PUT('/api/instructors/{id}', { params: { path: { id: instructor.id } }, body }))
          : unwrap(api.POST('/api/instructors', { body })))
      }}>
        <label className="block">Name<input className={fields} required value={name}
          onChange={(event) => setName(event.target.value)} /></label>
        <label className="block">Phone<input className={fields} value={phone}
          onChange={(event) => setPhone(event.target.value)} /></label>
        <label className="block">Hourly rate (paise)<input className={fields} type="number" min="0"
          value={rate} onChange={(event) => setRate(Number(event.target.value))} /></label>
        <label className="flex gap-2"><input type="checkbox" checked={isWoman}
          onChange={(event) => setIsWoman(event.target.checked)} /> Woman instructor</label>
        <fieldset>
          <legend className="font-semibold">Vehicle types taught</legend>
          {(['car', 'scooter'] as const).map((type) => (
            <label key={type} className="mr-4 inline-flex gap-2">
              <input type="checkbox" checked={types.includes(type)} onChange={(event) =>
                setTypes(event.target.checked ? [...types, type] : types.filter((item) => item !== type))} />
              {type}
            </label>
          ))}
        </fieldset>
        <fieldset className="space-y-3">
          <legend className="font-semibold">Weekly shifts and breaks (local time)</legend>
          {shifts.map((shift, index) => (
            <div key={index} className="flex flex-wrap items-end gap-2 rounded-md border p-3">
              <label>Day<select className={fields} value={shift.weekday} onChange={(event) =>
                setShifts(shifts.map((item, i) => i === index
                  ? { ...item, weekday: Number(event.target.value) } : item))}>
                {days.map((day, i) => <option key={day} value={i}>{day}</option>)}
              </select></label>
              {(['start_time', 'end_time', 'break_start', 'break_end'] as const).map((field) =>
                <label key={field}>{field.replace('_', ' ')}<input className={fields}
                  type="time" required={field === 'start_time' || field === 'end_time'}
                  value={shift[field] ?? ''} onChange={(event) =>
                    setShifts(shifts.map((item, i) => i === index
                      ? { ...item, [field]: event.target.value || null } : item))} /></label>)}
              <button type="button" className="underline" onClick={() =>
                setShifts(shifts.filter((_, i) => i !== index))}>Remove shift</button>
            </div>
          ))}
          <button type="button" className="rounded-md border px-3 py-2" onClick={() =>
            setShifts([...shifts, { weekday: 0, start_time: '06:00', end_time: '14:00' }])}>
            Add shift
          </button>
        </fieldset>
        <button disabled={busy} className="rounded-md bg-primary px-4 py-2 text-primary-foreground">
          Save instructor
        </button>
      </form>
      {instructor && <form className="space-y-3 border-t pt-4" onSubmit={(event) => {
        event.preventDefault()
        const body = {
          starts_at: `${leaveStart}:00+05:30`, ends_at: `${leaveEnd}:00+05:30`, reason,
        }
        void run(() => saveLeave(() => editingLeave
          ? unwrap(api.PUT('/api/instructors/{id}/leave/{leave_id}', {
            params: { path: { id: instructor.id, leave_id: editingLeave } }, body,
          }))
          : unwrap(api.POST('/api/instructors/{id}/leave', {
            params: { path: { id: instructor.id } }, body,
          }))))
      }}>
        <h3 className="font-semibold">Leave</h3>
        {instructor.leave.length ? <ul>{instructor.leave.map((item) =>
          <li key={item.id}>{time(item.starts_at)}–{time(item.ends_at)} · {item.reason}{' '}
            <button className="underline" type="button" onClick={() => {
              setEditingLeave(item.id)
              setLeaveStart(localInput(item.starts_at))
              setLeaveEnd(localInput(item.ends_at))
              setReason(item.reason ?? '')
            }}>Edit</button>
          </li>)}</ul>
          : <p>No leave recorded.</p>}
        {editingLeave && <button type="button" className="underline" onClick={() => {
          setEditingLeave(null); setLeaveStart(''); setLeaveEnd(''); setReason('')
        }}>Add new leave instead</button>}
        <div className="flex flex-wrap gap-3">
          <label>From<input className={fields} type="datetime-local" required value={leaveStart}
            onChange={(event) => setLeaveStart(event.target.value)} /></label>
          <label>To<input className={fields} type="datetime-local" required value={leaveEnd}
            onChange={(event) => setLeaveEnd(event.target.value)} /></label>
          <label>Reason<input className={fields} value={reason}
            onChange={(event) => setReason(event.target.value)} /></label>
        </div>
        <button disabled={busy} className="rounded-md border px-4 py-2">
          {editingLeave ? 'Save leave' : 'Add leave'}
        </button>
      </form>}
      {error && <p role="alert" className="text-destructive">{error}</p>}
      {affected.length > 0 && <div role="alert" className="rounded-md border border-amber-500 p-4">
        <h3 className="font-semibold">Warning: confirmed lessons clash with this change</h3>
        <p>These lessons remain confirmed. Please arrange them with the learners.</p>
        <ul>{affected.map((lesson) => <li key={lesson.id}>
          {lesson.learner.name} · {time(lesson.starts_at)}–{time(lesson.ends_at)}
        </li>)}</ul>
      </div>}
    </section>
  )
}

export function Instructors() {
  const token = useToken()
  const [selected, setSelected] = useState<string | null>(null)
  const [month, setMonth] = useState('')
  const query = useQuery({
    queryKey: ['instructors', token],
    queryFn: () => unwrap(api.GET('/api/instructors')),
    enabled: token !== null,
    refetchInterval: 15_000,
  })
  const instructors = query.data ?? []
  const hours = useQuery({
    queryKey: ['office-instructor-hours', token, month],
    queryFn: () => unwrap(api.GET('/api/instructors/hours', {
      params: { query: month ? { month } : {} },
    })),
    enabled: token !== null,
  })
  const chosen = instructors.find((item) => item.id === selected)
  return (
    <main className="mx-auto max-w-6xl space-y-6 p-6">
      <h1 className="text-2xl font-bold">Instructors</h1>
      <label className="block">Hours for month
        <input className="ml-2 rounded-md border bg-background p-2" type="month"
          value={month || hours.data?.month || ''}
          onChange={(event) => setMonth(event.target.value)} />
      </label>
      {hours.isPending && <p role="status">Loading instructor hours…</p>}
      {hours.isError && <p role="alert">Could not load instructor hours.</p>}
      {query.isPending && <p role="status">Loading instructors…</p>}
      {query.isError && <p role="alert">Could not load instructors.</p>}
      <div className="grid gap-6 md:grid-cols-[minmax(15rem,1fr)_2fr]">
        <nav className="space-y-2" aria-label="Instructors">
          {instructors.map((instructor) => <button key={instructor.id} type="button"
            onClick={() => setSelected(instructor.id)}
            className="block w-full rounded-md border bg-card p-3 text-left">
            <strong>{instructor.name}</strong> · {instructor.on_shift_now ? 'On shift' : 'Off shift'}
            <small className="block">{instructor.todays_lessons.length} lessons today</small>
            <small className="block">Hours this month: {
              (hours.data?.instructors.find((row) => row.instructor.id === instructor.id)?.minutes ?? 0) / 60
            }</small>
          </button>)}
          <button type="button" className="rounded-md border px-3 py-2"
            onClick={() => setSelected(null)}>Add instructor</button>
        </nav>
        <Editor key={selected ?? 'new'} instructor={chosen} onSaved={(result) => setSelected(result.id)} />
      </div>
      {hours.data && <section className="space-y-4" aria-label="Monthly instructor pay">
        <h2 className="text-xl font-semibold">Monthly hours and pay</h2>
        {hours.data.instructors.map((row) => <HoursSummary key={row.instructor.id} data={row} />)}
      </section>}
    </main>
  )
}
