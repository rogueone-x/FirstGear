import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { useNavigate } from 'react-router'
import { UnsavedChanges } from '@/app/navigation'
import { useLicenceDates } from '@/features/learner/licenceDates'
import { RecordLicence } from '@/features/office/RecordLicence'
import { api, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { count, money } from '@/shared/format'
import { Button } from '@/shared/ui/button'
import { Field } from '@/shared/ui/field'
import { Input } from '@/shared/ui/input'
import { NativeSelect } from '@/shared/ui/native-select'
import { Loaded, Refusal, Section, useChange } from '@/shared/ui/page'

type InputData = components['schemas']['EnrolInput']

/** Turns an enquiry into a learner. The invitation is sent too, but enrolment never depends on it. */
export function Enrol({ person }: { person: components['schemas']['Enquiry'] }) {
  const navigate = useNavigate()
  const [code, setCode] = useState('')
  const [lessons, setLessons] = useState('1')
  const [email, setEmail] = useState('')
  const [method, setMethod] = useState('')
  const courses = useQuery({ queryKey: ['courses'], queryFn: () => unwrap(api.GET('/api/courses')) })
  const refresher = code === 'refresher'
  const needsFull = refresher && !person.has_full_licence
  const dates = useLicenceDates(needsFull ? person.id : undefined)
  const enrol = useChange((body: InputData) => unwrap(api.POST('/api/learners/{learner_id}/enrol', {
    params: { path: { learner_id: person.id } }, body,
  })), {
    onSuccess: () => void navigate(`/office/learners/${person.id}`, { replace: true, state: { committed: true, done: 'enrolled' } }),
  })
  return <Section id="enrol" title={`Enrol ${person.name}`}>
    <UnsavedChanges when={(code !== '' || email !== '' || method !== '') && !enrol.isPending && !enrol.isSuccess} />
    <Loaded query={courses} what="courses">{(all) => {
      const selected = all.find((row) => row.code === code)
      const half = selected && Math.floor(selected.price_paise * (refresher ? Number(lessons) : 1) / 2)
      return <form className="grid max-w-xl gap-3" onSubmit={(event) => {
        event.preventDefault()
        enrol.mutate({
          course: code, ...(!person.email && { email }), ...(refresher && { lessons: Number(lessons) }),
          ...(method && { payment_method: method as InputData['payment_method'] }),
        })
      }}>
        <Field label="Course">{(control) => <NativeSelect {...control} required value={code} onChange={(event) => setCode(event.target.value)}>
          <option value="" disabled>Choose a course</option>
          {all.map((row) => <option key={row.code} value={row.code}>{row.name} · {money(row.price_paise)}{row.included_lessons ? ` for ${count(row.included_lessons, 'lesson')}` : ' per lesson'}</option>)}
        </NativeSelect>}</Field>
        {refresher && <Field label="Number of lessons">{(control) => <Input {...control} type="number" required min={1} value={lessons} onChange={(event) => setLessons(event.target.value)} />}</Field>}
        {person.email ? <p>The invitation goes to <b>{person.email}</b>.</p>
          : <Field label="Email" help="The invitation to set a password goes here.">{(control) => <Input {...control} type="email" required value={email} onChange={(event) => setEmail(event.target.value)} />}</Field>}
        <Field label="First payment (optional)" help={half ? `Half of the course price: ${money(half)}. Choose a method only if it has been received.` : 'Choose a course first.'}>
          {(control) => <NativeSelect {...control} disabled={!selected} value={method} onChange={(event) => setMethod(event.target.value)}>
            <option value="">Nothing received yet</option>
            {(['cash', 'card', 'upi'] as const).map((value) => <option key={value} value={value}>{half ? `${money(half)} by ` : ''}{{ cash: 'cash', card: 'card', upi: 'UPI' }[value]}</option>)}
          </NativeSelect>}</Field>
        <Refusal error={enrol.error} />
        {needsFull && <p>A Refresher course needs a full licence on record. Record it below first.</p>}
        <Button className="justify-self-start" disabled={needsFull || enrol.isPending}>{enrol.isPending ? 'Enrolling…' : 'Enrol and send invitation'}</Button>
      </form>
    }}</Loaded>
    {needsFull && <Loaded query={dates} what="the licence">{() => <RecordLicence guard={false} learnerId={person.id} dates={{ has_licence_track: false, licence: null }} />}</Loaded>}
  </Section>
}
