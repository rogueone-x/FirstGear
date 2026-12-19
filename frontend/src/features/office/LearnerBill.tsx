import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useId, useState, type FormEvent } from 'react'
import { Link, useParams } from 'react-router'
import { BillCard } from '@/features/learner/BillCard'
import { billKey, type Bill, useBill } from '@/features/learner/bill'
import { plainDate } from '@/features/learner/licenceDates'
import { api, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { Button } from '@/shared/ui/button'
import { Input } from '@/shared/ui/input'

type Payment = components['schemas']['PaymentInput']
type Charge = components['schemas']['ChargeInput']
type Entry = { payment: Payment } | { charge: Charge }

function AmountEntry({ kind, save, busy }: { kind: 'payment' | 'charge'; save: (entry: Entry) => void; busy: boolean }) {
  const id = useId()
  const [error, setError] = useState('')
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    const raw = String(data.get('amount') ?? '').trim()
    const [whole, decimals = ''] = raw.split('.')
    const amount_paise = Number(whole) * 100 + Number(decimals.padEnd(2, '0'))
    if (!/^\d+(\.\d{1,2})?$/.test(raw) || amount_paise < 1 || amount_paise > 2_147_483_647) {
      setError('Enter a positive amount in rupees with up to two decimal places.')
      return
    }
    setError('')
    if (kind === 'payment') {
      const method = data.get('method')
      if (method === 'cash' || method === 'card' || method === 'upi') save({ payment: { amount_paise, method } })
    } else {
      const fee = data.get('kind')
      if (fee === 'government_fee' || fee === 'licence_service') {
        save({ charge: { amount_paise, kind: fee, description: String(data.get('description') ?? '') } })
      }
    }
  }

  return (
    <form onSubmit={submit} className="min-w-0 rounded-lg border p-4">
      <fieldset disabled={busy} className="grid gap-2">
        <legend className="mb-2 font-semibold">{kind === 'payment' ? 'Record payment' : 'Add a charge'}</legend>
        {kind === 'payment' ? (
          <label className="grid gap-1">Payment method
            <select name="method" className="h-11 rounded-md border bg-background px-2">
              <option value="cash">Cash</option><option value="card">Card</option><option value="upi">UPI</option>
            </select>
          </label>
        ) : (
          <>
            <label className="grid gap-1">Charge type
              <select name="kind" className="h-11 rounded-md border bg-background px-2">
                <option value="government_fee">Government fee</option><option value="licence_service">Licence service</option>
              </select>
            </label>
            <label className="grid gap-1">Description<Input name="description" required maxLength={120} className="h-11" /></label>
          </>
        )}
        <label className="grid gap-1" htmlFor={id}>Amount (₹)</label>
        <Input id={id} name="amount" inputMode="decimal" required className="h-11" />
        {error && <p role="alert">{error}</p>}
        <Button type="submit" className="h-11">{kind === 'payment' ? 'Save payment' : 'Save charge'}</Button>
      </fieldset>
    </form>
  )
}

export function LearnerBill() {
  const { learnerId } = useParams()
  const bill = useBill(learnerId)
  const client = useQueryClient()
  const params = { path: { learner_id: learnerId ?? '' } }
  const [entryCount, setEntryCount] = useState(0)
  const record = useMutation({
    mutationFn: (entry: Entry): Promise<Bill> => 'payment' in entry
      ? unwrap(api.POST('/api/learners/{learner_id}/payments', { params, body: entry.payment }))
      : unwrap(api.POST('/api/learners/{learner_id}/charges', { params, body: entry.charge })),
    onSuccess(updated) {
      client.setQueryData(billKey(learnerId), updated)
      void client.invalidateQueries({ queryKey: ['attention'] })
      setEntryCount((value) => value + 1)
    },
  })
  const remind = useMutation({
    mutationFn: () => unwrap(api.POST('/api/learners/{learner_id}/payment-reminder', { params })),
  })

  return (
    <div className="mx-auto grid max-w-3xl gap-4 print:max-w-none">
      <Link className="justify-self-start py-2 text-primary underline print:hidden" to={`/office/learners/${learnerId}`}>Back to learner</Link>
      <h1 className="text-2xl font-semibold print:hidden">Bill and payments</h1>
      {bill.isPending && <p role="status">Loading bill…</p>}
      {bill.isError && <p role="alert">{bill.error.message}</p>}
      {bill.data && <>
        <BillCard bill={bill.data} />
        <div className="grid gap-3 print:hidden">
          {bill.data.reminder_due_on && (
            <section className="grid gap-2 rounded-md border p-4">
              <h2 className="font-semibold">Payment reminder</h2>
              <p>Driving test on {plainDate(bill.data.reminder_due_on)}.</p>
              <Button type="button" className="h-11 justify-self-start" disabled={remind.isPending} onClick={() => remind.mutate()}>
                {remind.isPending ? 'Sending…' : 'Email payment reminder'}
              </Button>
              {remind.isSuccess && <p role="status">Payment reminder sent.</p>}
              {remind.isError && <p role="alert">{remind.error.message}</p>}
            </section>
          )}
          <div className="grid gap-3 sm:grid-cols-2">
            <AmountEntry key={`payment-${entryCount}`} kind="payment" save={record.mutate} busy={record.isPending} />
            <AmountEntry key={`charge-${entryCount}`} kind="charge" save={record.mutate} busy={record.isPending} />
          </div>
          {record.isError && <p role="alert">{record.error.message}</p>}
          {record.isSuccess && <p role="status">{record.variables && 'payment' in record.variables ? 'Payment saved.' : 'Charge saved.'}</p>}
        </div>
      </>}
    </div>
  )
}
