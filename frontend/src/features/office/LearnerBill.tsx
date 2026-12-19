import { useState } from 'react'
import { oneOf, UnsavedChanges, useQueryState } from '@/app/navigation'
import { balanceText } from '@/features/TestState'
import { useBill, type Bill } from '@/features/learner/bill'
import { BillCard } from '@/features/learner/BillCard'
import { LearnerRecord } from '@/features/office/Learner'
import { api, ApiError, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { dateText, money, paise } from '@/shared/format'
import { Button } from '@/shared/ui/button'
import { Field } from '@/shared/ui/field'
import { Input } from '@/shared/ui/input'
import { NativeSelect } from '@/shared/ui/native-select'
import { Choices, Loaded, Notice, Outcome, Refusal, useChange } from '@/shared/ui/page'

const methods = { cash: 'Cash', card: 'Card', upi: 'UPI' }
const fees = { government_fee: 'Government fee', licence_service: 'Licence service' }
const MOST = 2_147_483_647

type Entry = { kind: 'payment' | 'charge'; amount: number; type: string; description: string }
const empty = { amount: '', type: '', description: '' }
type Draft = typeof empty

/** A payment or a charge, which is read back with its learner and amount before it is saved. */
function Entry({ kind, name, values, change, save, busy, error }: {
  kind: Entry['kind']
  name: string
  values: Draft
  change: (values: Draft) => void
  save: (entry: Entry) => void
  busy: boolean
  error: Error | null
}) {
  const [checking, setChecking] = useState<Entry | null>(null)
  const [wrong, setWrong] = useState(false)
  const types = kind === 'payment' ? methods : fees
  const set = (name: keyof Draft) => (event: { target: { value: string } }) => { setWrong(false); change({ ...values, [name]: event.target.value }) }
  if (checking) return <Notice aria-label="Check before saving">
    <p><b>{kind === 'payment' ? `${money(checking.amount)} received from ${name} by ${methods[checking.type as keyof typeof methods]}?`
      : `Charge ${name} ${money(checking.amount)}?`}</b>{kind === 'charge' && ` ${fees[checking.type as keyof typeof fees]}: ${checking.description}`}</p>
    <Refusal error={error} />
    {error instanceof ApiError && error.status === 0 && <p>It may have been saved. Check the statement below before trying again.</p>}
    <div className="flex flex-wrap gap-2">
      <Button disabled={busy} onClick={() => save(checking)}>{busy ? 'Saving…' : kind === 'payment' ? 'Save payment' : 'Save charge'}</Button>
      <Button variant="outline" disabled={busy} onClick={() => setChecking(null)}>Change</Button>
    </div>
  </Notice>
  return <form className="grid max-w-2xl items-start gap-3 sm:grid-cols-2" onSubmit={(event) => {
    event.preventDefault()
    const amount = paise(values.amount)
    if (!amount || amount > MOST) return setWrong(true)
    setChecking({ kind, amount, type: values.type, description: values.description })
  }}>
    <Field label={kind === 'payment' ? 'Paid by' : 'Type of charge'}>{(control) => <NativeSelect {...control} required value={values.type} onChange={set('type')}>
      <option value="" disabled>Choose</option>{Object.entries(types).map(([key, text]) => <option key={key} value={key}>{text}</option>)}</NativeSelect>}</Field>
    <Field label="Amount (₹)" error={wrong && 'Enter an amount in rupees, with up to two decimal places.'}>{(control) => <Input {...control} inputMode="decimal" autoComplete="off" required value={values.amount} onChange={set('amount')} />}</Field>
    {kind === 'charge' && <Field label="Description" help="Shown on the learner’s bill." className="sm:col-span-2">{(control) => <Input {...control} required maxLength={120} value={values.description} onChange={set('description')} />}</Field>}
    <Button type="submit" className="justify-self-start sm:col-span-2">{kind === 'payment' ? 'Check payment' : 'Check charge'}</Button>
  </form>
}

type Task = 'payment' | 'charge' | 'remind'

function Account({ id, name }: { id: string; name: string }) {
  const bill = useBill(id)
  const [params, update] = useQueryState()
  const [saved, setSaved] = useState('')
  const [round, setRound] = useState(0)
  const [drafts, setDrafts] = useState({ payment: empty, charge: empty })
  const path = { learner_id: id }
  const record = useChange(({ kind, amount, type, description }: Entry): Promise<Bill> => kind === 'payment'
    ? unwrap(api.POST('/api/learners/{learner_id}/payments', { params: { path }, body: { amount_paise: amount, method: type as components['schemas']['PaymentInput']['method'] } }))
    : unwrap(api.POST('/api/learners/{learner_id}/charges', { params: { path }, body: { amount_paise: amount, kind: type as components['schemas']['ChargeInput']['kind'], description } })), {
    onSuccess(_, { kind, amount }) {
      setRound((current) => current + 1)
      setSaved(`${money(amount)} ${kind === 'payment' ? 'payment' : 'charge'} saved for ${name}`)
      // Only the form that was saved. What is typed in the other one stays.
      setDrafts((current) => ({ ...current, [kind]: empty }))
    },
  })
  const remind = useChange(() => unwrap(api.POST('/api/learners/{learner_id}/payment-reminder', { params: { path } })), { onSuccess: () => setSaved('Payment reminder sent') })
  const typed = Object.values(drafts).some((draft) => Object.values(draft).some(Boolean))
  return <>
    <UnsavedChanges keptHere when={typed && !record.isPending} />
    <Loaded query={bill} what="the bill">{(data) => {
      const due = data.reminder_due_on
      const task = oneOf<Task>(params.get('task'), ['payment', 'charge', 'remind'], 'payment')
      return <>
        <div className="grid gap-4 print:hidden">
          <p className="text-[1.0625rem] font-semibold tabular-nums">{balanceText(data).replace(' · pay at Office', '')}</p>
          {saved && <Outcome key={round} title={saved}><p>Now: {balanceText(data).replace(' · pay at Office', '')}.</p></Outcome>}
          <Choices label="Task" value={task} onChange={(value) => { setSaved(''); record.reset(); remind.reset(); update({ task: value }) }}
            options={[['payment', 'Record payment'], ['charge', 'Add charge'], ...(due || task === 'remind' ? [['remind', 'Payment reminder'] as const] : [])]} />
          {task === 'remind' ? due
            ? <div className="grid justify-items-start gap-2"><p>Email {name} a reminder that <b>{money(data.balance_paise)}</b> is due by the driving test on <b>{dateText(due)}</b>?</p>
              <Refusal error={remind.error} />{remind.isError && <p>The reminder wasn’t sent. Call {name} instead, or try again.</p>}
              <Button disabled={remind.isPending || remind.isSuccess} onClick={() => remind.mutate()}>{remind.isPending ? 'Sending…' : 'Send payment reminder'}</Button></div>
            : <p>No reminder is needed. {data.balance_paise > 0 ? 'There is no driving test to pay by.' : 'Nothing is owed.'}</p>
            : <Entry key={`${task}-${round}`} kind={task} name={name} values={drafts[task]} change={(values) => { setSaved(''); record.reset(); setDrafts({ ...drafts, [task]: values }) }}
              save={record.mutate} busy={record.isPending} error={record.error} />}
        </div>
        <BillCard bill={data} />
      </>
    }}</Loaded>
  </>
}

export const LearnerBill = () => <LearnerRecord part="Bill">{({ id, name }) => <Account key={id} id={id} name={name} />}</LearnerRecord>
