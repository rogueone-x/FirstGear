import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { Attention } from '@/features/office/Attention'
import { ChangeLesson } from '@/features/office/ChangeLesson'
import { api, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import './today.css'

type Day = components['schemas']['Day']
type Lesson = components['schemas']['DayLesson']
type Interval = components['schemas']['DayInterval']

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

function Board({ day, view, selected, select }: {
  day: Day
  view: 'vehicles' | 'instructors'
  selected: string | null
  select: (id: string) => void
}) {
  const rows = view === 'vehicles' ? day.vehicles : day.instructors
  const nowPosition = position(day.now, new Date(new Date(day.now).getTime() + 60_000).toISOString(), day.date)

  return (
    <div className="day-scroll" role="region" aria-label={`${view} day board`} tabIndex={0}>
      <div className="day-grid">
        <div className="day-axis">
          <strong>{view === 'vehicles' ? 'Vehicle' : 'Instructor'}</strong>
          <div className="day-axis-track">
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
          return (
            <div className="day-row" key={row.id}>
              <div className={`day-row-label ${vehicle?.out_of_service ? 'day-down' : ''}`}>
                <b>{row.name}</b>
                {vehicle?.out_of_service && <small>Out of service</small>}
                {instructor && <small>{instructor.leave.length ? 'On leave' : instructor.shifts.length
                  ? instructor.shifts.map(intervalText).join(', ') : 'Off shift'}</small>}
              </div>
              <div className="day-track">
                {vehicle?.outages.map((outage, index) => {
                  const style = position(outage.starts_at, outage.ends_at, day.date)
                  return style && <div key={index} className="day-outage day-overlay" style={style}
                    title={`Out of service · ${intervalText(outage)}`} />
                })}
                {instructor?.shifts.length === 0 && <div className="day-off day-overlay"
                  style={{ left: 0, width: '100%' }} title="Off shift" />}
                {instructor?.shifts.map((shift, index) => (
                  <div key={`shift-${index}`} className="day-shift day-overlay"
                    style={position(shift.starts_at, shift.ends_at, day.date) ?? undefined}
                    title={`On shift · ${intervalText(shift)}`} />
                ))}
                {instructor?.shifts.flatMap((shift) => shift.breaks).map((rest, index) => {
                  const style = position(rest.starts_at, rest.ends_at, day.date)
                  return style && <div key={`break-${index}`} className="day-break day-overlay"
                    style={style} title={`Break · ${intervalText(rest)}`}>Break</div>
                })}
                {instructor?.leave.map((absence, index) => {
                  const style = position(absence.starts_at, absence.ends_at, day.date)
                  return style && <div key={`leave-${index}`} className="day-leave day-overlay"
                    style={style} title={`On leave · ${intervalText(absence)}`}>On leave</div>
                })}
                {lessons.map((lesson) => {
                  const style = position(lesson.starts_at, lesson.ends_at, day.date)
                  const pickup = lesson.pickup_starts_at
                    ? position(lesson.pickup_starts_at, lesson.starts_at, day.date) : null
                  return (
                    <div key={lesson.id}>
                      {pickup && <div className="day-pickup" style={pickup}
                        title={`Pick-up buffer for ${lesson.learner.name} · starts ${time(lesson.pickup_starts_at!)}`}>
                        <span className="sr-only">Pick-up buffer for {lesson.learner.name}</span>
                      </div>}
                      {style && <button type="button"
                        className={`day-lesson ${selected === lesson.id ? 'day-selected' : ''}`}
                        style={style} onClick={() => select(lesson.id)}
                        aria-label={`${lessonText(lesson)}, ${lesson.instructor.name}, ${lesson.vehicle.name}${lesson.pickup_starts_at ? ', pick-up buffer' : ''}`}>
                        <b>{lesson.learner.name}</b>
                        <span>{view === 'vehicles' ? lesson.instructor.name : lesson.vehicle.name}</span>
                      </button>}
                    </div>
                  )
                })}
                {nowPosition && <div className="day-now" style={{ left: nowPosition.left }}
                  title={`Current time · ${time(day.now)}`} />}
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}

export function Today() {
  const [date, setDate] = useState('')
  const [view, setView] = useState<'vehicles' | 'instructors'>('vehicles')
  const [selected, setSelected] = useState<string | null>(null)
  const [notice, setNotice] = useState('')
  const { data: day, error, isPending, refetch } = useQuery({
    queryKey: ['office-day', date],
    queryFn: () => unwrap(api.GET('/api/day', { params: { query: date ? { date } : {} } })),
    refetchInterval: 5_000,
  })
  const lesson = day?.lessons.find((item) => item.id === selected)

  return (
    <section className="office-day">
      <div className="day-heading">
        <div>
          <p className="day-eyebrow">Office · Day</p>
          <h1>Today</h1>
          {day && <p>{dateLabel.format(new Date(`${day.date}T12:00:00+05:30`))}
            {' · '}Current time: {time(day.now)}</p>}
        </div>
        <div className="day-controls">
          <label htmlFor="day-date">Choose a date</label>
          <input id="day-date" type="date" value={day?.date ?? date}
            onChange={(event) => { setDate(event.target.value); setSelected(null) }} />
          <div className="day-switch" role="group" aria-label="Show day by">
            <button type="button" aria-pressed={view === 'vehicles'}
              onClick={() => setView('vehicles')}>Vehicles</button>
            <button type="button" aria-pressed={view === 'instructors'}
              onClick={() => setView('instructors')}>Instructors</button>
          </div>
        </div>
      </div>
      <Attention />
      <div className="day-section-heading">
        <h2>{view === 'vehicles' ? 'Vehicles' : 'Instructors'} · 6 AM–8 PM</h2>
        <p>Pick-up buffer is striped · Select a lesson for details</p>
      </div>
      {error && <p role="alert">Couldn’t load the Day. {error.message}
        <button type="button" onClick={() => void refetch()}>Try again</button></p>}
      {isPending && <div className="day-loading" role="status">Loading the Day…</div>}
      {day && <Board day={day} view={view} selected={selected}
        select={(id) => { setSelected(id); setNotice('') }} />}
      {notice && <p role="status" className="day-notice">{notice}</p>}
      {day && !lesson && <p className="day-footnote">Select a lesson to see its details.
        {day.lessons.length === 0 && ' No lessons on this date.'}</p>}
      {lesson && <section className="day-details" aria-label="Selected lesson">
        <button type="button" className="day-close" onClick={() => setSelected(null)}
          aria-label="Close lesson details">Close</button>
        <p className="day-eyebrow">Selected lesson · {lesson.status.replaceAll('_', ' ')}</p>
        <h2>{lesson.learner.name}</h2>
        <p>{time(lesson.starts_at)}–{time(lesson.ends_at)} · {lesson.kind === 'test'
          ? 'Driving test' : `${lesson.kind[0].toUpperCase()}${lesson.kind.slice(1)} lesson`}</p>
        <p>Instructor: {lesson.instructor.name} · Vehicle: {lesson.vehicle.name}</p>
        {lesson.pickup_starts_at && <p>Pick-up buffer: {time(lesson.pickup_starts_at)}
          –{time(lesson.starts_at)}{lesson.pickup_address ? ` · ${lesson.pickup_address}` : ''}</p>}
        {lesson.note && <p>Note: {lesson.note}</p>}
        {day && <ChangeLesson key={lesson.id} lesson={lesson} now={day.now}
          onChanged={(changed) => { setSelected(null); setNotice(changed) }} />}
      </section>}
    </section>
  )
}
