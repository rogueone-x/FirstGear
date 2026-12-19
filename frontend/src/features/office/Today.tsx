import { Button } from '@/shared/ui/button'
import { Label } from '@/shared/ui/label'
import { Input } from '@/shared/ui/input'
import { useQuery } from '@tanstack/react-query'
import { useState, type ReactNode } from 'react'
import { Attention } from '@/features/office/Attention'
import { ChangeLesson } from '@/features/office/ChangeLesson'
import { RecoveryPlan } from '@/features/office/RecoveryPlan'
import { api, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { useToken } from '@/shared/session'
import { cn } from 'cn'
import { Badge } from '@/shared/ui/badge'
import { Card } from '@/shared/ui/card'
import { ErrorMessage, Loading } from '@/shared/ui/feedback'

type Day = components['schemas']['Day']
type Lesson = components['schemas']['DayLesson']
type Interval = components['schemas']['DayInterval']
type Plan = components['schemas']['RecoveryPlan']

const zone = 'Asia/Kolkata'
const firstMinute = 6 * 60
const duration = 14 * 60
const hours = Array.from({ length: 15 }, (_, index) => index + 6)
const dateLabel = new Intl.DateTimeFormat('en-IN', {
  timeZone: zone, weekday: 'long', day: 'numeric', month: 'long', year: 'numeric',
})
const timeLabel = new Intl.DateTimeFormat('en-IN', {
  timeZone: zone, hour: 'numeric', minute: '2-digit', hour12: true,
})

function localMinutes(value: string, date: string) {
  const parts = new Intl.DateTimeFormat('en-GB', {
    timeZone: zone, year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit', hourCycle: 'h23',
  }).formatToParts(new Date(value))
  const part = (type: string) => parts.find((item) => item.type === type)?.value ?? ''
  const localDate = `${part('year')}-${part('month')}-${part('day')}`
  const days = (Date.parse(localDate) - Date.parse(date)) / 86_400_000
  return days * 1440 + Number(part('hour')) * 60 + Number(part('minute'))
}

function position(start: string, end: string, date: string) {
  const from = Math.max(firstMinute, localMinutes(start, date))
  const to = Math.min(firstMinute + duration, localMinutes(end, date))
  if (to <= from) return null
  return { left: `${((from - firstMinute) / duration) * 100}%`,
    width: `${((to - from) / duration) * 100}%` }
}

function time(value: string) {
  return timeLabel.format(new Date(value))
}

function intervalText(interval: Interval) {
  return `${time(interval.starts_at)}–${time(interval.ends_at)}`
}

function lessonText(lesson: Lesson) {
  return `${time(lesson.starts_at)}–${time(lesson.ends_at)} · ${lesson.learner.name}`
}

function Board({ day, view, selected, select, plan }: {
  day: Day
  view: 'vehicles' | 'instructors'
  selected: string | null
  select: (id: string) => void
  plan?: Plan
}) {
  const rows = view === 'vehicles' ? day.vehicles : day.instructors
  const nowPosition = position(day.now, new Date(new Date(day.now).getTime() + 60_000).toISOString(), day.date)
  const links = plan?.items.flatMap((item) => {
    if (!item.is_open || item.chosen === null) return []
    const option = item.options[item.chosen]
    const oldRow = rows.findIndex((row) => row.id === (view === 'vehicles'
      ? item.lesson.vehicle.id : item.lesson.instructor.id))
    const newRow = rows.findIndex((row) => row.id === (view === 'vehicles'
      ? option.vehicle.id : option.instructor.id))
    if (oldRow < 0 || newRow < 0 || !position(option.starts_at, option.ends_at, day.date)
      || !position(item.lesson.starts_at, item.lesson.ends_at, day.date)) return []
    const oldStart = localMinutes(item.lesson.starts_at, day.date)
    const newStart = localMinutes(option.starts_at, day.date)
    return [{
      id: item.id,
      x1: ((oldStart - firstMinute) / duration) * 1000,
      y1: oldRow * 64 + 32,
      x2: ((newStart - firstMinute) / duration) * 1000,
      y2: newRow * 64 + 32,
    }]
  }) ?? []

  return (
    <div className="min-w-0 overflow-x-auto rounded-xl border bg-card focus-visible:ring-2" role="region" aria-label={`${view} day board`} tabIndex={0}>
      <div className="relative min-w-[1360px] tabular-nums">
        <div className="grid h-[39px] grid-cols-[165px_minmax(0,1fr)] items-center bg-muted text-xs text-muted-foreground [&>strong]:pl-4">
          <strong>{view === 'vehicles' ? 'Vehicle' : 'Instructor'}</strong>
          <div className="relative mr-10 h-full [&>span]:absolute [&>span]:top-3 [&>span]:-translate-x-1/2 [&>span]:whitespace-nowrap [&>span:first-child]:translate-x-0">
            {hours.map((hour) => (
              <span key={hour} style={{ left: `${((hour - 6) / 14) * 100}%` }}>
                {hour === 6 ? '6 AM' : hour === 12 ? '12 PM' : hour === 20 ? '8 PM' : hour > 12 ? `${hour - 12}` : hour}
              </span>
            ))}
          </div>
        </div>
        {rows.map((row) => {
          const vehicle = view === 'vehicles' ? day.vehicles.find((item) => item.id === row.id) : null
          const instructor = view === 'instructors'
            ? day.instructors.find((item) => item.id === row.id) : null
          const lessons = day.lessons.filter((lesson) =>
            (view === 'vehicles' ? lesson.vehicle.id : lesson.instructor.id) === row.id)
          const proposals = plan?.items.filter((item) => item.is_open && item.chosen !== null)
            .map((item) => ({ item, option: item.options[item.chosen!] }))
            .filter(({ option }) => option && (view === 'vehicles'
              ? option.vehicle.id : option.instructor.id) === row.id) ?? []
          return (
            <div className="grid h-16 grid-cols-[165px_minmax(0,1fr)] border-t" key={row.id}>
              <div className={cn(
                  "flex min-w-0 flex-col justify-center gap-0.5 border-r px-3 text-xs",
                  vehicle?.out_of_service && "bg-destructive/10 text-destructive"
                )}>
                <b>{row.name}</b>
                {vehicle?.out_of_service && <small>Out of service</small>}
                {instructor && <small>{instructor.leave.length ? 'On leave' : instructor.shifts.length
                  ? instructor.shifts.map(intervalText).join(', ') : 'Off shift'}</small>}
              </div>
              <div className="relative mr-10 bg-[repeating-linear-gradient(90deg,var(--border)_0_1px,transparent_1px_calc(100%/14))]">
                {vehicle?.outages.map((outage, index) => {
                  const style = position(outage.starts_at, outage.ends_at, day.date)
                  return style && <div key={index} className="pointer-events-none absolute inset-y-0 bg-[repeating-linear-gradient(135deg,var(--border)_0_5px,var(--muted)_5px_10px)]" style={style}
                    title={`Out of service · ${intervalText(outage)}`} />
                })}
                {instructor?.shifts.length === 0 && <div className="pointer-events-none absolute inset-y-0 bg-muted/80"
                  style={{ left: 0, width: '100%' }} title="Off shift" />}
                {instructor?.shifts.map((shift, index) => (
                  <div key={`shift-${index}`} className="pointer-events-none absolute inset-y-0 bg-secondary/40"
                    style={position(shift.starts_at, shift.ends_at, day.date) ?? undefined}
                    title={`On shift · ${intervalText(shift)}`} />
                ))}
                {instructor?.shifts.flatMap((shift) => shift.breaks).map((rest, index) => {
                  const style = position(rest.starts_at, rest.ends_at, day.date)
                  return style && <div key={`break-${index}`} className="pointer-events-none absolute inset-y-0 flex items-center overflow-hidden whitespace-nowrap bg-[repeating-linear-gradient(135deg,var(--border)_0_5px,var(--muted)_5px_10px)] text-[.65rem] font-semibold"
                    style={style} title={`Break · ${intervalText(rest)}`}>Break</div>
                })}
                {instructor?.leave.map((absence, index) => {
                  const style = position(absence.starts_at, absence.ends_at, day.date)
                  return style && <div key={`leave-${index}`} className="pointer-events-none absolute inset-y-0 flex items-center overflow-hidden whitespace-nowrap bg-destructive/15 text-[.65rem] font-semibold text-destructive"
                    style={style} title={`On leave · ${intervalText(absence)}`}>On leave</div>
                })}
                {lessons.map((lesson) => {
                  const recovery = plan?.items.find((item) => item.lesson.id === lesson.id)
                  const state = recovery
                    ? recovery.told ? 'Moved' : recovery.chosen === null ? 'Needs a decision' : 'Affected'
                    : null
                  const style = position(lesson.starts_at, lesson.ends_at, day.date)
                  const pickup = lesson.pickup_starts_at
                    ? position(lesson.pickup_starts_at, lesson.starts_at, day.date) : null
                  return (
                    <div key={lesson.id}>
                      {pickup && <div className="absolute inset-y-2 rounded-l border border-r-0 border-ring bg-[repeating-linear-gradient(135deg,var(--ring)_0_2px,var(--muted)_2px_6px)]" style={pickup}
                        title={`Pick-up buffer for ${lesson.learner.name} · starts ${time(lesson.pickup_starts_at!)}`}>
                        <span className="sr-only">Pick-up buffer for {lesson.learner.name}</span>
                      </div>}
                      {style && <Button type="button"
                         size="xs" variant={state === 'Needs a decision' ? 'default' : 'outline'}
                         className={cn(
                           "absolute inset-y-1.5 z-1 h-auto flex-col items-start gap-0 overflow-hidden px-1 py-0 text-left text-[.69rem] leading-tight focus-visible:z-4 [&>span]:max-w-full [&>span]:truncate",
                           state === 'Affected' && "bg-[repeating-linear-gradient(135deg,var(--muted)_0_5px,var(--border)_5px_10px)]",
                           state === 'Moved' && "border-primary/60",
                           selected === lesson.id && "z-3 ring-2 ring-primary ring-offset-1"
                         )}
                        style={style} onClick={() => select(lesson.id)}
                         aria-label={`${state ? `${state}: ` : ''}${lessonText(lesson)}, ${lesson.instructor.name}, ${lesson.vehicle.name}${lesson.pickup_starts_at ? ', pick-up buffer' : ''}`}>
                         {state && <small>{state === 'Moved' ? '✓ Moved' : state}</small>}
                         <b>{lesson.learner.name}</b>
                         <span>{view === 'vehicles' ? lesson.instructor.name : lesson.vehicle.name}</span>
                       </Button>}
                    </div>
                  )
                })}
                {proposals.map(({ item, option }) => {
                  const style = position(option.starts_at, option.ends_at, day.date)
                  return style && <div key={item.id} className="pointer-events-none absolute inset-y-1 z-2 flex flex-col justify-center overflow-hidden rounded-md border-2 border-dashed border-primary bg-card px-1 text-[.65rem] leading-tight whitespace-nowrap [&>small]:font-bold" style={style}
                    aria-label={`Proposed for ${item.lesson.learner.name}: ${option.vehicle.name} with ${option.instructor.name} at ${time(option.starts_at)}`}>
                    <small>↖ Proposed · {item.lesson.learner.name}</small>
                    <span>{time(option.starts_at)} · {option.vehicle.name}</span>
                  </div>
                })}
                {nowPosition && <div className="pointer-events-none absolute inset-y-0 z-2 w-0.5 bg-destructive" style={{ left: nowPosition.left }}
                  title={`Current time · ${time(day.now)}`} />}
              </div>
            </div>
          )
        })}
        {links.length > 0 && <svg className="pointer-events-none absolute top-[39px] left-[165px] z-3 h-[calc(100%-39px)] w-[calc(100%-165px-2.5rem)] stroke-primary stroke-2 [&_line]:[stroke-dasharray:5_4] [&_line]:[vector-effect:non-scaling-stroke]" aria-hidden="true"
          viewBox={`0 0 1000 ${rows.length * 64}`} preserveAspectRatio="none">
          {links.map((link) => <line key={link.id}
            x1={link.x1} y1={link.y1} x2={link.x2} y2={link.y2} />)}
        </svg>}
      </div>
    </div>
  )
}

export function Today() {
  const token = useToken()
  const [date, setDate] = useState('')
  const [view, setView] = useState<'vehicles' | 'instructors'>('vehicles')
  const [selected, setSelected] = useState<string | null>(null)
  const [notice, setNotice] = useState<ReactNode>(null)
  const [selectedPlan, setSelectedPlan] = useState<string | null>(null)
  const attention = useQuery({
    queryKey: ['attention', token],
    queryFn: () => unwrap(api.GET('/api/attention')),
    enabled: token !== null,
    refetchInterval: 4_000,
  })
  const firstBreakdown = attention.data?.find((item) => item.kind === 'breakdown')
  const planId = selectedPlan ?? firstBreakdown?.action.target.split('/').at(-1)
  const recovery = useQuery({
    queryKey: ['recovery-plan', planId],
    queryFn: () => unwrap(api.GET('/api/recovery-plans/{plan_id}', {
      params: { path: { plan_id: planId! } },
    })),
    enabled: !!planId,
    refetchInterval: 5_000,
  })
  const { data: day, error, isPending, refetch } = useQuery({
    queryKey: ['office-day', date],
    queryFn: () => unwrap(api.GET('/api/day', { params: { query: date ? { date } : {} } })),
    refetchInterval: 5_000,
  })
  const lesson = day?.lessons.find((item) => item.id === selected)

  return (
    <section className="grid grid-cols-1 gap-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <Badge variant="outline">Office · Day</Badge>
          <h1>Today</h1>
          {day && <p>{dateLabel.format(new Date(`${day.date}T12:00:00+05:30`))}
            {' · '}Current time: {time(day.now)}</p>}
        </div>
        <div className="flex flex-wrap items-end gap-3">
          <Label htmlFor="day-date">Choose a date
          <Input id="day-date" type="date" value={day?.date ?? date}
            onChange={(event) => { setDate(event.target.value); setSelected(null) }} className="h-10" /></Label>
          <div className="flex gap-1 rounded-lg border bg-muted p-1" role="group" aria-label="Show day by">
            <Button type="button" aria-pressed={view === 'vehicles'} variant={view === 'vehicles' ? 'default' : 'ghost'}
              onClick={() => setView('vehicles')}>Vehicles</Button>
            <Button type="button" aria-pressed={view === 'instructors'} variant={view === 'instructors' ? 'default' : 'ghost'}
              onClick={() => setView('instructors')}>Instructors</Button>
          </div>
        </div>
      </div>
      <Attention onPlan={(id) => setSelectedPlan(id ?? '')} />
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="text-lg">{view === 'vehicles' ? 'Vehicles' : 'Instructors'} · 6 AM–8 PM</h2>
        <p className="text-sm text-muted-foreground">Pick-up buffer is striped · Select a lesson for details</p>
      </div>
      {error && <ErrorMessage>
        <p>Couldn’t load the Day. {error.message}</p>
        <Button variant="outline" type="button" onClick={() => void refetch()}>Try again</Button>
      </ErrorMessage>}
      {isPending && <Loading>Loading the Day…</Loading>}
      {day && <Board day={day} view={view} selected={selected}
        select={(id) => { setSelected(id); setNotice('') }} plan={recovery.data} />}
      {notice && <p role="status" className="sticky bottom-2 z-10 rounded-xl border bg-card p-4 shadow-md">{notice}</p>}
      {day && !lesson && <p className="text-sm text-muted-foreground">Select a lesson to see its details.
        {day.lessons.length === 0 && ' No lessons on this date.'}</p>}
      {lesson && <Card asChild className="sticky bottom-2 z-10 block max-h-[75dvh] space-y-2 overflow-auto p-5 shadow-md"><section aria-label="Selected lesson">
        <Button type="button" variant="ghost" className="float-right" onClick={() => setSelected(null)}
          aria-label="Close lesson details">Close</Button>
        <Badge variant="secondary">Selected lesson · {lesson.status.replaceAll('_', ' ')}</Badge>
        <h2>{lesson.learner.name}</h2>
        <p>{time(lesson.starts_at)}–{time(lesson.ends_at)} · {lesson.kind === 'test'
          ? 'Driving test' : `${lesson.kind[0].toUpperCase()}${lesson.kind.slice(1)} lesson`}</p>
        <p>Instructor: {lesson.instructor.name} · Vehicle: {lesson.vehicle.name}</p>
        {lesson.pickup_starts_at && <p className="text-sm text-muted-foreground">Pick-up buffer: {time(lesson.pickup_starts_at)}
          –{time(lesson.starts_at)}{lesson.pickup_address ? ` · ${lesson.pickup_address}` : ''}</p>}
        {lesson.note && <p>Note: {lesson.note}</p>}
        {day && <ChangeLesson key={lesson.id} lesson={lesson} now={day.now}
          onChanged={(changed) => { setSelected(null); setNotice(changed) }} />}
      </section></Card>}
      {planId && <div className="border-t pt-6" aria-label="Recovery Plan below the Day board">
        <RecoveryPlan dockedPlanId={planId} />
      </div>}
    </section>
  )
}
