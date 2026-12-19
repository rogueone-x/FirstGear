import { useMutation, useQuery } from '@tanstack/react-query'
import { useId, useState } from 'react'
import { z } from 'zod'
import { lessonTime } from '@/features/learner/lessonTime'
import { api, ApiError, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { Button } from '@/shared/ui/button'
import { Input } from '@/shared/ui/input'

type Option = components['schemas']['Option']
type Lesson = components['schemas']['LearnerLesson']
const ref = z.object({ id: z.string(), name: z.string() })
const optionSchema = z.object({
  instructor: ref, vehicle: ref, starts_at: z.iso.datetime({ offset: true }), ends_at: z.iso.datetime({ offset: true }),
  reason: z.string(),
})
const BATCH = 8
const optionKey = (option: Pick<Option, 'starts_at' | 'instructor' | 'vehicle'>) =>
  `${option.starts_at}/${option.instructor.id}/${option.vehicle.id}`

export function BookLesson({ learnerId, today, onBooked, replacing, onClose }: {
  learnerId: string
  today: string
  onBooked: () => Promise<void>
  replacing?: Lesson
  onClose?: () => void
}) {
  const dateId = useId()
  const [date, setDate] = useState(replacing?.starts_at.slice(0, 10) ?? today)
  const [selected, select] = useState<Option | null>(null)
  const [limit, setLimit] = useState(BATCH)
  const [freshOptions, setFreshOptions] = useState<Option[] | null>(null)
  const slots = useQuery({
    queryKey: ['course-slots', learnerId, date, replacing?.id],
    queryFn: ({ signal }) => unwrap(api.GET('/api/slots', {
      params: { query: { learner_id: learnerId, from: date, to: date, replacing: replacing?.id } }, signal,
    })),
    enabled: date !== '' && date >= today && freshOptions === null,
  })
  const booking = useMutation({
    mutationFn: (option: Option) => {
      const slot = {
        instructor_id: option.instructor.id, vehicle_id: option.vehicle.id, starts_at: option.starts_at,
      }
      return replacing
        ? unwrap(api.POST('/api/lessons/{lesson_id}/move', {
          params: { path: { lesson_id: replacing.id } }, body: slot,
        }))
        : unwrap(api.POST('/api/lessons', { body: { learner_id: learnerId, kind: 'course', ...slot } }))
    },
    onSuccess: onBooked,
    onError(error) {
      if (error instanceof ApiError && error.code === 'SLOT_TAKEN') {
        const parsed = z.array(optionSchema).safeParse(error.options)
        setFreshOptions(parsed.success ? parsed.data : [])
        select(null)
        setLimit(BATCH)
      }
      if (error instanceof ApiError && error.code === 'NO_LESSONS_LEFT') select(null)
    },
  })
  const options = (freshOptions ?? (date && date >= today ? slots.data?.options : undefined))
    ?.filter((option) => !replacing || optionKey(option) !== optionKey(replacing))
  const currentChoice = selected
    ? options?.find((option) => optionKey(option) === optionKey(selected))
    : replacing && !freshOptions ? options?.[0] : undefined

  return (
    <form className="grid gap-3 rounded-lg border p-3" onSubmit={(event) => {
      event.preventDefault()
      if (currentChoice && !booking.isPending) booking.mutate(currentChoice)
    }}>
      <h3 className="font-semibold">{replacing ? 'Choose another time' : 'Book a course lesson'}</h3>
      <label htmlFor={dateId} className="text-sm">Search by date</label>
      <Input id={dateId} type="date" className="h-11 min-w-0" value={date} min={today} disabled={booking.isPending}
        onChange={(event) => {
          setDate(event.target.value)
          select(null)
          setLimit(BATCH)
          setFreshOptions(null)
          booking.reset()
        }} />
      {date && date < today && <p role="alert">Choose today or a later date.</p>}
      {booking.isError && <p role="alert">{booking.error.message}</p>}
      {freshOptions === null && date && date >= today && slots.isPending && (
        <p role="status">Finding free times…</p>
      )}
      {freshOptions === null && slots.isError && (
        <>
          <p role="alert">{slots.error.message}</p>
          <Button type="button" variant="outline" className="h-11" onClick={() => void slots.refetch()}>
            Try again
          </Button>
        </>
      )}
      {options?.length === 0 && (
        <p role="status" className="text-muted-foreground">No free times found. Try another date.</p>
      )}
      {options && options.length > 0 && (
        <fieldset disabled={booking.isPending} className="grid min-w-0 gap-2">
          <legend className="mb-2 text-sm font-medium">
            {freshOptions ? 'Fresh options' : 'Free times'}
          </legend>
          {options.slice(0, limit).map((option) => (
            <label key={optionKey(option)} className="flex min-h-11 items-center gap-3 rounded border p-2 text-sm">
              <input name="slot" type="radio" className="size-4 shrink-0" checked={currentChoice === option}
                onChange={() => select(option)} />
              <span className="min-w-0 wrap-anywhere">
                <span className="block font-medium">{lessonTime(option.starts_at, option.ends_at)}</span>
                {option.instructor.name} · {option.vehicle.name}
                {replacing && <span className="block text-muted-foreground">{option.reason}</span>}
              </span>
            </label>
          ))}
          {limit < options.length && (
            <Button type="button" variant="outline" className="h-11" onClick={() => setLimit(limit + BATCH)}>
              Show more times
            </Button>
          )}
        </fieldset>
      )}
      <Button type="submit" className="h-11" disabled={!currentChoice || booking.isPending}>
        {booking.isPending ? 'Saving…' : replacing ? 'Confirm change' : 'Confirm booking'}
      </Button>
      {onClose && (
        <Button type="button" variant="outline" className="h-11" disabled={booking.isPending} onClick={onClose}>
          Keep original time
        </Button>
      )}
    </form>
  )
}
