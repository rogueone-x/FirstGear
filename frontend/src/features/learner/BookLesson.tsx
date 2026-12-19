import { Card } from '@/shared/ui/card'
import { ErrorMessage, Loading } from '@/shared/ui/feedback'
import { Label } from '@/shared/ui/label'
import { RadioGroup, RadioGroupItem } from '@/shared/ui/radio-group'
import { useMutation, useQuery } from '@tanstack/react-query'
import { useId, useState } from 'react'
import { lessonOptionsSchema, optionKey, type LessonOption as Option } from '@/features/learner/lessonOptions'
import { lessonTime } from '@/features/learner/lessonTime'
import { api, ApiError, unwrap } from '@/shared/api/client'
import { Button } from '@/shared/ui/button'
import { Input } from '@/shared/ui/input'

const BATCH = 8

import { money } from './bill'

export function BookLesson({ learnerId, today, kind = 'course', price, onBooked }: {
  learnerId: string
  today: string
  kind?: 'course' | 'trial' | 'extra'
  price?: number | null
  onBooked: () => Promise<void>
}) {
  const dateId = useId()
  const [date, setDate] = useState(today)
  const [selected, select] = useState<Option | null>(null)
  const [limit, setLimit] = useState(BATCH)
  const [freshOptions, setFreshOptions] = useState<Option[] | null>(null)
  const slots = useQuery({
    queryKey: [`${kind}-slots`, learnerId, date],
    queryFn: ({ signal }) => unwrap(api.GET('/api/slots', {
      params: { query: { learner_id: learnerId, kind, from: date, to: date } }, signal,
    })),
    enabled: date !== '' && date >= today && freshOptions === null,
  })
  const booking = useMutation({
    mutationFn: (option: Option) => unwrap(api.POST('/api/lessons', { body: {
      learner_id: learnerId,
      kind,
      instructor_id: option.instructor.id,
      vehicle_id: option.vehicle.id,
      starts_at: option.starts_at,
    } })),
    onSuccess: onBooked,
    onError(error) {
      if (error instanceof ApiError && error.code === 'SLOT_TAKEN') {
        const parsed = lessonOptionsSchema.safeParse(error.options)
        setFreshOptions(parsed.success ? parsed.data : [])
        select(null)
        setLimit(BATCH)
      }
      if (error instanceof ApiError && error.code === 'NO_LESSONS_LEFT') select(null)
      if (error instanceof ApiError && error.code === 'ALREADY_EXISTS' && kind === 'trial') {
        void onBooked()
      }
    },
  })
  const options = freshOptions ?? (date && date >= today ? slots.data?.options : undefined)
  const currentChoice = options?.find((option) => selected && optionKey(option) === optionKey(selected))

  return (
    <Card asChild className="grid gap-3 p-4 sm:p-5"><form onSubmit={(event) => {
      event.preventDefault()
      if (currentChoice && !booking.isPending) booking.mutate(currentChoice)
    }}>
      <h3 className="font-semibold">{price ? `Extra Lesson · ${money(price)} including GST`
        : kind === 'trial' ? 'Book a Trial Lesson' : 'Book a course lesson'}</h3>
      <Label htmlFor={dateId} className="text-sm">Search by date</Label>
      <Input id={dateId} type="date" className="h-11 min-w-0" value={date} min={today} disabled={booking.isPending}
        onChange={(event) => {
          setDate(event.target.value)
          select(null)
          setLimit(BATCH)
          setFreshOptions(null)
          booking.reset()
        }} />
      {date && date < today && <ErrorMessage>Choose today or a later date.</ErrorMessage>}
      {booking.isError && <ErrorMessage>{booking.error.message}</ErrorMessage>}
      {freshOptions === null && date && date >= today && slots.isPending && (
        <Loading>Finding free times…</Loading>
      )}
      {freshOptions === null && slots.isError && (
        <>
          <ErrorMessage>{slots.error.message}</ErrorMessage>
          <Button type="button" variant="outline" className="h-11" onClick={() => void slots.refetch()}>
            Try again
          </Button>
        </>
      )}
      {options?.length === 0 && (
        <p role="status" className="text-muted-foreground">
          {kind === 'trial' && slots.data?.closest.some((option) => option.breaks.includes('LICENCE_VALID'))
            ? "A valid Learner's Licence is needed on the lesson date."
            : 'No free times found. Try another date.'}
        </p>
      )}
      {options && options.length > 0 && (
        <fieldset disabled={booking.isPending} className="grid min-w-0 gap-2">
          <legend className="mb-2 text-sm font-medium">
            {freshOptions ? 'Fresh options' : 'Free times'}
          </legend>
          <RadioGroup name="slot" aria-label={freshOptions ? 'Fresh options' : 'Free times'}
            disabled={booking.isPending} value={currentChoice ? optionKey(currentChoice) : ''}
            onValueChange={value => select(options.find(option => optionKey(option) === value)!)}>
            {options.slice(0, limit).map((option) => (
              <Label key={optionKey(option)} className="flex min-h-11 items-center gap-3 rounded-lg border p-3 font-normal has-[[data-state=checked]]:border-primary has-[[data-state=checked]]:bg-muted has-[:disabled]:opacity-60">
                <RadioGroupItem value={optionKey(option)} />
                <span className="min-w-0 wrap-anywhere">
                  <span className="block font-medium">{lessonTime(option.starts_at, option.ends_at)}</span>
                  {option.instructor.name} · {option.vehicle.name}
                </span>
              </Label>
            ))}
          </RadioGroup>
          {limit < options.length && (
            <Button type="button" variant="outline" className="h-11" onClick={() => setLimit(limit + BATCH)}>
              Show more times
            </Button>
          )}
        </fieldset>
      )}
      <Button type="submit" className="h-11" disabled={!currentChoice || booking.isPending}>
        {booking.isPending ? 'Booking…' : kind === 'trial' ? 'Confirm Trial Lesson' : 'Confirm booking'}
      </Button>
    </form></Card>
  )
}
