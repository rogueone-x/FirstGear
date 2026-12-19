import { Card } from '@/shared/ui/card'
import { Badge } from '@/shared/ui/badge'
import { CarFront, ChevronRight } from 'lucide-react'
import { ErrorMessage, Loading } from '@/shared/ui/feedback'
import { Button } from '@/shared/ui/button'
import { Label } from '@/shared/ui/label'
import { NativeSelect } from '@/shared/ui/native-select'
import { Input } from '@/shared/ui/input'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useId, useState } from 'react'
import { Link, useParams } from 'react-router'
import { api, ApiError, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { useToken } from '@/shared/session'

type Vehicle = components['schemas']['Vehicle']
type Fine = components['schemas']['Fine']
type Kind = keyof Vehicle['due_dates']
const kinds: Kind[] = ['insurance', 'rc', 'puc', 'permit', 'service']
const label = (kind: Kind | ExpenseKind) => kind === 'rc' || kind === 'puc' ? kind.toUpperCase()
  : kind[0].toUpperCase() + kind.slice(1)
const date = (value: string) => new Intl.DateTimeFormat('en-IN', {
  dateStyle: 'medium', timeZone: 'Asia/Kolkata',
}).format(new Date(`${value}T12:00:00+05:30`))
const time = (value: string) => new Intl.DateTimeFormat('en-IN', {
  dateStyle: 'medium', timeStyle: 'short', timeZone: 'Asia/Kolkata',
}).format(new Date(value))
const money = (paise: number) => new Intl.NumberFormat('en-IN', {
  style: 'currency', currency: 'INR',
}).format(paise / 100)
type ExpenseKind = 'fuel' | 'repair' | 'insurance' | 'service'
const expenseKinds: ExpenseKind[] = ['fuel', 'repair', 'insurance', 'service']
const paiseFromRupees = (value: string) => {
  const match = /^(\d+)(?:\.(\d{1,2}))?$/.exec(value)
  return match ? Number(match[1]) * 100 + Number((match[2] ?? '').padEnd(2, '0')) : 0
}

function FineReview({ fine, vehicle, onSaved }: {
  fine: Fine, vehicle: Vehicle, onSaved: () => Promise<void>
}) {
  const formId = useId()
  const [mode, setMode] = useState<'lesson' | 'note'>(fine.suggested_lesson ? 'lesson' : 'note')
  const [lessonId, setLessonId] = useState(fine.suggested_lesson?.id ?? '')
  const [note, setNote] = useState('')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  async function confirm(event: React.FormEvent) {
    event.preventDefault()
    setError('')
    setSaving(true)
    try {
      await unwrap(api.POST('/api/fines/{id}/confirm', {
        params: { path: { id: fine.id } },
        body: mode === 'lesson' ? { lesson_id: Number(lessonId) } : { responsible_note: note },
      }))
      await onSaved()
    } catch (failure) {
      setError(failure instanceof ApiError ? failure.message : 'Could not confirm the fine. Try again.')
    } finally {
      setSaving(false)
    }
  }

  const choices = vehicle.lessons
  return <form onSubmit={(event) => { void confirm(event) }} className="mt-2 space-y-3 border-l-2 pl-4">
    <p>Not confirmed — nobody is recorded as responsible yet.</p>
    <p>{fine.suggested_lesson
      ? <>Suggested: {fine.suggested_lesson.learner.name} with {fine.suggested_lesson.instructor.name},
        {' '}{time(fine.suggested_lesson.starts_at)}
        {fine.suggested_lesson.pickup_starts_at
          ? ` (pick-up from ${time(fine.suggested_lesson.pickup_starts_at)})` : ''}.</>
      : 'No lesson matches this vehicle and time.'}</p>
    <div className="grid gap-2">
      <Label htmlFor={`${formId}-mode`}>Who had the vehicle?</Label>
      <NativeSelect id={`${formId}-mode`} value={mode} onChange={(event) => setMode(event.target.value as 'lesson' | 'note')}>
        <option value="lesson">A lesson (confirm or correct)</option>
        <option value="note">Someone else (enter a note)</option>
      </NativeSelect>
    </div>
    {mode === 'lesson'
      ? <div className="grid gap-2">
        <Label htmlFor={`${formId}-lesson`}>Lesson</Label>
        <NativeSelect id={`${formId}-lesson`} required value={lessonId} onChange={(event) => setLessonId(event.target.value)}>
          <option value="">Choose a lesson</option>
          {choices.map((lesson) => <option key={lesson.id} value={lesson.id}>
            {time(lesson.starts_at)} · {lesson.learner.name} with {lesson.instructor.name}
          </option>)}
        </NativeSelect>
      </div>
      : <Label>Who had the vehicle?
        <Input required value={note} onChange={(event) => setNote(event.target.value)} />
      </Label>}
    <Button disabled={saving || (mode === 'lesson' ? !lessonId : !note.trim())}
      type="submit">
      Confirm responsibility
    </Button>
    {error && <ErrorMessage className="text-destructive">{error}</ErrorMessage>}
  </form>
}

export function Vehicles() {
  const token = useToken()
  const query = useQuery({
    queryKey: ['vehicles', token],
    queryFn: () => unwrap(api.GET('/api/vehicles')),
    enabled: token !== null,
    refetchInterval: 15_000,
  })
  return <div className="mx-auto max-w-5xl space-y-5">
    <h1>Vehicles</h1>
    {query.isPending && <Loading>Loading vehicles…</Loading>}
    {query.isError && <ErrorMessage>Could not load vehicles. Try again.</ErrorMessage>}
    {query.data?.length === 0 && <p>No vehicles recorded yet.</p>}
    <ul className="grid gap-3 md:grid-cols-2">
      {query.data?.map((vehicle) => <Card asChild key={vehicle.id} className="grid gap-3 p-4 sm:p-5"><li>
        <Link className="flex min-h-11 items-center gap-2 text-base font-semibold hover:underline" to={`/office/vehicles/${vehicle.id}`}>
          <CarFront className="size-4" />{vehicle.name}<ChevronRight className="ml-auto size-4" />
        </Link>
        <p>{vehicle.type === 'car' ? 'Car' : 'Scooter'} · {vehicle.registration}</p>
        <Badge variant={vehicle.out_of_service ? 'destructive' : 'secondary'}>{vehicle.out_of_service ? 'Out of service' : 'In service'}</Badge>
        <p>Next due: {vehicle.next_due ? date(vehicle.next_due) : 'No dates recorded'}</p>
        <p>Cost this month: {money(vehicle.cost_this_month_paise)}</p>
        <p>Breakdowns: {vehicle.breakdown_count}</p>
      </li></Card>)}
    </ul>
  </div>
}

export function VehiclePage() {
  const expenseTypeId = useId()
  const { vehicleId } = useParams()
  const token = useToken()
  const queryClient = useQueryClient()
  const [edits, setEdits] = useState<Partial<Record<Kind, string>>>({})
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const [expenseKind, setExpenseKind] = useState<ExpenseKind>('fuel')
  const [amount, setAmount] = useState('')
  const [spentOn, setSpentOn] = useState('')
  const [expenseError, setExpenseError] = useState('')
  const [expenseSaving, setExpenseSaving] = useState(false)
  const [fineTime, setFineTime] = useState('')
  const [fineAmount, setFineAmount] = useState('')
  const [reason, setReason] = useState('')
  const [fineError, setFineError] = useState('')
  const [fineSaving, setFineSaving] = useState(false)
  const query = useQuery({
    queryKey: ['vehicle', vehicleId, token],
    queryFn: () => unwrap(api.GET('/api/vehicles/{id}', { params: { path: { id: vehicleId! } } })),
    enabled: token !== null && !!vehicleId,
    refetchInterval: 15_000,
  })
  const vehicle = query.data

  async function refreshFines() {
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: ['vehicle', vehicleId] }),
      queryClient.invalidateQueries({ queryKey: ['vehicles'] }),
    ])
  }

  async function addFine(event: React.FormEvent) {
    event.preventDefault()
    if (!vehicle) return
    setFineError('')
    const amountPaise = paiseFromRupees(fineAmount)
    if (!Number.isSafeInteger(amountPaise) || amountPaise <= 0) {
      setFineError('Enter an amount greater than zero, with at most two decimal places.')
      return
    }
    setFineSaving(true)
    try {
      await unwrap(api.POST('/api/fines', {
        body: {
          vehicle_id: Number(vehicle.id), happened_at: `${fineTime}:00+05:30`,
          amount_paise: amountPaise, reason,
        },
      }))
      setFineTime('')
      setFineAmount('')
      setReason('')
      await refreshFines()
    } catch (failure) {
      setFineError(failure instanceof ApiError ? failure.message : 'Could not record the fine. Try again.')
    } finally {
      setFineSaving(false)
    }
  }

  async function save(event: React.FormEvent) {
    event.preventDefault()
    if (!vehicle) return
    setSaving(true)
    setError('')
    try {
      await unwrap(api.PUT('/api/vehicles/{id}', {
        params: { path: { id: vehicle.id } },
        body: { due_dates: edits },
      }))
      setEdits({})
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ['vehicle', vehicleId] }),
        queryClient.invalidateQueries({ queryKey: ['vehicles'] }),
        queryClient.invalidateQueries({ queryKey: ['attention'] }),
      ])
    } catch (failure) {
      setError(failure instanceof ApiError
        ? `${failure.message}${failure.field ? ` (${failure.field})` : ''}`
        : 'Could not save dates. Try again.')
    } finally {
      setSaving(false)
    }
  }

  async function addExpense(event: React.FormEvent) {
    event.preventDefault()
    if (!vehicle) return
    setExpenseError('')
    // Convert the decimal entered in rupees to whole paise without floating-point rounding.
    const paise = paiseFromRupees(amount)
    if (!Number.isSafeInteger(paise) || paise <= 0) {
      setExpenseError('Enter an amount greater than zero, with at most two decimal places.')
      return
    }
    setExpenseSaving(true)
    try {
      await unwrap(api.POST('/api/vehicles/{id}/expenses', {
        params: { path: { id: vehicle.id } },
        body: { kind: expenseKind, amount_paise: paise, spent_on: spentOn },
      }))
      setAmount('')
      setSpentOn('')
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ['vehicle', vehicleId] }),
        queryClient.invalidateQueries({ queryKey: ['vehicles'] }),
      ])
    } catch (failure) {
      setExpenseError(failure instanceof ApiError
        ? `${failure.message}${failure.field ? ` (${failure.field})` : ''}`
        : 'Could not record expense. Try again.')
    } finally {
      setExpenseSaving(false)
    }
  }

  return <div className="mx-auto max-w-5xl space-y-6">
    <Link to="/office/vehicles" className="underline">← All vehicles</Link>
    {query.isPending && <Loading>Loading vehicle…</Loading>}
    {query.isError && <ErrorMessage>Could not load vehicle. Try again.</ErrorMessage>}
    {vehicle && <>
      <header>
        <h1>{vehicle.name}</h1>
        <p>{vehicle.model} · {vehicle.registration} · {vehicle.out_of_service
          ? 'Out of service' : 'In service'}</p>
      </header>
      <Card asChild className="grid gap-3 p-4 sm:p-5"><section>
        <h2 className="text-xl font-semibold">Papers and service</h2>
        <form onSubmit={(event) => { void save(event) }} className="mt-4 space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            {kinds.map((kind) => <Label key={kind} className="block">
              <span className="font-medium">{label(kind)}</span>
              <span className="block text-sm">Current: {vehicle.due_dates[kind]
                ? date(vehicle.due_dates[kind]) : 'Not recorded'}</span>
              <Input type="date"
                aria-label={`Renew ${label(kind)}`} value={edits[kind] ?? ''}
                onChange={(event) => setEdits({ ...edits, [kind]: event.target.value })} />
            </Label>)}
          </div>
          <Button disabled={saving || !Object.values(edits).some(Boolean)}
            type="submit">
            Save renewed dates
          </Button>
          {error && <ErrorMessage className="text-destructive">{error}</ErrorMessage>}
        </form>
      </section></Card>
      <Card asChild className="grid gap-3 p-4 sm:p-5"><section>
        <h2 className="text-xl font-semibold">Expenses</h2>
        <form onSubmit={(event) => { void addExpense(event) }} className="mt-4 grid gap-3 sm:grid-cols-4">
          <div className="grid gap-2">
            <Label htmlFor={expenseTypeId}>Type</Label>
            <NativeSelect id={expenseTypeId}
              value={expenseKind} onChange={(event) => setExpenseKind(event.target.value as ExpenseKind)}>
              {expenseKinds.map((kind) => <option key={kind} value={kind}>{label(kind)}</option>)}
            </NativeSelect>
          </div>
          <Label>Amount (₹)
            <Input
              type="text" inputMode="decimal" required value={amount}
              onChange={(event) => setAmount(event.target.value)} />
          </Label>
          <Label>Date
            <Input
              type="date" required value={spentOn}
              onChange={(event) => setSpentOn(event.target.value)} />
          </Label>
          <Button disabled={expenseSaving}
            className="self-end">
            Record expense
          </Button>
          {expenseError && <ErrorMessage className="text-destructive sm:col-span-4">{expenseError}</ErrorMessage>}
        </form>
        {vehicle.expenses.length === 0
          ? <p className="mt-3">No expenses recorded yet.</p>
          : <ul className="mt-3 space-y-2">{vehicle.expenses.map((expense) =>
            <li key={expense.id}>{date(expense.spent_on)} · {label(expense.kind)} ·{' '}
              {money(expense.amount_paise)}</li>)}</ul>}
      </section></Card>
      <Card asChild className="grid gap-3 p-4 sm:p-5"><section>
        <h2 className="text-xl font-semibold">Breakdowns</h2>
        {vehicle.breakdowns.length === 0
          ? <p className="mt-3">No breakdowns recorded yet.</p>
          : <ul className="mt-3 space-y-2">{vehicle.breakdowns.map((breakdown) =>
            <li key={breakdown.id}>{time(breakdown.reported_at)} ·{' '}
              {breakdown.note || 'No note'} · {breakdown.returned_at
                ? `Returned ${time(breakdown.returned_at)}` : 'Out of service'}</li>)}</ul>}
      </section></Card>
      <Card asChild className="grid gap-3 p-4 sm:p-5"><section>
        <h2 className="text-xl font-semibold">Fines</h2>
        <form onSubmit={(event) => { void addFine(event) }} className="mt-4 grid gap-3 sm:grid-cols-4">
          <Label>Time (India)
            <Input type="datetime-local" required value={fineTime}
              onChange={(event) => setFineTime(event.target.value)} />
          </Label>
          <Label>Amount (₹)
            <Input type="text" inputMode="decimal" required value={fineAmount}
              onChange={(event) => setFineAmount(event.target.value)} />
          </Label>
          <Label>Reason
            <Input required value={reason} onChange={(event) => setReason(event.target.value)} />
          </Label>
          <Button disabled={fineSaving}
            className="self-end">
            Add a fine
          </Button>
          {fineError && <ErrorMessage className="text-destructive sm:col-span-4">{fineError}</ErrorMessage>}
        </form>
        {vehicle.fines.length === 0
          ? <p className="mt-3">No fines recorded yet.</p>
          : <ul className="mt-3 space-y-4">{vehicle.fines.map((fine) => <li key={fine.id} className="border-b pb-3">
            <p>{time(fine.happened_at)} · {money(fine.amount_paise)} · {fine.reason}</p>
            {fine.confirmed_at
              ? <p>Confirmed: {fine.lesson
                ? `${fine.lesson.learner.name} with ${fine.lesson.instructor.name}`
                : fine.responsible_note}</p>
              : <FineReview fine={fine} vehicle={vehicle} onSaved={refreshFines} />}
          </li>)}</ul>}
      </section></Card>
      <Card asChild className="grid gap-3 p-4 sm:p-5"><section>
        <h2 className="text-xl font-semibold">Who used it and when</h2>
        {vehicle.lessons.length === 0
          ? <p className="mt-3">No lessons in this vehicle yet.</p>
          : <ul className="mt-3 space-y-2">{vehicle.lessons.map((lesson) =>
            <li key={lesson.id} className="border-b pb-2">
              {time(lesson.starts_at)}–{time(lesson.ends_at)} · {lesson.learner.name} with{' '}
              {lesson.instructor.name}
            </li>)}</ul>}
      </section></Card>
    </>}
  </div>
}
