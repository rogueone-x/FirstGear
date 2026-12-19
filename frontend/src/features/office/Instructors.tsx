import { Card } from '@/shared/ui/card'
import { Badge } from '@/shared/ui/badge'
import { ErrorMessage, Loading } from '@/shared/ui/feedback'
import { Button } from '@/shared/ui/button'
import { Label } from '@/shared/ui/label'
import { NativeSelect } from '@/shared/ui/native-select'
import { Input } from '@/shared/ui/input'
import { Checkbox } from '@/shared/ui/checkbox'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useId, useState } from 'react'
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
  const shiftId = useId()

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

  return (
    <Card asChild className="grid gap-6 p-4 sm:p-5"><section aria-label={instructor?.name ?? 'New instructor'}>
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
        <Label>Name<Input required value={name}
          onChange={(event) => setName(event.target.value)} /></Label>
        <Label>Phone<Input value={phone}
          onChange={(event) => setPhone(event.target.value)} /></Label>
        <Label>Hourly rate (paise)<Input type="number" min="0"
          value={rate} onChange={(event) => setRate(Number(event.target.value))} /></Label>
        <Label className="flex gap-2"><Checkbox checked={isWoman}
          onCheckedChange={(checked) => setIsWoman(checked === true)} /> Woman instructor</Label>
        <fieldset>
          <legend className="font-semibold">Vehicle types taught</legend>
          {(['car', 'scooter'] as const).map((type) => (
            <Label key={type} className="mr-4 inline-flex gap-2">
              <Checkbox checked={types.includes(type)} onCheckedChange={(checked) =>
                setTypes(checked === true ? [...types, type] : types.filter((item) => item !== type))} />
              {type}
            </Label>
          ))}
        </fieldset>
        <fieldset className="space-y-3">
          <legend className="font-semibold">Weekly shifts and breaks (local time)</legend>
          {shifts.map((shift, index) => (
            <div key={index} className="flex flex-wrap items-end gap-2 rounded-md border p-3">
              <div className="grid gap-2">
                <Label htmlFor={`${shiftId}-${index}`}>Day</Label>
                <NativeSelect id={`${shiftId}-${index}`} value={shift.weekday}
                  onChange={(event) => setShifts(shifts.map((item, i) => i === index
                    ? { ...item, weekday: Number(event.target.value) } : item))}>
                  {days.map((day, i) => <option key={day} value={i}>{day}</option>)}
                </NativeSelect>
              </div>
              {(['start_time', 'end_time', 'break_start', 'break_end'] as const).map((field) =>
                <Label key={field}>{field.replace('_', ' ')}<Input
                  type="time" required={field === 'start_time' || field === 'end_time'}
                  value={shift[field] ?? ''} onChange={(event) =>
                    setShifts(shifts.map((item, i) => i === index
                      ? { ...item, [field]: event.target.value || null } : item))} /></Label>)}
              <Button type="button" variant="link" onClick={() =>
                setShifts(shifts.filter((_, i) => i !== index))}>Remove shift</Button>
            </div>
          ))}
          <Button type="button" variant="outline" onClick={() =>
            setShifts([...shifts, { weekday: 0, start_time: '06:00', end_time: '14:00' }])}>
            Add shift
          </Button>
        </fieldset>
        <Button disabled={busy} type="submit">
          Save instructor
        </Button>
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
            <Button variant="link" type="button" onClick={() => {
              setEditingLeave(item.id)
              setLeaveStart(localInput(item.starts_at))
              setLeaveEnd(localInput(item.ends_at))
              setReason(item.reason ?? '')
            }}>Edit</Button>
          </li>)}</ul>
          : <p>No leave recorded.</p>}
        {editingLeave && <Button type="button" variant="link" onClick={() => {
          setEditingLeave(null); setLeaveStart(''); setLeaveEnd(''); setReason('')
        }}>Add new leave instead</Button>}
        <div className="flex flex-wrap gap-3">
          <Label>From<Input type="datetime-local" required value={leaveStart}
            onChange={(event) => setLeaveStart(event.target.value)} /></Label>
          <Label>To<Input type="datetime-local" required value={leaveEnd}
            onChange={(event) => setLeaveEnd(event.target.value)} /></Label>
          <Label>Reason<Input value={reason}
            onChange={(event) => setReason(event.target.value)} /></Label>
        </div>
        <Button disabled={busy} variant="outline">
          {editingLeave ? 'Save leave' : 'Add leave'}
        </Button>
      </form>}
      {error && <ErrorMessage className="text-destructive">{error}</ErrorMessage>}
      {affected.length > 0 && <div role="alert" className="rounded-md border border-destructive p-4">
        <h3 className="font-semibold">Warning: confirmed lessons clash with this change</h3>
        <p>These lessons remain confirmed. Please arrange them with the learners.</p>
        <ul>{affected.map((lesson) => <li key={lesson.id}>
          {lesson.learner.name} · {time(lesson.starts_at)}–{time(lesson.ends_at)}
        </li>)}</ul>
      </div>}
    </section></Card>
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
    <div className="mx-auto max-w-6xl space-y-6">
      <h1>Instructors</h1>
      <Label>Hours for month
        <Input type="month"
          value={month || hours.data?.month || ''}
          onChange={(event) => setMonth(event.target.value)} />
      </Label>
      {hours.isPending && <Loading>Loading instructor hours…</Loading>}
      {hours.isError && <ErrorMessage>Could not load instructor hours.</ErrorMessage>}
      {query.isPending && <Loading>Loading instructors…</Loading>}
      {query.isError && <ErrorMessage>Could not load instructors.</ErrorMessage>}
        <div className="grid items-start gap-6 md:grid-cols-[minmax(14rem,1fr)_2fr]">
        <nav className="space-y-2" aria-label="Instructors">
          {instructors.map((instructor) => <Button key={instructor.id} type="button"
            onClick={() => setSelected(instructor.id)}
            variant="outline" aria-pressed={selected === instructor.id}
            className="grid w-full justify-items-start p-3 text-left aria-pressed:border-primary">
            <span className="flex flex-wrap items-center gap-2"><strong>{instructor.name}</strong><Badge variant="secondary">{instructor.on_shift_now ? 'On shift' : 'Off shift'}</Badge></span>
            <small className="block">{instructor.todays_lessons.length} lessons today</small>
            <small className="block">Hours this month: {
              (hours.data?.instructors.find((row) => row.instructor.id === instructor.id)?.minutes ?? 0) / 60
            }</small>
          </Button>)}
          <Button type="button" variant="outline"
            onClick={() => setSelected(null)}>Add instructor</Button>
        </nav>
        <Editor key={selected ?? 'new'} instructor={chosen} onSaved={(result) => setSelected(result.id)} />
      </div>
      {hours.data && <section className="space-y-4" aria-label="Monthly instructor pay">
        <h2 className="text-xl font-semibold">Monthly hours and pay</h2>
        {hours.data.instructors.map((row) => <HoursSummary key={row.instructor.id} data={row} />)}
      </section>}
    </div>
  )
}
