import { useQuery } from '@tanstack/react-query'
import { useId, useState } from 'react'
import { money } from '@/features/learner/bill'
import { lessonOptionsSchema, optionKey, type LessonOption as Option } from '@/features/learner/lessonOptions'
import { lessonTime } from '@/features/learner/lessonTime'
import { api, ApiError, unwrap } from '@/shared/api/client'
import { addDays, clockTime, isDate, isoDay, noon, shortDay } from '@/shared/format'
import { Button } from '@/shared/ui/button'
import { Loading } from '@/shared/ui/feedback'
import { Input } from '@/shared/ui/input'
import { Label } from '@/shared/ui/label'
import { Notice, Refusal, useChange } from '@/shared/ui/page'
import { RadioGroup, RadioGroupItem } from '@/shared/ui/radio-group'

const PER_DAY = 4
const MORE = 8
const WEEK = 6

/** One row for each time and instructor, with the best vehicle for it. The server ranks them best first. */
function distinct(options: Option[]) {
  const seen = new Set<string>()
  return options.filter(({ starts_at, instructor }) => {
    const key = `${starts_at}/${instructor.id}`
    return seen.has(key) ? false : seen.add(key)
  })
}

/** Valid times over the next week, by day. Nothing is booked until one is confirmed. */
export function BookLesson({ learnerId, today, kind = 'course', vehicleType, price, onBooked }: {
  learnerId: string
  today: string
  kind?: 'course' | 'trial' | 'extra'
  /** For a trial, when the person wants to learn both. */
  vehicleType?: 'car' | 'scooter'
  price?: number | null
  onBooked: (what: string) => void
}) {
  const dateId = useId()
  const [from, setFrom] = useState(today)
  const [day, setDay] = useState('')
  const [selected, select] = useState<string | null>(null)
  const [extra, setExtra] = useState<Record<string, number>>({})
  const [fresh, setFresh] = useState<Option[] | null>(null)
  const [first, last] = day ? [day, day] : [from, addDays(from, WEEK)]
  const slots = useQuery({
    queryKey: ['slots', kind, vehicleType, learnerId, first, last],
    queryFn: ({ signal }) => unwrap(api.GET('/api/slots', {
      params: { query: { learner_id: learnerId, kind, vehicle_type: vehicleType, from: first, to: last } }, signal,
    })),
    enabled: fresh === null,
  })
  const booking = useChange((option: Option) => unwrap(api.POST('/api/lessons', { body: {
    learner_id: learnerId, kind, instructor_id: option.instructor.id, vehicle_id: option.vehicle.id, starts_at: option.starts_at,
  } })), {
    onSuccess: (_, option) => onBooked(`${lessonTime(option.starts_at, option.ends_at)} with ${option.instructor.name} in ${option.vehicle.name}.`),
    onError(error) {
      if (!(error instanceof ApiError)) return
      if (error.code === 'SLOT_TAKEN') {
        const parsed = lessonOptionsSchema.safeParse(error.options)
        setFresh(parsed.success ? parsed.data : [])
      }
      if (error.code === 'SLOT_TAKEN' || error.code === 'NO_LESSONS_LEFT') select(null)
    },
  })
  const options = fresh ?? slots.data?.options
  const current = options?.find((option) => optionKey(option) === selected)
  const days = [...new Set(options?.map((option) => isoDay(option.starts_at)))].sort()
  const range = day ? shortDay(noon(day)) : `${shortDay(noon(first))} to ${shortDay(noon(last))}`
  function search(next: { from?: string; day?: string }) {
    setFrom(next.from ?? from); setDay(next.day ?? ''); select(null); setFresh(null); setExtra({}); booking.reset()
  }

  return (
    <form className="grid gap-4" onSubmit={(event) => {
      event.preventDefault()
      if (current && !booking.isPending) booking.mutate(current)
    }}>
      <div className="flex flex-wrap items-end gap-2">
        <Button type="button" aria-pressed={!day && from === today} variant={!day && from === today ? 'default' : 'outline'}
          disabled={booking.isPending} onClick={() => search({ from: today })}>Next 7 days</Button>
        <div className="grid gap-1"><Label htmlFor={dateId}>Or pick a date</Label>
          <Input id={dateId} type="date" className="w-44" min={today} value={day} disabled={booking.isPending}
            onChange={(event) => { const value = event.target.value; if (!value || (isDate(value) && value >= today)) search({ day: value }) }} /></div>
      </div>
      <Refusal error={booking.error} />
      {fresh === null && slots.isPending && <Loading>Finding times, {range}…</Loading>}
      {fresh === null && slots.isError && <div className="grid justify-items-start gap-2"><Refusal error={slots.error} />
        <Button type="button" variant="outline" onClick={() => void slots.refetch()}>Try again</Button></div>}
      {options?.length === 0 && <Notice role="status">
        <p><b>No bookable times, {range}.</b> {slots.data?.closest.length && slots.data.closest.every((option) => option.breaks.includes('LICENCE_VALID'))
          ? 'A valid licence is needed on the lesson date. Ask Office.'
          : slots.data?.closest.some((option) => option.breaks.every((need) => need === 'LEARNER_AVAILABLE'))
            ? 'There are times outside your weekly availability. Changing it may help.' : 'Every time is taken or doesn’t fit.'}</p>
        <Button type="button" variant="outline" className="justify-self-start" onClick={() => search({ from: addDays(last, 1) })}>Search next 7 days</Button>
      </Notice>}
      {days.length > 0 && <>
        <p>{fresh ? 'That time has just been taken. These are the closest now.' : <>Earliest: <b>{shortDay(noon(days[0]))}</b>. Searched {range}.</>}</p>
        <RadioGroup aria-label="Available times" value={current ? selected! : ''} disabled={booking.isPending} onValueChange={select} className="grid gap-4">
          {days.map((date) => {
            const all = distinct(options!.filter((option) => isoDay(option.starts_at) === date))
            const shown = all.slice(0, PER_DAY + (extra[date] ?? 0))
            return <div key={date} role="group" aria-label={shortDay(noon(date))}>
              <h2 className="pb-1">{shortDay(noon(date))}</h2>
              <div className="divide-y border-y">{shown.map((option) => <Label key={optionKey(option)} className="flex min-h-11 items-center gap-3 px-1 py-2 font-normal hover:bg-muted/60 has-[[data-state=checked]]:bg-muted">
                <RadioGroupItem value={optionKey(option)} />
                <span><b className="font-medium tabular-nums">{clockTime(option.starts_at)}–{clockTime(option.ends_at)}</b> · {option.instructor.name} · {option.vehicle.name}</span>
              </Label>)}</div>
              {shown.length < all.length && <Button type="button" variant="ghost" onClick={() => setExtra({ ...extra, [date]: (extra[date] ?? 0) + MORE })}>Show more times on {shortDay(noon(date))}</Button>}
            </div>
          })}
        </RadioGroup>
        {!fresh && !day && <Button type="button" variant="outline" className="justify-self-start" onClick={() => search({ from: addDays(last, 1) })}>Search next 7 days</Button>}
      </>}
      {current && <div className="sticky bottom-20 grid gap-2 rounded-lg border bg-card p-3 shadow-sm">
        <p><b>{lessonTime(current.starts_at, current.ends_at)}</b> with {current.instructor.name} in {current.vehicle.name}{' · '}
          {price ? `${money(price)} including GST` : kind === 'trial' ? 'Free' : 'Included in the course'}</p>
        <Button type="submit" disabled={booking.isPending}>{booking.isPending ? 'Booking…' : kind === 'trial' ? 'Confirm trial lesson' : 'Confirm booking'}</Button>
      </div>}
    </form>
  )
}
