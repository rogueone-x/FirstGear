import { ArrowRight, CalendarDays } from 'lucide-react'
import { cn } from 'cn'
import type { ReactNode } from 'react'
import { lessonTime } from '@/features/learner/lessonTime'
import type { LicenceDates } from '@/features/learner/licenceDates'
import type { Bill } from '@/features/learner/bill'
import type { components } from '@/shared/api/schema'
import { capital, dateText, dayAndTime, isoDay, money } from '@/shared/format'
import { Facts, Notice, Tag, type Fact } from '@/shared/ui/page'

export type RtoTest = components['schemas']['RTOTest']
type Readiness = components['schemas']['Progress']['test_ready']

/** Something that couldn't be loaded is never shown as something that isn't there. */
type Known<T> = { data?: T; isError: boolean }
const couldNot = <T,>(source: Known<T>, show: (data: T) => ReactNode): ReactNode =>
  source.data !== undefined ? show(source.data) : source.isError ? 'Couldn’t check' : 'Checking…'

export const testDate = (test: RtoTest) => test.lesson ? isoDay(test.lesson.starts_at) : test.test_on
export const latestDriving = (dates: LicenceDates) => dates.tests.filter((test) => test.kind === 'driving')
  .sort((a, b) => b.attempt - a.attempt)[0] as RtoTest | undefined

export type NextTestStep = {
  title: string
  detail?: string
  by: 'Office' | 'Learner' | null
  task?: 'renewal' | 'appointment' | 'reservation' | 'result'
}

/** The one thing to do about the driving test, and whose job it is. Only typed facts decide it. */
export function nextTestStep(dates: LicenceDates): NextTestStep {
  const test = latestDriving(dates)
  const { licence } = dates
  if (test?.result === 'passed') return { title: 'Driving test passed', by: null, detail: 'Office can help with a review or a Refresher course.' }
  if (test?.result === 'pending') {
    const over = test.lesson ? new Date(test.lesson.starts_at) <= new Date(dates.now) : test.test_on < isoDay(dates.now)
    if (over) return { title: 'Office to record the result', by: 'Office', task: 'result' }
    switch (test.reservation) {
      case 'none': return { title: 'Office to confirm the time and reserve a car', by: 'Office', task: 'reservation', detail: 'The date is recorded, but not the time or the car.' }
      case 'cancelled': return { title: 'Office to reserve a car again', by: 'Office', task: 'reservation', detail: 'The RTO appointment stands. Its car reservation was cancelled.' }
      case 'replacement_pending': return { title: 'Office to confirm a replacement car or instructor', by: 'Office', detail: 'The RTO appointment stays at the same time.' }
      case 'reserved': return { title: 'Take the driving test', by: 'Learner', detail: lessonTime(test.lesson!.starts_at, test.lesson!.ends_at) }
      default: return { title: 'Office to check the car reservation', by: 'Office' }
    }
  }
  if (!licence) return { title: 'Office to record the Learner’s Licence', by: 'Office', task: 'renewal' }
  if (dates.expiry_warning === 'expired') return { title: 'The Learner’s Licence has expired', by: 'Office', task: 'renewal', detail: 'It has to be renewed before a driving test.' }
  if (!dates.driving_test_eligible) return { title: `The driving test opens on ${dateText(dates.earliest_driving_test_on!)}`, by: null }
  return test?.result === 'failed'
    ? { title: 'Office to arrange a new test', by: 'Office', task: 'appointment', detail: 'More practice first, then a new RTO appointment.' }
    : { title: 'Office to arrange the RTO appointment', by: 'Office', task: 'appointment' }
}

function eligibility({ licence, expiry_warning, driving_test_eligible, earliest_driving_test_on }: LicenceDates) {
  if (!licence) return 'Licence not recorded'
  if (expiry_warning === 'expired') return `Licence expired on ${dateText(licence.expires_on)}`
  const until = `licence valid until ${dateText(licence.expires_on)}`
  return driving_test_eligible ? `Eligible now, ${until}` : `Eligible from ${dateText(earliest_driving_test_on!)}, ${until}`
}

function appointment(test: RtoTest | undefined) {
  if (!test) return 'None recorded'
  const at = test.lesson ? dayAndTime(test.lesson.starts_at) : `${dateText(test.test_on)} · time not recorded`
  const attempt = test.attempt > 1 ? ` · attempt ${test.attempt}` : ''
  return { pending: `${at}${attempt}`, passed: `Passed on ${dateText(testDate(test))}${attempt}`, failed: `Failed on ${dateText(testDate(test))}${attempt}` }[test.result]
}

function reservation(test: RtoTest | undefined) {
  if (test?.result !== 'pending') return null
  switch (test.reservation) {
    case 'none': return 'Vehicle not reserved'
    case 'cancelled': return 'Vehicle not reserved · the earlier reservation was cancelled'
    case 'replacement_pending': return 'Replacement pending · check with Office'
    case 'reserved': return `${test.lesson!.vehicle.name} reserved · ${test.lesson!.instructor.name}`
    default: return 'Couldn’t check the reservation'
  }
}

export function balanceText(bill: Bill, { includeAmount = true } = {}) {
  if (bill.balance_paise === 0) return 'Paid in full'
  const detail = bill.balance_paise < 0 ? 'in credit'
    : `${bill.reminder_due_on ? `due by the test on ${dateText(bill.reminder_due_on)}` : 'outstanding'} · pay at Office`
  return includeAmount ? `${money(Math.abs(bill.balance_paise))} ${detail}` : capital(detail)
}

/** Every fact about licence and test, kept apart, so that none of them can pass for another. */
export function TestState({ dates, readiness, bill, learner = false }: {
  dates: LicenceDates
  readiness: Known<Readiness>
  bill: Known<Bill>
  learner?: boolean
}) {
  if (!dates.has_licence_track) return null
  const test = latestDriving(dates)
  const next = nextTestStep(dates)
  const facts: Fact[] = [
    ['Legal eligibility', eligibility(dates)],
    ['Theory practice', dates.licence ? null : dates.theory_ready ? 'Theory-Ready for the Learner’s Licence test' : 'Theory-Ready not recorded'],
    ['Driving readiness', couldNot(readiness, (status) => status?.confirmed_by
      ? `Confirmed by ${status.confirmed_by}${status.confirmed_at ? ` on ${dateText(isoDay(status.confirmed_at))}` : ''}` : 'Not confirmed by an instructor')],
    ['RTO appointment', appointment(test)],
    ['Vehicle and instructor', reservation(test)],
    ['Payment', couldNot(bill, balanceText)],
  ]
  if (learner) return <>
    <Notice className="grid-cols-[auto_minmax(0,1fr)] items-center gap-3">
      <div className="flex items-center self-stretch border-r pr-3">
        <Tag><ArrowRight aria-hidden className="mr-1 inline size-3.5 align-text-bottom" />Next</Tag>
      </div>
      <div className="grid min-w-0 gap-1">
        <h2>{next.title}</h2>
        {next.detail && <p className="text-muted-foreground">{next.detail}</p>}
      </div>
    </Notice>
    <Facts facts={facts} className="gap-y-0 divide-y border-y [&>div]:gap-y-1 [&>div]:py-2" />
  </>

  facts.push(['Next', <><b>{next.title}</b>{next.detail && <span className="block text-muted-foreground">{next.detail}</span>}</>])
  return <Facts facts={facts} />
}

export function Attempts({ tests, learner = false }: { tests: RtoTest[]; learner?: boolean }) {
  if (tests.length === 0) return <p className="text-muted-foreground">No tests recorded yet.</p>
  return <ul className={cn('divide-y', learner ? 'rounded-lg border bg-card px-3' : 'border-y')}>{tests.map((test) => {
    const title = test.kind === 'driving' ? 'Driving test' : 'Learner’s Licence test'
    const detail = `${dateText(testDate(test))} · attempt ${test.attempt}`
    const result = { pending: 'Result pending', passed: 'Passed', failed: 'Failed' }[test.result]
    return <li key={test.id} className={cn('py-2', learner && 'flex items-start gap-3')}>
      {learner ? <>
        <span aria-hidden className="flex shrink-0 items-center self-stretch border-r pr-3"><CalendarDays className="size-5 text-muted-foreground" /></span>
        <div className="flex min-w-0 flex-1 flex-wrap items-center justify-between gap-x-3 gap-y-1">
          <div className="grid gap-0.5">
            <span className="font-medium">{title}</span>
            <span className="text-[.8125rem] text-muted-foreground">{detail}</span>
          </div>
          <b className="text-[.8125rem]">{result}</b>
        </div>
      </> : <>{title} · {detail} · <b>{result}</b></>}
    </li>
  })}</ul>
}
