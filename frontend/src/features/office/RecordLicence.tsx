import { Card } from '@/shared/ui/card'
import { ErrorMessage } from '@/shared/ui/feedback'
import { zodResolver } from '@hookform/resolvers/zod'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import { useId } from 'react'
import { z } from 'zod'
import type { LicenceDates } from '@/features/learner/licenceDates'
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

export function RecordLicence({ learnerId, dates }: { learnerId: string; dates: LicenceDates }) {
  const queryClient = useQueryClient()
  const formId = useId()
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
        queryClient.invalidateQueries({ queryKey: ['enquiry'] }),
        queryClient.invalidateQueries({ queryKey: ['licence', learnerId] }),
        queryClient.invalidateQueries({ queryKey: ['learners'] }),
        queryClient.invalidateQueries({ queryKey: ['course-draft', learnerId] }),
      ])
    },
  })
  return (
    <Card asChild className="grid gap-3 p-4 sm:p-5"><section>
      <h2 className="text-lg font-semibold">{dates.licence ? 'Correct licence details' : 'Record licence'}</h2>
      <p className="mt-2 text-sm text-muted-foreground">
        {dates.has_licence_track
          ? 'Enter the issue date printed on the licence. The test opens after 30 days and validity lasts six calendar months.'
          : 'Record the issue and expiry dates printed on the full licence.'}
      </p>
      <form noValidate className="mt-4 grid gap-4" onSubmit={handleSubmit((values) => save.mutate(values))}>
        <div className="grid gap-2">
          <Label htmlFor={`${formId}-number`}>Licence number</Label>
          <Input id={`${formId}-number`} className="h-11" aria-invalid={Boolean(errors.number)} aria-describedby={`${formId}-number-error`} {...register('number')} />
          <p id={`${formId}-number-error`} className="text-sm text-destructive empty:hidden">{errors.number?.message}</p>
        </div>
        <div className="grid gap-2">
          <Label htmlFor={`${formId}-issue`}>Issue date</Label>
          <Input id={`${formId}-issue`} type="date" className="h-11" aria-invalid={Boolean(errors.issued_on)} aria-describedby={`${formId}-issue-error`} {...register('issued_on')} />
          <p id={`${formId}-issue-error`} className="text-sm text-destructive empty:hidden">{errors.issued_on?.message}</p>
        </div>
        {!dates.has_licence_track && (
          <div className="grid gap-2">
            <Label htmlFor={`${formId}-expiry`}>Expiry date</Label>
            <Input id={`${formId}-expiry`} type="date" className="h-11" aria-invalid={Boolean(errors.expires_on)} aria-describedby={`${formId}-expiry-error`} {...register('expires_on')} />
            <p id={`${formId}-expiry-error`} className="text-sm text-destructive empty:hidden">{errors.expires_on?.message}</p>
          </div>
        )}
        {save.isError && <ErrorMessage className="text-sm text-destructive">{save.error.message}</ErrorMessage>}
        {save.isSuccess && <p role="status" className="text-sm">Licence details saved.</p>}
        <Button type="submit" className="h-11 justify-self-start" disabled={save.isPending}>
          {save.isPending ? 'Saving…' : 'Save licence details'}
        </Button>
      </form>
    </section></Card>
  )
}
