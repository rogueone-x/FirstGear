import { Card } from '@/shared/ui/card'
import { ErrorMessage, Loading } from '@/shared/ui/feedback'
import { Label } from '@/shared/ui/label'
import { NativeSelect } from '@/shared/ui/native-select'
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
    <Card asChild className="grid gap-3 min-w-0 p-4 sm:p-5"><form onSubmit={submit}>
      <fieldset disabled={busy} className="grid gap-2">
        <legend className="mb-2 font-semibold">{kind === 'payment' ? 'Record payment' : 'Add a charge'}</legend>
        {kind === 'payment' ? (
          <div className="grid gap-1">
            <Label htmlFor={`${id}-method`}>Payment method</Label>
            <NativeSelect id={`${id}-method`} name="method">
              <option value="cash">Cash</option><option value="card">Card</option><option value="upi">UPI</option>
            </NativeSelect>
          </div>
        ) : (
          <>
            <div className="grid gap-1">
              <Label htmlFor={`${id}-kind`}>Charge type</Label>
              <NativeSelect id={`${id}-kind`} name="kind">
                <option value="government_fee">Government fee</option><option value="licence_service">Licence service</option>
              </NativeSelect>
            </div>
            <Label className="grid gap-1">Description<Input name="description" required maxLength={120} className="h-11" /></Label>
          </>
        )}
        <Label className="grid gap-1" htmlFor={id}>Amount (₹)</Label>
        <Input id={id} name="amount" inputMode="decimal" required className="h-11" />
        {error && <ErrorMessage>{error}</ErrorMessage>}
        <Button type="submit" className="h-11">{kind === 'payment' ? 'Save payment' : 'Save charge'}</Button>
      </fieldset>
    </form></Card>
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
      {bill.isPending && <Loading>Loading bill…</Loading>}
      {bill.isError && <ErrorMessage>{bill.error.message}</ErrorMessage>}
      {bill.data && <>
        <BillCard bill={bill.data} />
        <div className="grid gap-3 print:hidden">
          {bill.data.reminder_due_on && (
            <Card asChild className="grid gap-3 p-4 sm:p-5"><section>
              <h2 className="font-semibold">Payment reminder</h2>
              <p>Driving test on {plainDate(bill.data.reminder_due_on)}.</p>
              <Button type="button" className="h-11 justify-self-start" disabled={remind.isPending} onClick={() => remind.mutate()}>
                {remind.isPending ? 'Sending…' : 'Email payment reminder'}
              </Button>
              {remind.isSuccess && <p role="status">Payment reminder sent.</p>}
              {remind.isError && <ErrorMessage>{remind.error.message}</ErrorMessage>}
            </section></Card>
          )}
          <div className="grid gap-3 sm:grid-cols-2">
            <AmountEntry key={`payment-${entryCount}`} kind="payment" save={record.mutate} busy={record.isPending} />
            <AmountEntry key={`charge-${entryCount}`} kind="charge" save={record.mutate} busy={record.isPending} />
          </div>
          {record.isError && <ErrorMessage>{record.error.message}</ErrorMessage>}
          {record.isSuccess && <p role="status">{record.variables && 'payment' in record.variables ? 'Payment saved.' : 'Charge saved.'}</p>}
        </div>
      </>}
    </div>
  )
}
