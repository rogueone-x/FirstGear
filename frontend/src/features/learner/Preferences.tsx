import { Card } from '@/shared/ui/card'
import { ErrorMessage, Loading } from '@/shared/ui/feedback'
import { Label } from '@/shared/ui/label'
import { Textarea } from '@/shared/ui/textarea'
import { NativeSelect } from '@/shared/ui/native-select'
import { Checkbox } from '@/shared/ui/checkbox'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Controller, useFieldArray, useForm, useWatch } from 'react-hook-form'
import { Link } from 'react-router'
import { profileKey, useLearnerProfile } from '@/features/learner/learnerProfile'
import { lessonTime } from '@/features/learner/lessonTime'
import { api, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { Button } from '@/shared/ui/button'
import { Input } from '@/shared/ui/input'
import { useMe } from '@/shared/useMe'

type Profile = components['schemas']['Profile']
type Values = components['schemas']['ProfileInput']
const weekdays = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
const warningText = {
  LEARNER_AVAILABLE: 'Overlaps a time marked “Can’t do”.',
  WOMAN_INSTRUCTOR: 'The assigned instructor is not a woman.',
  PICKUP_CHANGED: 'The booking’s pick-up arrangement does not match the saved preference.',
}

function formValues(profile: Profile): Values {
  const { pickup_address, pickup_area, woman_instructor_must, availability } = profile
  return { pickup_address, pickup_area, woman_instructor_must, availability }
}

export function PreferencesEditor({ profile }: { profile: Profile }) {
  const queryClient = useQueryClient()
  const { control, register, handleSubmit, reset, formState: { isDirty, dirtyFields } } = useForm<Values>({
    defaultValues: formValues(profile),
    values: formValues(profile),
    resetOptions: { keepDirtyValues: true },
  })
  const { fields, append, remove } = useFieldArray({ control, name: 'availability' })
  const hasPickup = Boolean(useWatch({ control, name: 'pickup_address' })?.trim())

  const save = useMutation({
    mutationFn: (values: Values) => unwrap(api.PUT('/api/learners/{learner_id}/profile', {
      params: { path: { learner_id: profile.id } },
      body: { ...values, availability: dirtyFields.availability ? values.availability : profile.availability },
    })),
    onSuccess(updated) {
      queryClient.setQueryData(profileKey(profile.id), updated)
      reset(formValues(updated))
      void queryClient.invalidateQueries({ queryKey: ['course-slots', profile.id] })
      void queryClient.invalidateQueries({ queryKey: ['move-slots'] })
    },
  })

  return (
    <Card asChild className="grid min-w-0 gap-4 p-4 sm:p-5"><section>
      <h2 className="text-lg font-semibold">Lesson needs and preferences</h2>
      <form onChange={() => { if (!save.isPending) save.reset() }} onSubmit={handleSubmit((values) => save.mutate(values))}>
        <fieldset disabled={save.isPending} className="grid min-w-0 gap-4">
          <Label className="gap-2">
            Pick-up address (optional)
            <Textarea className="min-h-20" maxLength={1000}
              {...register('pickup_address')} />
            <span className="font-normal text-muted-foreground">Leave blank if no pick-up is needed.</span>
          </Label>
          <Label className="gap-2">
            Pick-up area (optional)
            <Input className="h-11 read-only:bg-muted" maxLength={100} readOnly={!hasPickup} {...register('pickup_area')} />
            <span className="font-normal text-muted-foreground">
              {hasPickup ? 'Helps us suggest instructors who are nearby.' : 'Add a pick-up address to set an area.'}
            </span>
          </Label>
          <Label className="flex min-h-11 items-center gap-2 text-sm font-medium">
            <Controller control={control} name="woman_instructor_must" render={({ field }) => (
              <Checkbox ref={field.ref} checked={field.value} onBlur={field.onBlur} onCheckedChange={field.onChange} />
            )} />
            I need a woman instructor
          </Label>
          <div className="grid gap-2 text-sm">
            <h3 className="font-semibold">Weekly times</h3>
            <p>“Can’t do” and a woman instructor marked as a need are required for the times offered. “Prefer” is used when possible.</p>
            <p className="text-muted-foreground">Times repeat every week in India Standard Time.</p>
          </div>
          {fields.map((field, index) => (
            <fieldset key={field.id} className="grid min-w-0 gap-2 rounded-lg bg-muted/50 p-4">
              <legend className="px-1 text-sm font-medium">Weekly time {index + 1}</legend>
              <div className="grid gap-2">
                <Label htmlFor={`${field.id}-kind`}>Choice</Label>
                <NativeSelect id={`${field.id}-kind`} {...register(`availability.${index}.kind`)}>
                  <option value="cant">Can’t do (required)</option>
                  <option value="prefer">Prefer (when possible)</option>
                </NativeSelect>
              </div>
              <div className="grid gap-2">
                <Label htmlFor={`${field.id}-day`}>Day</Label>
                <NativeSelect id={`${field.id}-day`}
                  {...register(`availability.${index}.weekday`, { valueAsNumber: true })}>
                  {weekdays.map((day, value) => <option key={day} value={value}>{day}</option>)}
                </NativeSelect>
              </div>
              <div className="grid min-w-0 gap-2 sm:grid-cols-2">
                <Label className="grid min-w-0 gap-1 text-sm">Start time
                  <Input type="time" step={1} required className="h-11 min-w-0" {...register(`availability.${index}.from_time`)} />
                </Label>
                <Label className="grid min-w-0 gap-1 text-sm">End time
                  <Input type="time" step={1} required className="h-11 min-w-0" {...register(`availability.${index}.to_time`)} />
                </Label>
              </div>
              <Button type="button" variant="outline" className="h-11" aria-label={`Remove weekly time ${index + 1}`}
                onClick={() => { remove(index); save.reset() }}>Remove time</Button>
            </fieldset>
          ))}
          <Button type="button" variant="outline" className="h-11" disabled={fields.length >= 100 || save.isPending}
            onClick={() => { append({ kind: 'cant', weekday: 0, from_time: '', to_time: '' }); save.reset() }}>
            Add a weekly time
          </Button>
          {save.isError && <ErrorMessage className="text-sm text-destructive">{save.error.message}</ErrorMessage>}
          {save.isSuccess && <p role="status" className="text-sm">Preferences saved.</p>}
          <Button type="submit" className="h-11" disabled={!isDirty || save.isPending}>{save.isPending ? 'Saving…' : 'Save preferences'}</Button>
        </fieldset>
      </form>
      {profile.lesson_warnings.length > 0 && (
        <div className="grid gap-2 rounded-md border p-3" aria-live="polite">
          <h3 className="font-semibold">Lessons to review</h3>
          <p className="text-sm">These lessons don’t match the saved needs. No lesson time was changed.</p>
          <ul className="grid gap-3 text-sm">
            {profile.lesson_warnings.map((warning) => (
              <li key={warning.lesson_id}>
                <strong>{lessonTime(warning.starts_at, warning.ends_at)}</strong>
                <ul className="list-disc pl-5">{warning.reasons.map((reason) => <li key={reason}>{warningText[reason]}</li>)}</ul>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section></Card>
  )
}

export function Preferences() {
  const me = useMe()
  const profile = useLearnerProfile(me.data?.learner?.id)
  return (
    <div className="grid min-w-0 gap-4">
      <Link to="/learner" className="justify-self-start py-2 text-primary underline">Back to Home</Link>
      <h1>Preferences</h1>
      {profile.isPending && <Loading>Loading preferences…</Loading>}
      {profile.isError && (
        <>
          <ErrorMessage>{profile.error.message}</ErrorMessage>
          <Button variant="outline" className="h-11" onClick={() => void profile.refetch()}>Try again</Button>
        </>
      )}
      {profile.data && <PreferencesEditor key={profile.data.id} profile={profile.data} />}
    </div>
  )
}
