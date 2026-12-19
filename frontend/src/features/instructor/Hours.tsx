import { Card } from '@/shared/ui/card'
import { ErrorMessage, Loading } from '@/shared/ui/feedback'
import { Label } from '@/shared/ui/label'
import { Input } from '@/shared/ui/input'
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
  return <Card asChild className="grid gap-3 p-4 sm:p-5"><section>
    <h2 className="text-lg font-semibold">{data.instructor.name}</h2>
    <p className="rounded-lg bg-muted p-4 text-base font-medium tabular-nums">{data.completed_lessons} completed lessons · {data.minutes / 60} hours · {money(data.pay_paise)}</p>
    <p className="text-muted-foreground">Hourly rate: {money(data.hourly_rate_paise)}</p>
    {data.lessons.length === 0
      ? <p>No completed lessons this month.</p>
      : <ul className="divide-y">{data.lessons.map((lesson) =>
          <li key={lesson.id} className="py-3">
            {lesson.learner.name} · {time(lesson.starts_at)}–{time(lesson.ends_at)} · {lesson.minutes} minutes
          </li>)}</ul>}
  </section></Card>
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
  return <div className="space-y-4">
    <h1>My hours</h1>
    <Label>Month
      <Input type="month"
        value={month || query.data?.month || ''} onChange={(event) => setMonth(event.target.value)} />
    </Label>
    {query.isPending && <Loading>Loading hours…</Loading>}
    {query.isError && <ErrorMessage>Could not load your hours. {query.error.message}</ErrorMessage>}
    {query.data && <HoursSummary data={query.data} />}
  </div>
}
