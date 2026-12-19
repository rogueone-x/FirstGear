import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link, useParams } from 'react-router'
import { api, ApiError, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { useToken } from '@/shared/session'

type Vehicle = components['schemas']['Vehicle']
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

export function Vehicles() {
  const token = useToken()
  const query = useQuery({
    queryKey: ['vehicles', token],
    queryFn: () => unwrap(api.GET('/api/vehicles')),
    enabled: token !== null,
    refetchInterval: 15_000,
  })
  return <main className="mx-auto max-w-5xl space-y-5 p-6">
    <h1 className="text-2xl font-bold">Vehicles</h1>
    {query.isPending && <p role="status">Loading vehicles…</p>}
    {query.isError && <p role="alert">Could not load vehicles. Try again.</p>}
    {query.data?.length === 0 && <p>No vehicles recorded yet.</p>}
    <ul className="grid gap-3 md:grid-cols-2">
      {query.data?.map((vehicle) => <li key={vehicle.id} className="rounded-lg border bg-card p-4">
        <Link className="font-semibold underline" to={`/office/vehicles/${vehicle.id}`}>
          {vehicle.name}
        </Link>
        <p>{vehicle.type === 'car' ? 'Car' : 'Scooter'} · {vehicle.registration}</p>
        <p>{vehicle.out_of_service ? 'Out of service' : 'In service'}</p>
        <p>Next due: {vehicle.next_due ? date(vehicle.next_due) : 'No dates recorded'}</p>
        <p>Cost this month: {money(vehicle.cost_this_month_paise)}</p>
        <p>Breakdowns: {vehicle.breakdown_count}</p>
      </li>)}
    </ul>
  </main>
}

export function VehiclePage() {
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
  const query = useQuery({
    queryKey: ['vehicle', vehicleId, token],
    queryFn: () => unwrap(api.GET('/api/vehicles/{id}', { params: { path: { id: vehicleId! } } })),
    enabled: token !== null && !!vehicleId,
    refetchInterval: 15_000,
  })
  const vehicle = query.data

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
    const match = /^(\d+)(?:\.(\d{1,2}))?$/.exec(amount)
    const paise = match ? Number(match[1]) * 100 + Number((match[2] ?? '').padEnd(2, '0')) : 0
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

  return <main className="mx-auto max-w-5xl space-y-6 p-6">
    <Link to="/office/vehicles" className="underline">← All vehicles</Link>
    {query.isPending && <p role="status">Loading vehicle…</p>}
    {query.isError && <p role="alert">Could not load vehicle. Try again.</p>}
    {vehicle && <>
      <header>
        <h1 className="text-2xl font-bold">{vehicle.name}</h1>
        <p>{vehicle.model} · {vehicle.registration} · {vehicle.out_of_service
          ? 'Out of service' : 'In service'}</p>
      </header>
      <section className="rounded-lg border bg-card p-5">
        <h2 className="text-xl font-semibold">Papers and service</h2>
        <form onSubmit={(event) => { void save(event) }} className="mt-4 space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            {kinds.map((kind) => <label key={kind} className="block">
              <span className="font-medium">{label(kind)}</span>
              <span className="block text-sm">Current: {vehicle.due_dates[kind]
                ? date(vehicle.due_dates[kind]) : 'Not recorded'}</span>
              <input type="date" className="mt-1 w-full rounded-md border bg-background px-3 py-2"
                aria-label={`Renew ${label(kind)}`} value={edits[kind] ?? ''}
                onChange={(event) => setEdits({ ...edits, [kind]: event.target.value })} />
            </label>)}
          </div>
          <button disabled={saving || !Object.values(edits).some(Boolean)}
            className="rounded-md bg-primary px-4 py-2 text-primary-foreground disabled:opacity-50">
            Save renewed dates
          </button>
          {error && <p role="alert" className="text-destructive">{error}</p>}
        </form>
      </section>
      <section className="rounded-lg border bg-card p-5">
        <h2 className="text-xl font-semibold">Expenses</h2>
        <form onSubmit={(event) => { void addExpense(event) }} className="mt-4 grid gap-3 sm:grid-cols-4">
          <label>Type
            <select className="block w-full rounded-md border bg-background px-3 py-2"
              value={expenseKind} onChange={(event) => setExpenseKind(event.target.value as ExpenseKind)}>
              {expenseKinds.map((kind) => <option key={kind} value={kind}>{label(kind)}</option>)}
            </select>
          </label>
          <label>Amount (₹)
            <input className="block w-full rounded-md border bg-background px-3 py-2"
              type="text" inputMode="decimal" required value={amount}
              onChange={(event) => setAmount(event.target.value)} />
          </label>
          <label>Date
            <input className="block w-full rounded-md border bg-background px-3 py-2"
              type="date" required value={spentOn}
              onChange={(event) => setSpentOn(event.target.value)} />
          </label>
          <button disabled={expenseSaving}
            className="self-end rounded-md bg-primary px-4 py-2 text-primary-foreground disabled:opacity-50">
            Record expense
          </button>
          {expenseError && <p role="alert" className="text-destructive sm:col-span-4">{expenseError}</p>}
        </form>
        {vehicle.expenses.length === 0
          ? <p className="mt-3">No expenses recorded yet.</p>
          : <ul className="mt-3 space-y-2">{vehicle.expenses.map((expense) =>
            <li key={expense.id}>{date(expense.spent_on)} · {label(expense.kind)} ·{' '}
              {money(expense.amount_paise)}</li>)}</ul>}
      </section>
      <section className="rounded-lg border bg-card p-5">
        <h2 className="text-xl font-semibold">Breakdowns</h2>
        {vehicle.breakdowns.length === 0
          ? <p className="mt-3">No breakdowns recorded yet.</p>
          : <ul className="mt-3 space-y-2">{vehicle.breakdowns.map((breakdown) =>
            <li key={breakdown.id}>{time(breakdown.reported_at)} ·{' '}
              {breakdown.note || 'No note'} · {breakdown.returned_at
                ? `Returned ${time(breakdown.returned_at)}` : 'Out of service'}</li>)}</ul>}
      </section>
      <section className="rounded-lg border bg-card p-5">
        <h2 className="text-xl font-semibold">Who used it and when</h2>
        {vehicle.lessons.length === 0
          ? <p className="mt-3">No lessons in this vehicle yet.</p>
          : <ul className="mt-3 space-y-2">{vehicle.lessons.map((lesson) =>
            <li key={lesson.id} className="border-b pb-2">
              {time(lesson.starts_at)}–{time(lesson.ends_at)} · {lesson.learner.name} with{' '}
              {lesson.instructor.name}
            </li>)}</ul>}
      </section>
    </>}
  </main>
}
