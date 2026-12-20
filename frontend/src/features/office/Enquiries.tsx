import { useState } from 'react'
import { Link, Navigate, useNavigate, useParams } from 'react-router'
import { BackLink, oneOf, UnsavedChanges, useQueryState, useTaskState } from '@/app/navigation'
import { BookLesson } from '@/features/learner/BookLesson'
import { kindText, statusText } from '@/features/learner/LessonDetails'
import { lessonTime } from '@/features/learner/lessonTime'
import { useLicenceDates } from '@/features/learner/licenceDates'
import { Enrol } from '@/features/office/Enrol'
import { licences, vehicles } from '@/features/office/enquiryText'
import { lessonPath } from '@/features/office/queries'
import { RecordLicence } from '@/features/office/RecordLicence'
import { HandledRepeats, RepeatEnquiry, useEnquiry } from '@/features/office/RepeatEnquiry'
import { api, ApiError, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { count, dateText, dayAndTime, isoDay } from '@/shared/format'
import { Button } from '@/shared/ui/button'
import { Field } from '@/shared/ui/field'
import { Input } from '@/shared/ui/input'
import { NativeSelect } from '@/shared/ui/native-select'
import { CallLink, Choices, Facts, Loaded, Notice, Outcome, PageHeader, Refusal, Section, useChange } from '@/shared/ui/page'
import { Textarea } from '@/shared/ui/textarea'

type Person = components['schemas']['Enquiry']
type Intake = components['schemas']['EnquiryInput']
const sources = { call: 'Call', walk_in: 'Walk-in', whatsapp: 'WhatsApp' }
// Only the public form sets the last one.
const allSources: Record<string, string> = { ...sources, website: 'Website' }
const back = <BackLink to="/office/people?view=enquiries" label="People" />

export function NewEnquiry() {
  const navigate = useNavigate()
  const prefill = useTaskState()?.prefill ?? ''
  const isPhone = /^[+\d][\d\s()-]*$/.test(prefill)
  const [values, setValues] = useState({
    name: isPhone ? '' : prefill, phone: isPhone ? prefill : '', email: '', source: '', wants: '', licence: '', pickup: '',
  })
  const [touched, setTouched] = useState(false)
  const set = (name: keyof typeof values) => (event: { target: { value: string } }) => { setTouched(true); setValues({ ...values, [name]: event.target.value }) }
  const open = (id: string, done: string) => void navigate(`/office/learners/enquiries/${id}`, { replace: true, state: { committed: true, done } })
  const create = useChange(() => unwrap(api.POST('/api/enquiries', { body: {
    name: values.name, phone: values.phone, email: values.email, pickup_address: values.pickup,
    source: values.source as Intake['source'], wants: values.wants as Intake['wants'],
    self_reported_licence_status: values.licence as Intake['self_reported_licence_status'],
  } })), {
    onSuccess: (person) => open(person.id, 'created'),
    onError(error) {
      const id = error instanceof ApiError && error.code === 'ALREADY_EXISTS' && error.options[0]?.id
      if (typeof id === 'string') open(id, 'existing')
    },
  })
  const field = create.error instanceof ApiError ? create.error.field : null
  const wrong = (name: string) => field === name ? create.error?.message : undefined
  return <div className="mx-auto grid max-w-2xl gap-4">
    <UnsavedChanges when={touched && !create.isPending && !create.isSuccess} />
    <PageHeader back={back} title="New enquiry" context="If the phone number is already known, we open that person instead." />
    <form className="grid gap-3 sm:grid-cols-2" onSubmit={(event) => { event.preventDefault(); if (!create.isPending) create.mutate() }}>
      <Field label="Name" error={wrong('name')}>{(control) => <Input {...control} required maxLength={100} value={values.name} onChange={set('name')} />}</Field>
      <Field label="Phone" error={wrong('phone')}>{(control) => <Input {...control} type="tel" required maxLength={32} value={values.phone} onChange={set('phone')} />}</Field>
      <Field label="How they contacted us">{(control) => <NativeSelect {...control} required value={values.source} onChange={set('source')}>
        <option value="" disabled>Choose</option>{Object.entries(sources).map(([key, text]) => <option key={key} value={key}>{text}</option>)}</NativeSelect>}</Field>
      <Field label="Wants to learn">{(control) => <NativeSelect {...control} required value={values.wants} onChange={set('wants')}>
        <option value="" disabled>Choose</option>{Object.entries(vehicles).map(([key, text]) => <option key={key} value={key}>{text}</option>)}</NativeSelect>}</Field>
      <Field label="Licence they say they have" help="Not verified. Office records the real licence later." className="sm:col-span-2">{(control) => <NativeSelect {...control} required value={values.licence} onChange={set('licence')}>
        <option value="" disabled>Choose</option>{(['none', 'learners', 'full'] as const).map((key) => <option key={key} value={key}>{licences[key]}</option>)}</NativeSelect>}</Field>
      <Field label="Email (optional)" error={wrong('email')}>{(control) => <Input {...control} type="email" value={values.email} onChange={set('email')} />}</Field>
      <Field label="Pick-up address (optional)">{(control) => <Input {...control} value={values.pickup} onChange={set('pickup')} />}</Field>
      <div className="grid justify-items-start gap-2 sm:col-span-2"><Refusal error={create.error} />
        <Button type="submit" disabled={create.isPending}>{create.isPending ? 'Saving…' : 'Save enquiry'}</Button></div>
    </form>
  </div>
}

function FollowUp({ person, onDone }: { person: Person; onDone: () => void }) {
  const [note, setNote] = useState('')
  const save = useChange(() => unwrap(api.POST('/api/enquiries/{person_id}/follow-ups', {
    params: { path: { person_id: person.id } }, body: { note },
  })), { onSuccess: () => { setNote(''); onDone() } })
  return <form className="grid max-w-2xl gap-2" onSubmit={(event) => { event.preventDefault(); if (!save.isPending) save.mutate() }}>
    <UnsavedChanges when={note !== '' && !save.isPending} />
    <Field label="Follow-up note" help="What was said, and what happens next. Other Office staff can read it.">{(control) => <Textarea {...control} required rows={3} value={note} onChange={(event) => setNote(event.target.value)} />}</Field>
    <Refusal error={save.error} />
    <Button type="submit" className="justify-self-start" disabled={save.isPending}>{save.isPending ? 'Saving…' : 'Save follow-up'}</Button>
  </form>
}

function TrialFacts({ person: { trial_lesson: trial } }: { person: Person }) {
  if (!trial) return <p>No trial lesson.</p>
  return <p>{kindText(trial.kind)} · <Link className="text-primary underline" to={lessonPath(trial.id, isoDay(trial.starts_at))}>{lessonTime(trial.starts_at, trial.ends_at)}</Link> · {trial.instructor.name} · {trial.vehicle.name} · {statusText(trial.status)}</p>
}

/** The one free trial, which needs a licence that Office has seen. */
function Trial({ person, onDone }: { person: Person; onDone: (text: string) => void }) {
  const licence = useLicenceDates(person.trial_lesson ? undefined : person.id)
  const [type, setType] = useState<'car' | 'scooter' | ''>('')
  const both = person.wants === 'both'
  if (person.trial_lesson) return <Section id="trial" title="Trial lesson"><TrialFacts person={person} /><p>Each person has one free trial lesson.</p></Section>
  return <Section id="trial" title="Book the free trial lesson">
    <Loaded query={licence} what="the recorded licence">{(dates) => dates.road_lessons_bookable
      ? <>
        {both && <><p>They want to learn both, and have one free trial. Choose what it is for.</p>
          <Choices label="Trial lesson in" value={type} onChange={setType} options={[['car', 'Car, 45 minutes'], ['scooter', 'Scooter, 30 minutes']]} /></>}
        {(!both || type) && <BookLesson key={type} learnerId={person.id} today={person.today} kind="trial" vehicleType={type || undefined} onBooked={(text) => onDone(`Trial lesson confirmed: ${text}`)} />}
      </>
      : <><p>A trial is on the road, so a valid licence has to be recorded first.</p><RecordLicence learnerId={person.id} dates={dates} /></>}</Loaded>
  </Section>
}

function History({ person }: { person: Person }) {
  return <Section id="history" title={`Follow-ups (${person.follow_ups.length})`}>
    {person.follow_ups.length === 0 ? <p>No follow-ups recorded.</p>
      : <ul className="divide-y border-y">{person.follow_ups.toReversed().map((row) => <li key={row.id} className="py-2">
        <p className="whitespace-pre-wrap">{row.note}</p><p className="text-[.8125rem] text-muted-foreground">{row.by.email}, {dayAndTime(row.created_at)}</p></li>)}</ul>}
  </Section>
}

const tasks = ['follow-up', 'trial', 'enrol', 'licence'] as const
const taskNames = { 'follow-up': 'Record follow-up', trial: 'Book trial', enrol: 'Enrol', licence: 'Record licence' }

export function EnquiryDetail() {
  const { id = '' } = useParams()
  const [params, update] = useQueryState()
  const arrived = useTaskState()?.done
  const [done, setDone] = useState('')
  const asked = oneOf(params.get('task'), [...tasks, 'history'], '')
  const person = useEnquiry(id)
  const licence = useLicenceDates(asked === 'licence' ? id : undefined)
  return <div className="mx-auto grid max-w-4xl gap-5">
    {person.data === undefined && <PageHeader back={back} title="Enquiry" />}
    <Loaded query={person} what="this enquiry">{(data) => {
      // Once enrolled, the learner's record is where the work is. What came before stays readable.
      if (!data.is_enquiry && asked !== 'history') return <Navigate replace to={`/office/learners/${id}`} state={arrived === 'existing' ? { done: 'existing' } : null} />
      const open = (task: string | null) => { setDone(''); update({ task }, { push: true }) }
      const latest = data.follow_ups.at(-1)
      return <>
        <PageHeader back={data.is_enquiry ? back : <BackLink to={`/office/learners/${id}`} label={data.name} />} title={data.name}
          context={data.is_enquiry ? `Enquiry · ${allSources[data.source] ?? 'Source not recorded'}, ${dayAndTime(data.created_at)}` : 'Previous enquiry'}
          actions={<CallLink name={data.name} phone={data.phone} primary={asked === 'follow-up'} />} />
        {arrived === 'existing' && !done && <Notice role="status"><p><b>This phone number is already on record</b>, so no second enquiry was made.</p></Notice>}
        {arrived === 'created' && !done && <Outcome title="Enquiry saved" />}
        {done && <Outcome title={done} />}
        <RepeatEnquiry person={data} />
        {data.is_enquiry && asked && asked !== 'history' ? <>
          {asked === 'follow-up' && <FollowUp person={data} onDone={() => { setDone('Follow-up saved'); update({ task: null }) }} />}
          {asked === 'trial' && <Trial person={data} onDone={(text) => { setDone(text); update({ task: null }) }} />}
          {asked === 'enrol' && <Enrol person={data} />}
          {asked === 'licence' && <Loaded query={licence} what="the licence">{(dates) => <RecordLicence learnerId={id} dates={dates} />}</Loaded>}
          <div className="flex flex-wrap gap-2 border-t pt-3">{tasks.filter((task) => task !== asked).map((task) => <Button key={task} variant="ghost" onClick={() => open(task)}>{taskNames[task]}</Button>)}</div>
        </> : data.is_enquiry && <div className="flex flex-wrap gap-2">{tasks.filter((task) => task !== 'trial' || !data.trial_lesson).map((task, index) =>
          <Button key={task} variant={index === 0 ? 'default' : 'outline'} onClick={() => open(task)}>{taskNames[task]}</Button>)}</div>}
        {latest && asked === 'follow-up' && <p><span className="block text-[.8125rem] text-muted-foreground">Last of {count(data.follow_ups.length, 'follow-up')} · {dateText(isoDay(latest.created_at))}</span>{latest.note}</p>}
        <Facts facts={[
          ['Wants to learn', vehicles[data.wants] ?? 'Not recorded'],
          ['Licence, as they told us', `${licences[data.self_reported_licence_status]} · not verified`],
          ['Email', data.email || 'Not recorded'], ['Pick-up', data.pickup_address || 'Not recorded'],
          ['Trial', <TrialFacts key="trial" person={data} />],
        ]} />
        {asked !== 'follow-up' && asked !== 'enrol' && asked !== 'trial' && <><HandledRepeats person={data} /><History person={data} /></>}
      </>
    }}</Loaded>
  </div>
}
