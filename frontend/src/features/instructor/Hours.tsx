import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { api, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { useToken } from '@/shared/session'

type HoursData = components['schemas']['InstructorHours']

const money = (paise: number) => new Intl.NumberFormat('en-IN', {
  style: 'currency', currency: 'INR',
}).format(paise / 100)

const time = (value: string) => new Intl.DateTimeFormat('en-IN', {
  timeZone: 'Asia/Kolkata', dateStyle: 'medium', timeStyle: 'short',
}).format(new Date(value))

export function HoursSummary({ data }: { data: HoursData }) {
  return <section className="space-y-3 rounded-lg border bg-card p-4">
    <h2 className="text-lg font-semibold">{data.instructor.name}</h2>
    <p>{data.completed_lessons} completed lessons · {data.minutes / 60} hours · {money(data.pay_paise)}</p>
    <p>Hourly rate: {money(data.hourly_rate_paise)}</p>
    {data.lessons.length === 0
      ? <p>No completed lessons this month.</p>
      : <ul className="divide-y">{data.lessons.map((lesson) =>
          <li key={lesson.id} className="py-2">
            {lesson.learner.name} · {time(lesson.starts_at)}–{time(lesson.ends_at)} · {lesson.minutes} minutes
          </li>)}</ul>}
  </section>
}

export function Hours() {
  const token = useToken()
  const [month, setMonth] = useState('')
  const query = useQuery({
    queryKey: ['instructor-hours', token, month],
    queryFn: () => unwrap(api.GET('/api/instructors/me/hours', {
      params: { query: month ? { month } : {} },
    })),
    enabled: token !== null,
  })
  return <main className="space-y-4">
    <h1 className="text-2xl font-semibold">My hours</h1>
    <label className="block">Month
      <input className="ml-2 rounded-md border bg-background p-2" type="month"
        value={month || query.data?.month || ''} onChange={(event) => setMonth(event.target.value)} />
    </label>
    {query.isPending && <p role="status">Loading hours…</p>}
    {query.isError && <p role="alert">Could not load your hours. {query.error.message}</p>}
    {query.data && <HoursSummary data={query.data} />}
  </main>
}
