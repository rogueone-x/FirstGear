import { Card } from '@/shared/ui/card'
import { ErrorMessage } from '@/shared/ui/feedback'
import { Label } from '@/shared/ui/label'
import { NativeSelect } from '@/shared/ui/native-select'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useId, useState } from 'react'
import { useNavigate } from 'react-router'
import { useLicenceDates } from '@/features/learner/licenceDates'
import { api, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { Button } from '@/shared/ui/button'
import { Input } from '@/shared/ui/input'
import { RecordLicence } from './RecordLicence'

type InputData = components['schemas']['EnrolInput']

export function Enrol({ person }: { person: components['schemas']['Enquiry'] }) {
  const cache = useQueryClient()
  const navigate = useNavigate()
  const formId = useId()
  const [code, setCode] = useState('')
  const [count, setCount] = useState('1')
  const courses = useQuery({ queryKey: ['courses'], queryFn: () => unwrap(api.GET('/api/courses')) })
  const selected = courses.data?.find(row => row.code === code)
  const refresher = code === 'refresher'
  const needsFull = refresher && !person.has_full_licence
  const dates = useLicenceDates(needsFull ? person.id : undefined)
  const enrol = useMutation({
    mutationFn: (body: InputData) => unwrap(api.POST('/api/learners/{learner_id}/enrol', {
      params: { path: { learner_id: person.id } }, body,
    })),
    onSuccess: result => {
      if (!result.email_sent) window.alert('Enrolled, but the password email could not be sent.')
      void cache.invalidateQueries()
      navigate(`/office/learners/${person.id}`)
    },
  })
  if (courses.isPending) return <p>Loading courses…</p>
  if (courses.isError) return <ErrorMessage>{courses.error.message}</ErrorMessage>
  if (!courses.data.length) return <p>No courses available.</p>
  return <Card asChild className="grid gap-3 p-4 sm:p-5"><section>
    <h2 className="text-lg font-semibold">Enrol in a course</h2>
    <form className="grid gap-3" onSubmit={event => {
      event.preventDefault()
      const form = new FormData(event.currentTarget)
      const method = form.get('method') as InputData['payment_method']
      enrol.mutate({ course: code, ...(!person.email && { email: String(form.get('email')) }),
        ...(refresher && { lessons: Number(count) }), ...(method && { payment_method: method }) })
    }}>
      {!person.email && <Label>Email<Input name="email" type="email" required /></Label>}
      <div className="grid gap-2">
        <Label htmlFor={`${formId}-course`}>Course</Label>
        <NativeSelect id={`${formId}-course`} required value={code} onChange={e => setCode(e.target.value)}>
          <option value="">Select course</option>
          {courses.data.map(row => <option key={row.code} value={row.code}>{row.name} · ₹{row.price_paise / 100}
            {row.included_lessons ? ` for ${row.included_lessons} lessons` : ' per lesson'}</option>)}
        </NativeSelect>
      </div>
      {refresher && <Label>Number of lessons<Input type="number" required min={1} value={count} onChange={e => setCount(e.target.value)} /></Label>}
      <div className="grid gap-2">
        <Label htmlFor={`${formId}-method`}>First half received {selected && `· ₹${Math.floor(selected.price_paise * (refresher ? Number(count) : 1) / 2) / 100}`}</Label>
        <NativeSelect id={`${formId}-method`} name="method">
          <option value="">No payment</option><option value="cash">Cash</option>
          <option value="card">Card</option><option value="upi">UPI</option>
        </NativeSelect>
      </div>
      {enrol.isError && <ErrorMessage>{enrol.error.message}</ErrorMessage>}
      <Button disabled={needsFull || enrol.isPending}>Enrol and email password link</Button>
    </form>
    {needsFull && (dates.data
      ? <RecordLicence learnerId={person.id} dates={{ ...dates.data, has_licence_track: false, licence: null }} />
      : <p>{dates.error?.message ?? 'Checking full licence…'}</p>)}
  </section></Card>
}
