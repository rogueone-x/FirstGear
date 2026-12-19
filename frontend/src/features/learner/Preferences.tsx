import { Label } from '@/shared/ui/label'
import { Textarea } from '@/shared/ui/textarea'
import { NativeSelect } from '@/shared/ui/native-select'
import { Checkbox } from '@/shared/ui/checkbox'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Controller, useFieldArray, useForm, useWatch } from 'react-hook-form'
import { useState } from 'react'
import { BackLink, TaskLink, UnsavedChanges } from '@/app/navigation'
import { profileKey, useLearnerProfile } from '@/features/learner/learnerProfile'
import { lessonTime } from '@/features/learner/lessonTime'
import { api, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { Button } from '@/shared/ui/button'
import { Loaded, Notice, PageHeader, Refusal } from '@/shared/ui/page'
import { Input } from '@/shared/ui/input'
import { useMe } from '@/shared/useMe'

type Profile = components['schemas']['Profile']
type Values = components['schemas']['ProfileInput']
const weekdays = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
const kindName = { cant: 'Required · can’t do', prefer: 'Preferred · when possible' }
const warningText = {
  LEARNER_AVAILABLE: 'Overlaps a time marked “Can’t do”.',
  WOMAN_INSTRUCTOR: 'The assigned instructor is not a woman.',
  PICKUP_CHANGED: 'The booking’s pick-up arrangement does not match the saved preference.',
}

function formValues(profile: Profile): Values {
  const { pickup_address, pickup_area, woman_instructor_must, availability } = profile
  return { pickup_address, pickup_area, woman_instructor_must, availability }
}

/** A learner's weekly times and needs. Office uses the same one, on the learner's schedule. */
export function PreferencesEditor({ profile, lessonPath }: { profile: Profile; lessonPath: (id: string, startsAt: string) => string }) {
  const queryClient = useQueryClient()
  const { control, register, handleSubmit, reset, formState: { isDirty, dirtyFields } } = useForm<Values>({
    defaultValues: formValues(profile),
    values: formValues(profile),
    resetOptions: { keepDirtyValues: true },
  })
  const { fields, append, remove } = useFieldArray({ control, name: 'availability' })
  const rows = useWatch({ control, name: 'availability' })
  const [editing, edit] = useState<string | null>(null)
  const [removed, setRemoved] = useState<Values['availability'][number] | null>(null)
  // A time that was just added has no id of its own until the form gives it one.
  const last = fields.at(-1)
  const adding = editing === 'new' || (editing === last?.id && !rows[fields.length - 1]?.from_time)
  if (editing === 'new' && last && !rows[fields.length - 1]?.from_time) edit(last.id)
  const setEditing = edit
  const order = fields.map((_, index) => index).filter((index) => rows[index]).sort((a, b) => editing ? a - b
    : rows[a].weekday - rows[b].weekday || rows[a].from_time.localeCompare(rows[b].from_time))
  const take = (index: number) => { setRemoved(rows[index]); remove(index); save.reset() }
  const hasPickup = Boolean(useWatch({ control, name: 'pickup_address' })?.trim())

  const save = useMutation({
    mutationFn: (values: Values) => unwrap(api.PUT('/api/learners/{learner_id}/profile', {
      params: { path: { learner_id: profile.id } },
      body: { ...values, availability: dirtyFields.availability ? values.availability : profile.availability },
    })),
    onSuccess(updated) {
      queryClient.setQueryData(profileKey(profile.id), updated)
      reset(formValues(updated))
      setEditing(null)
      setRemoved(null)
      void queryClient.invalidateQueries({ queryKey: ['course-slots', profile.id] })
      void queryClient.invalidateQueries({ queryKey: ['move-slots'] })
    },
  })

  return (
    <div className="grid min-w-0 gap-5">
      <UnsavedChanges when={isDirty && !save.isPending} />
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
            <h2>Every week</h2>
            <p>We never offer a time that is <b>Required</b> to be free. We use a <b>Preferred</b> time when we can.</p>
          </div>
          {fields.length === 0 && <p>No weekly times. Any time is offered.</p>}
          <ul className="divide-y border-y empty:hidden">
            {order.map((index) => {
              const field = fields[index]
              const row = rows[index]
              if (editing !== field.id) return <li key={field.id} className="flex flex-wrap items-center gap-x-3 py-1">
                <span className="mr-auto">{weekdays[row.weekday]} · {row.from_time.slice(0, 5)}–{row.to_time.slice(0, 5)} · <b>{kindName[row.kind]}</b></span>
                <Button type="button" variant="ghost" id={`edit-${field.id}`} onClick={() => setEditing(field.id)}>Edit<span className="sr-only"> {weekdays[row.weekday]} {row.from_time.slice(0, 5)}</span></Button>
                <Button type="button" variant="ghost" onClick={() => take(index)}>Remove<span className="sr-only"> {weekdays[row.weekday]} {row.from_time.slice(0, 5)}</span></Button>
              </li>
              return <li key={field.id} className="py-3"><fieldset className="grid min-w-0 gap-2 sm:grid-cols-2">
                <legend className="mb-2 text-sm font-medium">{row.from_time ? `Edit ${weekdays[row.weekday]}` : 'New weekly time'}</legend>
                <div className="grid gap-1">
                  <Label htmlFor={`${field.id}-day`}>Day</Label>
                  <NativeSelect id={`${field.id}-day`} autoFocus {...register(`availability.${index}.weekday`, { valueAsNumber: true })}>
                    {weekdays.map((day, value) => <option key={day} value={value}>{day}</option>)}
                  </NativeSelect>
                </div>
                <div className="grid gap-1">
                  <Label htmlFor={`${field.id}-kind`}>Type</Label>
                  <NativeSelect id={`${field.id}-kind`} {...register(`availability.${index}.kind`)}>
                    <option value="cant">{kindName.cant}</option><option value="prefer">{kindName.prefer}</option>
                  </NativeSelect>
                </div>
                <Label className="grid min-w-0 gap-1">From
                  <Input type="time" required className="min-w-0" {...register(`availability.${index}.from_time`)} /></Label>
                <Label className="grid min-w-0 gap-1">To
                  <Input type="time" required className="min-w-0" {...register(`availability.${index}.to_time`)} /></Label>
                <Button type="button" variant="outline" className="justify-self-start" disabled={!row.from_time || !row.to_time}
                  onClick={() => setEditing(null)}>Done</Button>
              </fieldset></li>
            })}
          </ul>
          {removed && <p role="status" className="flex flex-wrap items-center gap-2">{weekdays[removed.weekday]} {removed.from_time.slice(0, 5)} removed.
            <Button type="button" variant="outline" onClick={() => { append(removed); setRemoved(null) }}>Undo</Button></p>}
          <Button type="button" variant="outline" className="justify-self-start" disabled={fields.length >= 100 || adding}
            onClick={() => { append({ kind: 'cant', weekday: 0, from_time: '', to_time: '' }); setEditing('new'); save.reset() }}>
            Add time
          </Button>
          <p className="text-muted-foreground">Existing bookings don’t move automatically.</p>
          <Refusal error={save.error} />
          {save.isSuccess && <p role="status">Availability saved. No booking was moved.</p>}
          <Button type="submit" className="justify-self-start" disabled={!isDirty || save.isPending}>{save.isPending ? 'Saving…' : 'Save availability'}</Button>
        </fieldset>
      </form>
      {profile.lesson_warnings.length > 0 && (
        <Notice tone="warning">
          <h2>Bookings that don’t match</h2>
          <p>These bookings are still in place. Open one to move it.</p>
          <ul className="grid gap-3 text-sm">
            {profile.lesson_warnings.map((warning) => (
              <li key={warning.lesson_id}>
                <TaskLink back="Availability" id={`warning-${warning.lesson_id}`} className="underline" to={lessonPath(warning.lesson_id, warning.starts_at)}>{lessonTime(warning.starts_at, warning.ends_at)}</TaskLink>
                <ul className="list-disc pl-5">{warning.reasons.map((reason) => <li key={reason}>{warningText[reason]}</li>)}</ul>
              </li>
            ))}
          </ul>
        </Notice>
      )}
    </div>
  )
}

export function Preferences() {
  const me = useMe()
  const profile = useLearnerProfile(me.data?.learner?.id)
  return (
    <div className="grid min-w-0 gap-4">
      <PageHeader back={<BackLink to="/learner/lessons" label="Schedule" />} title="Availability" />
      <Loaded query={profile} what="your availability">{(data) =>
        <PreferencesEditor key={data.id} profile={data} lessonPath={(id) => `/learner/lessons/${id}`} />}</Loaded>
    </div>
  )
}
