import { Car, Check, ClipboardList, CreditCard, IdCard } from 'lucide-react'
import { Navigate, useLocation } from 'react-router'
import { BackLink, TaskLink } from '@/app/navigation'
import { Attempts, balanceText, nextTestStep, TestState } from '@/features/TestState'
import { useBill } from '@/features/learner/bill'
import { BillCard } from '@/features/learner/BillCard'
import { useDraft } from '@/features/learner/courseDraft'
import { Documents } from '@/features/learner/Documents'
import { useLicenceDates } from '@/features/learner/licenceDates'
import { LicenceDatesCard } from '@/features/learner/LicenceDatesCard'
import { joiningState, useJoining } from '@/features/learner/queries'
import { useProgress } from '@/features/learner/useProgress'
import { count, dateText, dayAndTime } from '@/shared/format'
import { Loaded, Notice, PageHeader, RowArrow, rowLink, Rows, Section } from '@/shared/ui/page'
import { useMe } from '@/shared/useMe'

const useId = () => useMe().data?.learner?.id
const back = <BackLink to="/learner/course" label="Course" />

/** Where the one long page used to be, and what its parts were called. */
export function LicenceAlias() {
  const part = { '#joining': '/joining', '#tests': '/test', '#bill': '/bill' }[useLocation().hash] ?? ''
  return <Navigate replace to={`/learner/course${part}`} />
}

export function Course() {
  const id = useId()
  const [joining, licence, bill] = [useJoining(id), useLicenceDates(id), useBill(id)]
  const unknown = (source: { isError: boolean }) => source.isError ? 'Couldn’t check' : 'Checking…'
  const joins = joining.data?.course ? joiningState(joining.data) : null
  const due = bill.data?.reminder_due_on
  const expiry = licence.data?.expiry_warning ? licence.data.licence?.expires_on : null
  const fullLicenceOnly = licence.data?.has_licence_track === false
  const rows = [
    { key: 'joining', name: 'Joining', icon: joins && !joins.missing && !joins.unchecked ? Check : ClipboardList, due: null, text: joining.data
      ? !joins ? 'Not enrolled yet' : joins.missing > 0 ? `${joins.missing} to send or sign${joins.unchecked ? `, ${joins.unchecked} awaiting check` : ''}`
        : joins.unchecked > 0 ? `${count(joins.unchecked, 'document')} awaiting Office check` : 'Complete' : unknown(joining) },
    { key: 'test', name: fullLicenceOnly ? 'Licence' : 'Licence and tests', icon: fullLicenceOnly ? IdCard : Car, due: expiry, text: licence.data
      ? licence.data.has_licence_track ? `${nextTestStep(licence.data).title}${expiry ? ` · licence valid until ${dateText(expiry)}` : ''}`
        : licence.data.licence ? `Full licence valid until ${dateText(licence.data.licence.expires_on)}` : 'Full licence not recorded' : unknown(licence) },
    { key: 'bill', name: 'Payments', icon: CreditCard, due, text: bill.data ? balanceText(bill.data) : unknown(bill) },
  ].sort((a, b) => (a.due ?? '9').localeCompare(b.due ?? '9'))
  return <div className="grid gap-4">
    <PageHeader title="Course" context={joining.data?.course} />
    <div className="rounded-lg border bg-card px-3 [&>ul]:border-y-0">
      <Rows label="Course sections">{rows.map(({ key, name, text, icon: Icon }) => <li key={key}>
        <TaskLink back="Course" id={`course-${key}`} to={`/learner/course/${key}`} className={rowLink}>
          <span aria-hidden className="flex shrink-0 items-center self-stretch border-r pr-3">
            <Icon className="size-5 text-muted-foreground" />
          </span>
          <span className="grid min-w-0 flex-1 gap-0.5">
            <span className="font-semibold">{name}</span>
            <span className="text-[.8125rem] text-muted-foreground tabular-nums">{text}</span>
          </span>
          <RowArrow />
        </TaskLink>
      </li>)}</Rows>
    </div>
  </div>
}

export function Joining() {
  const id = useId()
  const draft = useDraft(id)
  return <div className="grid gap-4">
    <PageHeader back={back} title="Finish joining" />
    {draft.data?.status === 'ready' && draft.data.expires_at && draft.data.lessons.length > 0 && <Notice>
      <p>Your {count(draft.data.lessons.length, 'held lesson')} can be accepted now, before joining is complete. Held until {dayAndTime(draft.data.expires_at)}.</p>
      <TaskLink back="joining" id="held-draft" className="justify-self-start underline" to="/learner/lessons/draft">Review draft</TaskLink>
    </Notice>}
    {id && <Documents id={id} />}
  </div>
}

export function Test() {
  const id = useId()
  const [licence, progress, bill] = [useLicenceDates(id), useProgress(id), useBill(id)]
  return <div className="grid gap-5">
    <PageHeader back={back} title={licence.data?.has_licence_track === false ? 'Licence' : 'Licence and tests'} />
    <Loaded query={licence} what="your licence and tests">{(dates) => <>
      <TestState dates={dates} bill={bill} readiness={{ data: progress.data && progress.data.test_ready, isError: progress.isError }} learner />
      <LicenceDatesCard dates={dates} learner />
      {dates.has_licence_track && <Section id="attempts-title" title="Attempts"><Attempts tests={dates.tests} learner /></Section>}
    </>}</Loaded>
  </div>
}

export function BillPage() {
  const bill = useBill(useId())
  return <div className="grid gap-4">
    <div className="print:hidden"><PageHeader back={back} title="Bill" context={bill.data && balanceText(bill.data)} /></div>
    <Loaded query={bill} what="your bill">{(data) => <>
      {data.balance_paise > 0 && <p className="print:hidden"><b>How to pay:</b> pay at Office by cash, card or UPI.</p>}
      <BillCard bill={data} />
    </>}</Loaded>
  </div>
}
