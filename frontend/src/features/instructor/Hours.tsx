import { useQuery } from '@tanstack/react-query'
import { useQueryState } from '@/app/navigation'
import { api, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { clockTime, count, hoursText, isMonth, isoDay, money, monthText, noon, shortDay } from '@/shared/format'
import { Input } from '@/shared/ui/input'
import { Label } from '@/shared/ui/label'
import { Facts, Loaded, PageHeader } from '@/shared/ui/page'

/** One instructor's month: the totals, and the lessons that they come from, newest first. */
export function HoursStatement({ data }: { data: components['schemas']['InstructorHours'] }) {
  const lessons = [...data.lessons].sort((a, b) => b.starts_at.localeCompare(a.starts_at))
  const days = [...new Set(lessons.map((lesson) => isoDay(lesson.starts_at)))]
  return <div className="grid gap-4 tabular-nums">
    <Facts facts={[
      ['Taught', `${hoursText(data.minutes)} in ${count(data.completed_lessons, 'lesson')}`],
      ['Pay recorded', <b key="pay">{money(data.pay_paise)}</b>],
      ['Hourly rate', data.hourly_rate_paise === 0 ? `${money(0)} (recorded as zero)` : money(data.hourly_rate_paise)],
    ]} />
    {lessons.length === 0 ? <p>No completed lessons in {monthText(data.month)}. Only lessons marked complete count here.</p>
      : <div className="grid gap-3">{days.map((day) => <section key={day} aria-label={shortDay(noon(day))}>
        <h2 className="text-[.9375rem]">{shortDay(noon(day))}</h2>
        <ul className="divide-y border-y">{lessons.filter((lesson) => isoDay(lesson.starts_at) === day).map((lesson) => <li key={lesson.id} className="flex flex-wrap justify-between gap-x-3 py-1.5">
          <span>{clockTime(lesson.starts_at)}–{clockTime(lesson.ends_at)} · {lesson.learner.name}</span><span className="text-muted-foreground">{lesson.minutes} min</span>
        </li>)}</ul>
      </section>)}</div>}
  </div>
}

export function MonthInput({ value, onChange }: { value: string; onChange: (month: string) => void }) {
  return <div className="grid gap-1"><Label htmlFor="hours-month">Month</Label>
    <Input id="hours-month" type="month" className="w-48" value={value} onChange={(event) => { if (isMonth(event.target.value)) onChange(event.target.value) }} /></div>
}

export function Hours() {
  const [params, update] = useQueryState()
  const asked = params.get('month')
  const month = isMonth(asked) ? asked : ''
  const query = useQuery({
    queryKey: ['instructor-hours', month],
    queryFn: () => unwrap(api.GET('/api/instructors/me/hours', { params: { query: month ? { month } : {} } })),
  })
  return <div className="grid gap-4">
    <PageHeader title="My hours" context="Lessons you completed, and the pay recorded for them" />
    <MonthInput value={month || query.data?.month || ''} onChange={(value) => update({ month: value })} />
    <Loaded query={query} what="your hours">{(data) => <HoursStatement data={data} />}</Loaded>
  </div>
}
