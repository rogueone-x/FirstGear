import { Card } from '@/shared/ui/card'
import { ErrorMessage, Loading } from '@/shared/ui/feedback'
import { Textarea } from '@/shared/ui/textarea'
import { NativeSelect } from '@/shared/ui/native-select'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { Link, useNavigate, useParams } from 'react-router'
import { BookLesson } from '@/features/learner/BookLesson'
import { LessonCard } from '@/features/learner/LessonCard'
import { useLicenceDates } from '@/features/learner/licenceDates'
import { RecordLicence } from '@/features/office/RecordLicence'
import { Enrol } from './Enrol'
import { api, ApiError, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { useToken } from '@/shared/session'
import { Button } from '@/shared/ui/button'
import { Input } from '@/shared/ui/input'
import { Label } from '@/shared/ui/label'

type LicenceStatus = components['schemas']['EnquiryInput']['self_reported_licence_status']
const licenceLabels = {
  none: 'No licence',
  learners: "Learner's licence",
  full: 'Full driving licence',
  unknown: 'Unknown',
}

export function Enquiries() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [name, setName] = useState('')
  const [phone, setPhone] = useState('')
  const [email, setEmail] = useState('')
  const [source, setSource] = useState<'call' | 'walk_in' | 'whatsapp'>('call')
  const [wants, setWants] = useState<'car' | 'scooter'>('car')
  const [licence, setLicence] = useState<LicenceStatus | ''>('')
  const [pickup, setPickup] = useState('')
  const [error, setError] = useState('')
  const create = useMutation({
    mutationFn: (status: LicenceStatus) => unwrap(api.POST('/api/enquiries', {
      body: { name, phone, email, source, wants, self_reported_licence_status: status, pickup_address: pickup },
    })),
    onSuccess: (person) => {
      void queryClient.invalidateQueries({ queryKey: ['learners'] })
      navigate(`/office/learners/enquiries/${person.id}`)
    },
    onError: (err) => {
      if (err instanceof ApiError && err.code === 'ALREADY_EXISTS') {
        const id = err.options[0]?.id
        if (typeof id === 'string') {
          navigate(`/office/learners/enquiries/${id}`)
          return
        }
      }
      setError(err.message)
    },
  })
  function submit(event: FormEvent) {
    event.preventDefault()
    setError('')
    if (licence) create.mutate(licence)
  }
  return (
    <Card asChild className="mx-auto max-w-xl grid gap-4 p-4 sm:p-5"><section>
      <Link className="text-primary underline" to="/office/learners">Back to Learners</Link>
      <h1>New enquiry</h1>
      <form onSubmit={submit} className="space-y-4">
        <div className="space-y-1"><Label htmlFor="enquiry-name">Name</Label>
          <Input id="enquiry-name" required maxLength={100} value={name} onChange={(e) => setName(e.target.value)} /></div>
        <div className="space-y-1"><Label htmlFor="enquiry-phone">Phone</Label>
          <Input id="enquiry-phone" type="tel" required maxLength={32} value={phone} onChange={(e) => setPhone(e.target.value)} /></div>
        <div className="space-y-1"><Label htmlFor="enquiry-email">Email (optional)</Label>
          <Input id="enquiry-email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} /></div>
        <div className="space-y-1"><Label htmlFor="enquiry-source">Source</Label>
          <NativeSelect id="enquiry-source"
            value={source} onChange={(e) => setSource(e.target.value as typeof source)}>
            <option value="call">Call</option><option value="walk_in">Walk-in</option><option value="whatsapp">WhatsApp</option>
          </NativeSelect></div>
        <div className="space-y-1"><Label htmlFor="enquiry-wants">Vehicle wanted</Label>
          <NativeSelect id="enquiry-wants"
            value={wants} onChange={(e) => setWants(e.target.value as typeof wants)}>
            <option value="car">Car</option><option value="scooter">Scooter</option>
          </NativeSelect></div>
        <div className="space-y-1"><Label htmlFor="enquiry-licence">Licence status (self-reported)</Label>
          <NativeSelect id="enquiry-licence" required
            value={licence} onChange={(e) => setLicence(e.target.value as LicenceStatus)}>
            <option value="" disabled>Select licence status</option>
            <option value="none">{licenceLabels.none}</option>
            <option value="learners">{licenceLabels.learners}</option>
            <option value="full">{licenceLabels.full}</option>
          </NativeSelect></div>
        <div className="space-y-1"><Label htmlFor="enquiry-pickup">Pick-up address (optional)</Label>
          <Input id="enquiry-pickup" value={pickup} onChange={(e) => setPickup(e.target.value)} /></div>
        {error && <ErrorMessage>{error}</ErrorMessage>}
        <Button type="submit" className="min-h-11" disabled={create.isPending}>Record enquiry</Button>
      </form>
    </section></Card>
  )
}

export function EnquiryDetail() {
  const { id = '' } = useParams()
  const token = useToken()
  const queryClient = useQueryClient()
  const [note, setNote] = useState('')
  const person = useQuery({
    queryKey: ['enquiry', token, id],
    queryFn: () => unwrap(api.GET('/api/enquiries/{person_id}', { params: { path: { person_id: id } } })),
    enabled: Boolean(token && id),
  })
  const refreshPerson = () => queryClient.invalidateQueries({ queryKey: ['enquiry', token, id] })
  async function refreshTrial() {
    await Promise.all([
      refreshPerson(),
      queryClient.invalidateQueries({ queryKey: ['office-day'] }),
      queryClient.invalidateQueries({ queryKey: ['office-lesson-history', id] }),
    ])
  }
  const followUp = useMutation({
    mutationFn: () => unwrap(api.POST('/api/enquiries/{person_id}/follow-ups', {
      params: { path: { person_id: id } }, body: { note },
    })),
    onSuccess: async () => {
      setNote('')
      await Promise.all([
        refreshPerson(),
        queryClient.invalidateQueries({ queryKey: ['attention', token] }),
      ])
    },
  })
  return (
    <Card asChild className="mx-auto max-w-xl grid gap-4 p-4 sm:p-5"><section>
      <Link className="text-primary underline" to="/office/learners">Back to Learners</Link>
      {person.isPending && <Loading>Loading the record…</Loading>}
      {person.isError && <ErrorMessage>Could not load this record. {person.error.message}</ErrorMessage>}
      {person.data && (
        <>
          <h1>{person.data.name}</h1>
          <p>{person.data.is_enquiry ? 'Enquiry' : 'Learner'} · {person.data.phone}</p>
          <p>Email: {person.data.email || 'Not provided'}</p>
          <p>Source: {person.data.source || 'Not provided'} · Vehicle: {person.data.wants || 'Not provided'}</p>
          <p>Licence status (self-reported): {licenceLabels[person.data.self_reported_licence_status]}</p>
          <p>Pick-up: {person.data.pickup_address || 'Not provided'}</p>
          {person.data.is_enquiry && <Enrol key={`enrol-${id}`} person={person.data} />}
          {(person.data.is_enquiry || person.data.trial_lesson) && (
            <EnquiryTrial key={`trial-${id}`} person={person.data} refreshTrial={refreshTrial} />
          )}
          <h2 className="text-lg font-semibold">Follow-ups</h2>
          {person.data.follow_ups.length === 0 && <p>No follow-ups recorded.</p>}
          <ul className="space-y-2">
            {person.data.follow_ups.map((row) => <Card asChild key={row.id} className="grid gap-3 p-4 sm:p-5"><li>
              <p>{row.note}</p><p className="text-sm text-muted-foreground">{row.by.email}</p>
            </li></Card>)}
          </ul>
          <form className="space-y-2" onSubmit={(event) => { event.preventDefault(); followUp.mutate() }}>
            <Label htmlFor="follow-up-note">Follow-up note</Label>
            <Textarea id="follow-up-note" required value={note} onChange={(e) => setNote(e.target.value)}
              className="min-h-24" />
            {followUp.isError && <ErrorMessage>{followUp.error.message}</ErrorMessage>}
            <Button type="submit" className="min-h-11" disabled={followUp.isPending}>Record follow-up</Button>
          </form>
        </>
      )}
    </section></Card>
  )
}

function EnquiryTrial({ person, refreshTrial }: {
  person: components['schemas']['Enquiry']
  refreshTrial: () => Promise<void>
}) {
  const licence = useLicenceDates(person.is_enquiry && !person.trial_lesson ? person.id : undefined)

  return (
    <section className="space-y-2">
      <h2 className="text-lg font-semibold">Trial Lesson</h2>
      {person.trial_lesson ? <LessonCard lesson={person.trial_lesson} /> : (
        <>
          <p>Free · One per person</p>
          {licence.isPending && <p role="status">Checking the recorded licence…</p>}
          {licence.isError && <ErrorMessage>Could not check the licence. {licence.error.message}</ErrorMessage>}
          {licence.data && (licence.data.road_lessons_bookable ? (
            <BookLesson learnerId={person.id} today={person.today} kind="trial" onBooked={refreshTrial} />
          ) : (
            <>
              <p>A valid Learner's Licence must be recorded before booking a Trial Lesson.</p>
              <RecordLicence learnerId={person.id} dates={licence.data} />
            </>
          ))}
        </>
      )}
    </section>
  )
}
