import { zodResolver } from '@hookform/resolvers/zod'
import { useForm } from 'react-hook-form'
import { z } from 'zod'
import { UnsavedChanges } from '@/app/navigation'
import type { LicenceDates } from '@/features/learner/licenceDates'
import { api, unwrap } from '@/shared/api/client'
import { Button } from '@/shared/ui/button'
import { Field } from '@/shared/ui/field'
import { Input } from '@/shared/ui/input'
import { Outcome, Refusal, Section, useChange } from '@/shared/ui/page'

const schema = z.object({
  number: z.string().trim().min(1, 'Enter the licence number.').max(50),
  issued_on: z.iso.date('Enter a valid issue date.'),
  expires_on: z.union([z.literal(''), z.iso.date('Enter a valid expiry date.')]),
})
type Values = z.infer<typeof schema>

/** Office has seen the licence. This is what makes it count, not what the person said about it. */
export function RecordLicence({ learnerId, dates, guard = true }: {
  learnerId: string
  dates: Pick<LicenceDates, 'licence' | 'has_licence_track'>
  /** Off when another form on the page already asks before leaving. */
  guard?: boolean
}) {
  const full = !dates.has_licence_track
  const { register, handleSubmit, reset, formState: { errors, isDirty } } = useForm<Values>({
    resolver: zodResolver(schema),
    defaultValues: { number: dates.licence?.number ?? '', issued_on: dates.licence?.issued_on ?? '', expires_on: dates.licence?.expires_on ?? '' },
  })
  const save = useChange((values: Values) => unwrap(api.POST('/api/learners/{learner_id}/licences', {
    params: { path: { learner_id: learnerId } },
    body: { number: values.number, issued_on: values.issued_on, kind: full ? 'full' : 'learners', ...(full && values.expires_on ? { expires_on: values.expires_on } : {}) },
  })), { onSuccess: (_, values) => reset(values) })
  const title = full ? 'full licence' : 'Learner’s Licence'
  return <Section id="record-licence" title={`${dates.licence ? 'Renew or correct' : 'Record'} ${title}`}>
    {guard && <UnsavedChanges when={isDirty && !save.isPending} />}
    {save.isSuccess && <Outcome title="Licence saved" />}
    <p>{full ? 'Enter the issue and expiry dates printed on the full licence.'
      : 'Enter the issue date printed on the licence. The driving test opens after 30 days, and the licence lasts six calendar months.'}</p>
    <form noValidate className="grid max-w-xl gap-3 sm:grid-cols-2" onSubmit={handleSubmit((values) => save.mutate(values))}>
      <Field label="Licence number" error={errors.number?.message} className="sm:col-span-2">{(control) => <Input {...control} {...register('number')} />}</Field>
      <Field label="Issue date" error={errors.issued_on?.message}>{(control) => <Input {...control} type="date" {...register('issued_on')} />}</Field>
      {full && <Field label="Expiry date" error={errors.expires_on?.message}>{(control) => <Input {...control} type="date" {...register('expires_on')} />}</Field>}
      <div className="grid justify-items-start gap-2 sm:col-span-2"><Refusal error={save.error} />
        <Button type="submit" disabled={save.isPending}>{save.isPending ? 'Saving…' : 'Save licence'}</Button></div>
    </form>
  </Section>
}
