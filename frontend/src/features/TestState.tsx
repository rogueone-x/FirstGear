import type { ReactNode } from 'react'
import { lessonTime } from '@/features/learner/lessonTime'
import type { LicenceDates } from '@/features/learner/licenceDates'
import type { Bill } from '@/features/learner/bill'
import type { components } from '@/shared/api/schema'
import { dateText, dayAndTime, isoDay, money } from '@/shared/format'
import { Facts, type Fact } from '@/shared/ui/page'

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

export function balanceText(bill: Bill) {
  if (bill.balance_paise < 0) return `${money(-bill.balance_paise)} in credit`
  if (bill.balance_paise === 0) return 'Paid in full'
  return `${money(bill.balance_paise)} ${bill.reminder_due_on ? `due by the test on ${dateText(bill.reminder_due_on)}` : 'outstanding'} · pay at Office`
}

/** Every fact about licence and test, kept apart, so that none of them can pass for another. */
export function TestState({ dates, readiness, bill }: {
  dates: LicenceDates
  readiness: Known<Readiness>
  bill: Known<Bill>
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
    ['Next', <><b>{next.title}</b>{next.detail && <span className="block text-muted-foreground">{next.detail}</span>}</>],
  ]
  return <Facts facts={facts} />
}

export function Attempts({ tests }: { tests: RtoTest[] }) {
  if (tests.length === 0) return <p className="text-muted-foreground">No tests recorded yet.</p>
  return <ul className="divide-y border-y">{tests.map((test) => <li key={test.id} className="py-2">
    {test.kind === 'driving' ? 'Driving test' : 'Learner’s Licence test'} · {dateText(testDate(test))} · attempt {test.attempt} ·{' '}
    <b>{{ pending: 'Result pending', passed: 'Passed', failed: 'Failed' }[test.result]}</b>
  </li>)}</ul>
}
