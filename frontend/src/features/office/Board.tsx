import { useEffect, useRef } from 'react'
import { cn } from 'cn'
import { TaskLink } from '@/app/navigation'
import { kindText } from '@/features/learner/LessonDetails'
import { lessonPath, type Day, type DayLesson as Lesson, type Plan } from '@/features/office/queries'
import type { components } from '@/shared/api/schema'
import { clockTime } from '@/shared/format'

type Interval = components['schemas']['DayInterval']

const zone = 'Asia/Kolkata'
const firstMinute = 6 * 60
const duration = 14 * 60
const hours = Array.from({ length: 15 }, (_, index) => index + 6)
const boardMarks = {
  pickup: 'rounded-l border border-r-0 border-ring bg-[repeating-linear-gradient(135deg,var(--ring)_0_2px,var(--muted)_2px_6px)]',
  striped: 'bg-[repeating-linear-gradient(135deg,var(--border)_0_5px,var(--muted)_5px_10px)]',
  shift: 'bg-secondary/40',
  now: 'w-0.5 bg-destructive',
}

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

const time = clockTime

function intervalText(interval: Interval) {
  return `${time(interval.starts_at)}–${time(interval.ends_at)}`
}

const timeText = (lesson: Lesson) => intervalText(lesson)
const lessonText = (lesson: Lesson) => `${timeText(lesson)} · ${lesson.learner.name}`

export type By = 'vehicle' | 'instructor'
type BoardProps = { day: Day; by: By; plan?: Plan; focused?: string | null; back: string }
const lanes = (day: Day, by: By) => by === 'vehicle' ? day.vehicles : day.instructors
const laneOf = (place: Pick<Lesson, 'vehicle' | 'instructor'>, by: By) => by === 'vehicle' ? place.vehicle.id : place.instructor.id

/** What a plan says about a lesson, in words. */
function planState(plan: Plan | undefined, lesson: Lesson) {
  const item = plan?.items.find((row) => row.lesson.id === lesson.id)
  if (!item) return null
  if (item.told) return 'Moved'
  if (!item.is_open) return null
  return item.chosen === null ? 'Needs a decision' : 'Affected'
}

/** Vehicles or instructors down the side, and one day's hours across. */
export function Board({ day, by, focused = null, plan, back }: BoardProps) {
  const view = by === 'vehicle' ? 'vehicles' : 'instructors'
  const scroller = useRef<HTMLDivElement>(null)
  const start = useRef(day)
  useEffect(() => {
    // Open on the lesson asked for, or else on the present hour, so nobody has to hunt for it.
    const node = scroller.current
    const { lessons, now, date } = start.current
    const at = lessons.find((lesson) => lesson.id === focused)?.starts_at ?? now
    const minutes = localMinutes(at, date)
    if (node && minutes > firstMinute && minutes < firstMinute + duration) {
      const lane = node.scrollWidth - 165
      node.scrollLeft = Math.max(0, ((minutes - firstMinute) / duration) * lane - 120)
    }
  }, [focused])
  const rows = lanes(day, by)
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
    <div ref={scroller} data-keep-scroll="board" className="max-h-[75dvh] min-w-0 overflow-auto rounded-lg border bg-card focus-visible:ring-2 focus-visible:ring-ring" role="region" aria-label={`Schedule by ${by}`} tabIndex={0}>
      <div className="relative min-w-[1360px] tabular-nums">
        <div className="sticky top-0 z-5 grid h-[39px] grid-cols-[165px_minmax(0,1fr)] items-center bg-muted text-xs text-muted-foreground [&>strong]:sticky [&>strong]:left-0 [&>strong]:z-5 [&>strong]:flex [&>strong]:h-full [&>strong]:items-center [&>strong]:bg-muted [&>strong]:pl-3">
          <strong>{view === 'vehicles' ? 'Vehicle' : 'Instructor'}</strong>
          <div className="relative mr-10 h-full [&>span]:absolute [&>span]:top-3 [&>span]:-translate-x-1/2 [&>span]:whitespace-nowrap [&>span:first-child]:translate-x-0">
            {hours.map((hour) => (
              <span key={hour} style={{ left: `${((hour - 6) / 14) * 100}%` }}>
                {hour > 12 ? hour - 12 : hour} {hour < 12 ? 'am' : 'pm'}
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
                  "sticky left-0 z-4 flex min-w-0 flex-col justify-center gap-0.5 border-r bg-card px-3 text-xs",
                  vehicle?.out_of_service && "bg-urgent-surface text-urgent"
                )}>
                <b>{row.name}</b>
                {vehicle?.out_of_service && <small>Out of service</small>}
                {instructor && <small>{instructor.leave.length ? 'On leave' : instructor.shifts.length
                  ? instructor.shifts.map(intervalText).join(', ') : 'Off shift'}</small>}
              </div>
              <div className="relative mr-10 bg-[repeating-linear-gradient(90deg,var(--border)_0_1px,transparent_1px_calc(100%/14))]">
                {lessons.length === 0 && proposals.length === 0 && !instructor?.leave.length && instructor?.shifts.length !== 0 && !vehicle?.out_of_service
                  && <span className="absolute inset-y-0 left-2 flex items-center text-xs text-muted-foreground">No booking shown</span>}
                {vehicle?.outages.map((outage, index) => {
                  const style = position(outage.starts_at, outage.ends_at, day.date)
                  return style && <div key={index} className={cn('pointer-events-none absolute inset-y-0', boardMarks.striped)} style={style}
                    title={`Out of service · ${intervalText(outage)}`} />
                })}
                {instructor?.shifts.length === 0 && <div className="pointer-events-none absolute inset-y-0 bg-muted/80"
                  style={{ left: 0, width: '100%' }} title="Off shift" />}
                {instructor?.shifts.map((shift, index) => (
                  <div key={`shift-${index}`} className={cn('pointer-events-none absolute inset-y-0', boardMarks.shift)}
                    style={position(shift.starts_at, shift.ends_at, day.date) ?? undefined}
                    title={`On shift · ${intervalText(shift)}`} />
                ))}
                {instructor?.shifts.flatMap((shift) => shift.breaks).map((rest, index) => {
                  const style = position(rest.starts_at, rest.ends_at, day.date)
                  return style && <div key={`break-${index}`} className={cn('pointer-events-none absolute inset-y-0 flex items-center overflow-hidden whitespace-nowrap text-[.65rem] font-semibold', boardMarks.striped)}
                    style={style} title={`Break · ${intervalText(rest)}`}>Break</div>
                })}
                {instructor?.leave.map((absence, index) => {
                  const style = position(absence.starts_at, absence.ends_at, day.date)
                  return style && <div key={`leave-${index}`} className="pointer-events-none absolute inset-y-0 flex items-center overflow-hidden whitespace-nowrap bg-destructive/15 text-[.65rem] font-semibold text-destructive"
                    style={style} title={`On leave · ${intervalText(absence)}`}>On leave</div>
                })}
                {lessons.map((lesson) => {
                  const state = planState(plan, lesson)
                  const style = position(lesson.starts_at, lesson.ends_at, day.date)
                  const pickup = lesson.pickup_starts_at
                    ? position(lesson.pickup_starts_at, lesson.starts_at, day.date) : null
                  return (
                    <div key={lesson.id}>
                      {pickup && <div className={cn('absolute inset-y-2', boardMarks.pickup)} style={pickup}
                        title={`Pick-up buffer for ${lesson.learner.name} · starts ${time(lesson.pickup_starts_at!)}`}>
                        <span className="sr-only">Pick-up buffer for {lesson.learner.name}</span>
                      </div>}
                      {style && <TaskLink back={back} id={`lesson-${lesson.id}`} to={lessonPath(lesson.id, day.date)} style={style}
                        className={cn(
                          'absolute inset-y-1.5 z-1 flex flex-col justify-center overflow-hidden rounded-md border bg-background px-1 text-[.69rem] leading-tight shadow-xs hover:bg-muted focus-visible:z-4 focus-visible:ring-2 focus-visible:ring-ring [&>*]:truncate',
                          lesson.kind === 'test' && 'border-2 border-foreground',
                          state === 'Needs a decision' && 'border-2 border-urgent bg-urgent-surface',
                          state === 'Affected' && 'bg-[repeating-linear-gradient(135deg,var(--muted)_0_5px,var(--border)_5px_10px)]',
                          state === 'Moved' && 'border-success',
                          focused === lesson.id && 'z-3 ring-2 ring-ring ring-offset-1',
                        )}
                        aria-label={`${state ? `${state}: ` : ''}${lessonText(lesson)}, ${kindText(lesson.kind)}, ${lesson.instructor.name}, ${lesson.vehicle.name}${lesson.pickup_starts_at ? ', pick-up before' : ''}`}>
                        {(state || lesson.kind === 'test') && <small className="font-semibold">{state ?? 'Test'}</small>}
                        <b>{lesson.learner.name}</b>
                        <span>{by === 'vehicle' ? lesson.instructor.name : lesson.vehicle.name}</span>
                      </TaskLink>}
                    </div>
                  )
                })}
                {proposals.map(({ item, option }) => {
                  const style = position(option.starts_at, option.ends_at, day.date)
                  return style && <div key={item.id} className="pointer-events-none absolute inset-y-1 z-2 flex flex-col justify-center overflow-hidden rounded-md border-2 border-dashed border-primary bg-card px-1 text-[.65rem] leading-tight whitespace-nowrap [&>small]:font-bold" style={style}
                    aria-label={`Proposed for ${item.lesson.learner.name}: ${option.vehicle.name} with ${option.instructor.name} at ${time(option.starts_at)}`}>
                    <small>Proposed · {item.lesson.learner.name}</small>
                    <span>{time(option.starts_at)} · {option.vehicle.name}</span>
                  </div>
                })}
                {nowPosition && <div className={cn('pointer-events-none absolute inset-y-0 z-2', boardMarks.now)} style={{ left: nowPosition.left }}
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


export function Legend({ by }: { by: By }) {
  return <ul aria-label="Schedule legend" className="flex flex-wrap gap-x-3 gap-y-1.5 text-xs text-muted-foreground sm:gap-x-5 sm:gap-y-2 sm:text-[.8125rem] [&>li]:flex [&>li]:items-center [&>li]:gap-1.5 sm:[&>li]:gap-2">
    <li>
      <span aria-hidden="true" className="flex h-5 w-12 shrink-0 items-center">
        <span className={cn('h-4 w-4', boardMarks.pickup)} />
        <span className="flex h-full flex-1 items-center rounded-r-sm border bg-background px-1.5 shadow-xs">
          <span className="h-0.5 w-full rounded-full bg-muted-foreground/50" />
        </span>
      </span>
      Pick-up
    </li>
    {by === 'instructor' && <li>
      <span aria-hidden="true" className={cn('h-5 w-9 shrink-0 border-y', boardMarks.shift)} />
      On shift
    </li>}
    <li>
      <span aria-hidden="true" className={cn('h-5 w-9 shrink-0 border-y', boardMarks.striped)} />
      {by === 'vehicle' ? 'Out of service' : 'Break'}
    </li>
    <li>
      <span aria-hidden="true" className="flex h-5 w-3 shrink-0 justify-center">
        <span className={cn('h-full', boardMarks.now)} />
      </span>
      Now
    </li>
    <li>
      <span aria-hidden="true" className="h-5 w-9 shrink-0 border-y bg-card bg-[repeating-linear-gradient(90deg,var(--border)_0_1px,transparent_1px_12px)]" />
      No booking shown; check availability.
    </li>
  </ul>
}

/** The same day as a list, for reading it without the grid. Every lane is here, also the empty ones. */
export function Agenda({ day, by, plan, back }: BoardProps) {
  return (
    <ul className="divide-y border-y">
      {lanes(day, by).map((lane) => {
        const lessons = day.lessons.filter((lesson) => laneOf(lesson, by) === lane.id)
        const instructor = by === 'instructor' ? day.instructors.find((row) => row.id === lane.id) : undefined
        const vehicle = by === 'vehicle' ? day.vehicles.find((row) => row.id === lane.id) : undefined
        const blocks = [
          ...vehicle?.outages.map((block) => `Out of service ${intervalText(block)}`) ?? [],
          ...instructor?.leave.map((block) => `On leave ${intervalText(block)}`) ?? [],
          ...instructor?.shifts.map((shift) => `On shift ${intervalText(shift)}`) ?? [],
          ...instructor?.shifts.flatMap((shift) => shift.breaks).map((block) => `Break ${intervalText(block)}`) ?? [],
          ...(instructor?.shifts.length === 0 ? ['Off shift'] : []),
        ]
        return (
          <li key={lane.id} className="grid gap-1 py-3 sm:grid-cols-[12rem_minmax(0,1fr)]">
            <div><h3>{lane.name}</h3>{blocks.map((block) => <p key={block} className="text-[.8125rem] text-muted-foreground">{block}</p>)}</div>
            {lessons.length === 0 ? <p className="text-muted-foreground">No booking shown</p> : <ul>
              {lessons.map((lesson) => {
                const state = planState(plan, lesson)
                return <li key={lesson.id}>
                  <TaskLink back={back} id={`agenda-${lesson.id}`} to={lessonPath(lesson.id, day.date)}
                    className="inline-flex min-h-9 flex-wrap items-center gap-x-2 text-primary underline max-md:min-h-11">
                    <span className="tabular-nums">{timeText(lesson)}</span><b className="font-medium">{lesson.learner.name}</b>
                    <span>{by === 'vehicle' ? lesson.instructor.name : lesson.vehicle.name}</span>
                    {lesson.kind !== 'course' && <span>{kindText(lesson.kind)}</span>}{state && <b>{state}</b>}
                  </TaskLink>
                </li>
              })}
            </ul>}
          </li>
        )
      })}
    </ul>
  )
}
