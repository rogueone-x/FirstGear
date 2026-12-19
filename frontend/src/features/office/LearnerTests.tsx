import { useState } from 'react'
import { oneOf, UnsavedChanges, useQueryState } from '@/app/navigation'
import { Attempts, latestDriving, nextTestStep, testDate, TestState, type RtoTest } from '@/features/TestState'
import { useBill } from '@/features/learner/bill'
import { useLicenceDates, type LicenceDates } from '@/features/learner/licenceDates'
import { LicenceDatesCard } from '@/features/learner/LicenceDatesCard'
import { useProgress } from '@/features/learner/useProgress'
import { LearnerRecord } from '@/features/office/Learner'
import { RecordLicence } from '@/features/office/RecordLicence'
import { api, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { dateText, dayAndTime, isoDay } from '@/shared/format'
import { Button } from '@/shared/ui/button'
import { Field } from '@/shared/ui/field'
import { Input } from '@/shared/ui/input'
import { NativeSelect } from '@/shared/ui/native-select'
import { Choices, Loaded, Notice, Outcome, Refusal, Section, useChange } from '@/shared/ui/page'

type Result = components['schemas']['TestResult']['result']
type FormProps = { id: string; name: string; dates: LicenceDates; onDone: (text: string) => void }

/** An appointment the RTO has given, together with the car for it. One is never saved without the other. */
function Appointment({ id, name, dates, onDone, pending }: FormProps & { pending?: RtoTest }) {
  const [date, setDate] = useState(pending?.test_on ?? '')
  const [time, setTime] = useState('')
  const book = useChange(() => unwrap(api.POST('/api/learners/{learner_id}/tests', {
    params: { path: { learner_id: id } }, body: { kind: 'driving', starts_at: `${date}T${time}:00+05:30` },
  })), {
    onSuccess: (test) => onDone(test.lesson ? `Driving test on ${dayAndTime(test.lesson.starts_at)} recorded. ${test.lesson.vehicle.name} and ${test.lesson.instructor.name} are reserved` : 'Driving test recorded'),
  })
  const today = isoDay(dates.now)
  const earliest = dates.earliest_driving_test_on!
  return <Section id="appointment" title={pending ? `Reserve a car for ${dateText(pending.test_on)}` : 'Record an RTO appointment'}>
    <UnsavedChanges when={(time !== '' || (!pending && date !== '')) && !book.isPending && !book.isSuccess} />
    <p>{pending ? 'The RTO date is recorded. Enter the time the RTO gave.' : 'Arrange the appointment with the RTO first, then enter what they gave.'} The car {name} practised in and an instructor are reserved for one hour.</p>
    <form className="grid max-w-xl gap-3 sm:grid-cols-2" onSubmit={(event) => { event.preventDefault(); if (!book.isPending) book.mutate() }}>
      {pending ? <p className="self-end pb-2"><b>{dateText(pending.test_on)}</b></p>
        : <Field label="Test date" help={`From ${dateText(earliest)} to ${dateText(dates.licence!.expires_on)}`}>{(control) => <Input {...control} type="date" required min={earliest > today ? earliest : today} max={dates.licence!.expires_on} value={date} onChange={(event) => setDate(event.target.value)} />}</Field>}
      <Field label="Start time (IST)">{(control) => <Input {...control} type="time" required value={time} onChange={(event) => setTime(event.target.value)} />}</Field>
      <div className="grid justify-items-start gap-2 sm:col-span-2"><Refusal error={book.error} />
        <Button type="submit" disabled={book.isPending}>{book.isPending ? 'Reserving…' : pending ? 'Reserve car' : 'Record test and reserve car'}</Button></div>
    </form>
  </Section>
}

function Reservation(props: FormProps & { test: RtoTest }) {
  const { test, onDone } = props
  const reserve = useChange(() => unwrap(api.POST('/api/tests/{test_id}/reserve-car', { params: { path: { test_id: test.id } } })), {
    onSuccess: ({ lesson }) => onDone(lesson ? `${lesson.vehicle.name} and ${lesson.instructor.name} are reserved for ${dayAndTime(lesson.starts_at)}` : 'Car reserved'),
  })
  if (test.reservation === 'none') return <Appointment {...props} pending={test} />
  if (test.reservation === 'cancelled') return <Section id="reservation" title="Reserve a car again">
    <p>The RTO appointment on {dayAndTime(test.lesson!.starts_at)} still stands, but its car reservation was cancelled. This reserves the same kind of car and an instructor at the same time.</p>
    <Refusal error={reserve.error} />
    <Button className="justify-self-start" disabled={reserve.isPending} onClick={() => reserve.mutate()}>{reserve.isPending ? 'Reserving…' : 'Reserve car'}</Button>
  </Section>
  return <Section id="reservation" title="Car reservation"><p>{test.reservation === 'replacement_pending'
    ? 'A replacement is waiting for Office in the breakdown or absence review. Open it from Today.' : `${test.lesson?.vehicle.name ?? 'A car'} is reserved. Change it from the schedule.`}</p></Section>
}

function ResultForm({ name, dates, onDone, test }: FormProps & { test: RtoTest }) {
  const [result, setResult] = useState<Result | ''>('')
  const record = useChange((value: Result) => unwrap(api.POST('/api/tests/{test_id}/result', { params: { path: { test_id: test.id } }, body: { result: value } })), {
    onSuccess: (_, value) => onDone(`${name}’s driving test recorded as ${value}`),
  })
  const when = test.lesson ? dayAndTime(test.lesson.starts_at) : dateText(test.test_on)
  const taken = test.lesson ? new Date(test.lesson.starts_at) <= new Date(dates.now) : test.test_on <= isoDay(dates.now)
  return <Section id="result" title="Record the driving test result">
    <p>Attempt {test.attempt}, {when}.</p>
    {!taken ? <p>The result can be recorded once the test has started.</p> : <>
      <UnsavedChanges when={result !== '' && !record.isPending && !record.isSuccess} />
      <div role="group" aria-label="Result" className="flex gap-2">{(['passed', 'failed'] as const).map((value) =>
        <Button key={value} variant={result === value ? 'default' : 'outline'} aria-pressed={result === value} disabled={record.isPending} onClick={() => setResult(value)}>{value === 'passed' ? 'Passed' : 'Failed'}</Button>)}</div>
      {result && <Notice tone="warning">
        <p><b>Record that {name} {result} attempt {test.attempt}?</b> {result === 'passed' ? 'We send them a congratulations message.' : 'A new RTO appointment can then be recorded.'} A result can’t be corrected here afterwards.</p>
        <Refusal error={record.error} />
        <Button className="justify-self-start" disabled={record.isPending} onClick={() => record.mutate(result)}>{record.isPending ? 'Saving…' : `Record ${result === 'passed' ? 'pass' : 'fail'}`}</Button>
      </Notice>}
    </>}
  </Section>
}

function OnlineTest({ id, dates, onDone }: FormProps) {
  const [date, setDate] = useState('')
  const [result, setResult] = useState<Result | ''>('')
  const save = useChange((value: Result) => unwrap(api.POST('/api/learners/{learner_id}/tests', {
    params: { path: { learner_id: id } }, body: { kind: 'learners', test_on: date, result: value },
  })), { onSuccess: (_, value) => onDone(`Online Learner’s Licence test recorded as ${value}`) })
  return <Section id="online" title="Record an online Learner’s Licence test">
    <UnsavedChanges when={(date !== '' || result !== '') && !save.isPending && !save.isSuccess} />
    <p>This is the official online test, not practice in FirstGear.</p>
    <form className="grid max-w-xl gap-3 sm:grid-cols-2" onSubmit={(event) => { event.preventDefault(); if (result && !save.isPending) save.mutate(result) }}>
      <Field label="Test date">{(control) => <Input {...control} type="date" required max={isoDay(dates.now)} value={date} onChange={(event) => setDate(event.target.value)} />}</Field>
      <Field label="Result">{(control) => <NativeSelect {...control} required value={result} onChange={(event) => setResult(event.target.value as Result)}>
        <option value="" disabled>Choose a result</option><option value="passed">Passed</option><option value="failed">Failed</option></NativeSelect>}</Field>
      <div className="grid justify-items-start gap-2 sm:col-span-2"><Refusal error={save.error} /><Button type="submit" disabled={save.isPending}>{save.isPending ? 'Saving…' : 'Save online test'}</Button></div>
    </form>
  </Section>
}

const allTasks = ['eligibility', 'appointment', 'reservation', 'result', 'renewal', 'online'] as const
type Task = typeof allTasks[number]
const names: Record<Task, string> = {
  eligibility: 'Overview', appointment: 'RTO appointment', reservation: 'Car reservation', result: 'Driving result', renewal: 'Licence', online: 'Online test',
}

function Tests({ id, name }: { id: string; name: string }) {
  const [params, update] = useQueryState()
  const [done, setDone] = useState('')
  const [licence, progress, bill] = [useLicenceDates(id), useProgress(id), useBill(id)]
  return <Loaded query={licence} what="licence and tests">{(dates) => {
    const test = latestDriving(dates)
    const pending = test?.result === 'pending' ? test : undefined
    const step = nextTestStep(dates)
    // Eligibility counts on the day of the test, so an appointment can be recorded before the window opens.
    const canArrange = Boolean(dates.licence && dates.earliest_driving_test_on && dates.expiry_warning !== 'expired' && test?.result !== 'passed' && !pending)
    const available = (dates.has_licence_track ? ['eligibility', ...(canArrange ? ['appointment'] : []), ...(pending ? ['reservation', 'result'] : []), 'renewal', 'online'] : ['renewal']) as Task[]
    const asked = oneOf<Task>(params.get('task'), allTasks, dates.has_licence_track ? 'eligibility' : 'renewal')
    const task = available.includes(asked) ? asked : available[0]
    const form: FormProps = { id, name, dates, onDone: (text) => { setDone(text); update({ task: null, test: null }) } }
    const change = (value: string) => { setDone(''); update({ task: value }, { push: true }) }
    const nextTask = step.task && available.includes(step.task) ? step.task : null
    return <>
      {done && <Outcome title={done} />}
      <TestState dates={dates} bill={bill} readiness={{ data: progress.data && progress.data.test_ready, isError: progress.isError }} />
      {available.length > 1 && <Choices label="Task" value={task} onChange={change} options={available.map((value) => [value, names[value]] as const)} />}
      {asked === 'appointment' && !canArrange && <Notice tone="warning"><p><b>No appointment can be recorded now.</b> {pending ? 'One is already recorded.' : step.detail ?? step.title}</p></Notice>}
      {task === 'eligibility' && <>
        {nextTask && <Button className="justify-self-start" onClick={() => change(nextTask)}>{{ appointment: 'Record RTO appointment', reservation: 'Reserve a car', result: 'Record the result', renewal: 'Record the licence' }[nextTask]}</Button>}
        <LicenceDatesCard dates={dates} />
      </>}
      {task === 'appointment' && <Appointment {...form} />}
      {task === 'reservation' && pending && <Reservation {...form} test={pending} />}
      {task === 'result' && pending && <ResultForm {...form} test={pending} />}
      {task === 'renewal' && <RecordLicence key={dates.licence?.number} learnerId={id} dates={dates} />}
      {task === 'online' && <OnlineTest {...form} />}
      {dates.has_licence_track && <Section id="attempts" title="Attempts"><Attempts tests={[...dates.tests].sort((a, b) => testDate(b).localeCompare(testDate(a)))} /></Section>}
    </>
  }}</Loaded>
}

export const LearnerTests = () => <LearnerRecord part="Licence and tests">{({ id, name }) => <Tests key={id} id={id} name={name} />}</LearnerRecord>
