import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { UnsavedChanges } from '@/app/navigation'
import { licences, vehicles } from '@/features/office/enquiryText'
import { api, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { dayAndTime } from '@/shared/format'
import { Button } from '@/shared/ui/button'
import { Field } from '@/shared/ui/field'
import { Facts, Loaded, Notice, Outcome, Refusal, Section, Tag, useChange } from '@/shared/ui/page'
import { Textarea } from '@/shared/ui/textarea'

type Person = components['schemas']['Enquiry']
type Repeat = components['schemas']['RepeatEnquiry']

/** One person with everything they have sent, whether or not they have enrolled since. */
export function useEnquiry(id: string) {
  return useQuery({
    queryKey: ['enquiry', id],
    queryFn: () => unwrap(api.GET('/api/enquiries/{person_id}', { params: { path: { person_id: id } } })),
  })
}

/** What they sent this time, against what we have. Nothing on record changes by itself. */
function Differences({ person, repeat }: { person: Person; repeat: Repeat }) {
  const row = (sent: string, recorded: string) => sent.trim().toLowerCase() === recorded.trim().toLowerCase() ? sent
    : <span className="inline-flex flex-wrap items-center gap-x-2">{sent} <Tag tone="warning">Different</Tag>
      <span className="text-[.8125rem]">On record: {recorded || 'nothing'}</span></span>
  return <Facts facts={[
    ['Name', row(repeat.name, person.name)],
    ['Wants to learn', row(vehicles[repeat.wants], vehicles[person.wants] ?? '')],
    ['Licence, as they told us', row(licences[repeat.self_reported_licence_status], licences[person.self_reported_licence_status])],
    ['Email', repeat.email ? row(repeat.email, person.email) : 'Not given'],
  ]} />
}

function Open({ person, repeat, onDone }: { person: Person; repeat: Repeat; onDone: () => void }) {
  const [note, setNote] = useState('')
  const handle = useChange(() => unwrap(api.POST('/api/enquiries/{person_id}/repeats/{repeat_id}/handled', {
    params: { path: { person_id: person.id, repeat_id: repeat.id } }, body: { note },
  })), { onSuccess: () => { setNote(''); onDone() } })
  return <Notice>
    <Section id="repeat-title" title={`${person.name} got in touch again`}>
      <p>They sent the website form and have been waiting since {dayAndTime(repeat.created_at)}. Their record hasn’t been changed.</p>
      <Differences person={person} repeat={repeat} />
      <form className="grid max-w-2xl gap-2" onSubmit={(event) => { event.preventDefault(); if (!handle.isPending) handle.mutate() }}>
        <UnsavedChanges when={note !== '' && !handle.isPending} />
        <Field label="Note (optional)" help="Other Office staff can read it.">{(control) =>
          <Textarea {...control} rows={2} value={note} onChange={(event) => setNote(event.target.value)} />}</Field>
        <Refusal error={handle.error} />
        <Button type="submit" className="justify-self-start" disabled={handle.isPending}>{handle.isPending ? 'Saving…' : 'Mark as handled'}</Button>
      </form>
    </Section>
  </Notice>
}

/** Shown only while someone already on record is waiting for an answer, or was just given one. */
export function RepeatEnquiry({ person }: { person: Person }) {
  const [done, setDone] = useState(false)
  const open = person.repeats.find((repeat) => !repeat.handled_at)
  if (open) return <Open person={person} repeat={open} onDone={() => setDone(true)} />
  return done ? <Outcome title="Marked as handled" /> : null
}

export function LearnerRepeatEnquiry({ learnerId }: { learnerId: string }) {
  const person = useEnquiry(learnerId)
  // Nearly always there is nothing to show, so say nothing until there is, or until it fails.
  if (person.isPending) return null
  return <Loaded query={person} what="whether they got in touch again">{(data) => <RepeatEnquiry person={data} />}</Loaded>
}

export function HandledRepeats({ person }: { person: Person }) {
  const handled = person.repeats.filter((repeat) => repeat.handled_at)
  if (handled.length === 0) return null
  return <Section id="repeats-history" title={`Got in touch again (${handled.length})`}>
    <ul className="divide-y border-y">{handled.toReversed().map((repeat) => <li key={repeat.id} className="py-2">
      <p>Website form, {dayAndTime(repeat.created_at)}</p>
      {repeat.note && <p className="whitespace-pre-wrap">{repeat.note}</p>}
      <p className="text-[.8125rem] text-muted-foreground">Handled by {repeat.handled_by}, {dayAndTime(repeat.handled_at!)}</p></li>)}</ul>
  </Section>
}
