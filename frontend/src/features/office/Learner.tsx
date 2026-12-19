import { zodResolver } from '@hookform/resolvers/zod'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import { Link, useParams } from 'react-router'
import { z } from 'zod'
import { useLearnerProfile } from '@/features/learner/learnerProfile'
import { useDraft } from '@/features/learner/courseDraft'
import { DraftedSchedule } from '@/features/learner/DraftedSchedule'
import { useLicenceDates, type LicenceDates } from '@/features/learner/licenceDates'
import { LicenceDatesCard, LicenceLoadError } from '@/features/learner/LicenceDatesCard'
import { PreferencesEditor } from '@/features/learner/Preferences'
import { LearnerTests } from '@/features/office/LearnerTests'
import { api, unwrap } from '@/shared/api/client'
import { Button } from '@/shared/ui/button'
import { Input } from '@/shared/ui/input'
import { Label } from '@/shared/ui/label'

const schema = z.object({
  number: z.string().trim().min(1, 'Enter the licence number.').max(50),
  issued_on: z.iso.date('Enter a valid issue date.'),
  expires_on: z.union([z.literal(''), z.iso.date('Enter a valid expiry date.')]),
})
type DatesForm = z.infer<typeof schema>

function RecordLicence({ learnerId, dates }: { learnerId: string; dates: LicenceDates }) {
  const queryClient = useQueryClient()
  const { register, handleSubmit, formState: { errors } } = useForm<DatesForm>({
    resolver: zodResolver(schema),
    defaultValues: {
      number: dates.licence?.number ?? '', issued_on: dates.licence?.issued_on ?? '',
      expires_on: dates.licence?.expires_on ?? '',
    },
  })
  const save = useMutation({
    mutationFn: (values: DatesForm) => unwrap(api.POST('/api/learners/{learner_id}/licences', {
      params: { path: { learner_id: learnerId } },
      body: {
        number: values.number, issued_on: values.issued_on,
        kind: dates.has_licence_track ? 'learners' : 'full',
        ...(!dates.has_licence_track && values.expires_on ? { expires_on: values.expires_on } : {}),
      },
    })),
    onSuccess: async () => {
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ['licence', learnerId] }),
        queryClient.invalidateQueries({ queryKey: ['learners'] }),
        queryClient.invalidateQueries({ queryKey: ['course-draft', learnerId] }),
      ])
    },
  })
  return (
    <section className="rounded-lg border p-4">
      <h2 className="text-lg font-semibold">{dates.licence ? 'Correct licence details' : 'Record licence'}</h2>
      <p className="mt-2 text-sm text-muted-foreground">
        {dates.has_licence_track
          ? 'Enter the issue date printed on the licence. The test opens after 30 days and validity lasts six calendar months.'
          : 'Record the issue and expiry dates printed on the full licence.'}
      </p>
      <form noValidate className="mt-4 grid gap-4" onSubmit={handleSubmit((values) => save.mutate(values))}>
        <div className="grid gap-2">
          <Label htmlFor="number">Licence number</Label>
          <Input id="number" className="h-11" aria-invalid={Boolean(errors.number)} aria-describedby="number-error" {...register('number')} />
          <p id="number-error" className="text-sm text-destructive empty:hidden">{errors.number?.message}</p>
        </div>
        <div className="grid gap-2">
          <Label htmlFor="issued_on">Issue date</Label>
          <Input id="issued_on" type="date" className="h-11" aria-invalid={Boolean(errors.issued_on)} aria-describedby="issue-error" {...register('issued_on')} />
          <p id="issue-error" className="text-sm text-destructive empty:hidden">{errors.issued_on?.message}</p>
        </div>
        {!dates.has_licence_track && (
          <div className="grid gap-2">
            <Label htmlFor="expires_on">Expiry date</Label>
            <Input id="expires_on" type="date" className="h-11" aria-invalid={Boolean(errors.expires_on)} aria-describedby="expiry-error" {...register('expires_on')} />
            <p id="expiry-error" className="text-sm text-destructive empty:hidden">{errors.expires_on?.message}</p>
          </div>
        )}
        {save.isError && <p role="alert" className="text-sm text-destructive">{save.error.message}</p>}
        {save.isSuccess && <p role="status" className="text-sm">Licence details saved.</p>}
        <Button type="submit" className="h-11 justify-self-start" disabled={save.isPending}>
          {save.isPending ? 'Saving…' : 'Save licence details'}
        </Button>
      </form>
    </section>
  )
}

export function Learner() {
  const { learnerId } = useParams<{ learnerId: string }>()
  const profile = useLearnerProfile(learnerId)
  const licence = useLicenceDates(learnerId)
  const draft = useDraft(learnerId)

  return (
    <div className="mx-auto grid max-w-4xl gap-4">
      <Link className="justify-self-start py-2 text-primary underline" to="/office/learners">Back to learners</Link>
      <h1 className="text-2xl font-semibold">{profile.data?.name ?? 'Learner'}</h1>
      {learnerId && <Link className="justify-self-start py-2 text-primary underline" to={`/office/learners/${learnerId}/bill`}>View bill and payments</Link>}
      {profile.data && <p className="text-muted-foreground">{profile.data.phone}</p>}
      {(profile.isPending || licence.isPending) && <p role="status">Loading learner…</p>}
      {profile.isError && <LicenceLoadError message={profile.error.message} retry={() => void profile.refetch()} />}
      {profile.data && <PreferencesEditor key={profile.data.id} profile={profile.data} />}
      {licence.isError && <LicenceLoadError message={licence.error.message} retry={() => void licence.refetch()} />}
      {profile.data && licence.data && learnerId && (
        <>
          <div className="grid items-start gap-4 md:grid-cols-2">
            <LicenceDatesCard dates={licence.data} />
            <RecordLicence key={`${learnerId}-${licence.data.has_licence_track}`} learnerId={learnerId} dates={licence.data} />
          </div>
          {licence.data.has_licence_track && (
            <LearnerTests key={learnerId} learnerId={learnerId} dates={licence.data} />
          )}
          <DraftedSchedule key={learnerId} learnerId={learnerId} draft={draft} />
          {licence.data.reminders.some((reminder) => reminder.failed) && (
            <p role="status" className="rounded-lg border p-4 text-destructive">
              A licence reminder could not be delivered. Check the learner’s email and SMTP settings. The reminder service will retry automatically.
            </p>
          )}
        </>
      )}
    </div>
  )
}
