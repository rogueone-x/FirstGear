import { useQuery } from '@tanstack/react-query'
import { cn } from 'cn'
import { Banknote, CalendarDays, Clock, Wallet } from 'lucide-react'
import { useQueryState } from '@/app/navigation'
import { api, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { count, hoursText, isMonth, isoDay, money, monthText, noon, shortDay, timeRange } from '@/shared/format'
import { Input } from '@/shared/ui/input'
import { Label } from '@/shared/ui/label'
import { Facts, Loaded, PageHeader } from '@/shared/ui/page'

/** One instructor's month: the totals, and the lessons that they come from, newest first. */
export function HoursStatement({ data, instructor = false }: {
  data: components['schemas']['InstructorHours']; instructor?: boolean
}) {
  const lessons = [...data.lessons].sort((a, b) => b.starts_at.localeCompare(a.starts_at))
  const days = [...new Set(lessons.map((lesson) => isoDay(lesson.starts_at)))]
  const taught = `${hoursText(data.minutes)} in ${count(data.completed_lessons, 'lesson')}`
  const pay = money(data.pay_paise)
  const rate = data.hourly_rate_paise === 0 ? `${money(0)} (recorded as zero)` : money(data.hourly_rate_paise)
  const DayHeading = instructor ? 'h3' : 'h2'
  return <div className="grid gap-4 tabular-nums">
    {instructor ? <dl className="grid gap-3 rounded-lg border bg-card p-3 min-[480px]:grid-cols-3 min-[480px]:divide-x">
      {[
        { label: 'Taught', value: taught, icon: Clock },
        { label: 'Pay recorded', value: pay, icon: Wallet },
        { label: 'Hourly rate', value: rate, icon: Banknote },
      ].map(({ label, value, icon: Icon }) => <div key={label} className="grid content-start gap-1 min-[480px]:pr-3">
        <dt className="flex items-center gap-2 text-[.8125rem] text-muted-foreground">
          <Icon aria-hidden className="size-4 shrink-0" />{label}
        </dt>
        <dd className="font-semibold">{value}</dd>
      </div>)}
    </dl> : <Facts facts={[
      ['Taught', taught], ['Pay recorded', <b key="pay">{pay}</b>], ['Hourly rate', rate],
    ]} />}
    {lessons.length === 0 ? <p>No completed lessons in {monthText(data.month)}. Only lessons marked complete count here.</p>
      : <div className="grid gap-3">
        {instructor && <h2>Completed lessons</h2>}
        {days.map((day) => <section key={day} aria-label={shortDay(noon(day))}
          className={instructor ? 'rounded-lg border bg-card px-3' : undefined}>
          <DayHeading className={cn('text-[.9375rem]', instructor && 'flex items-center gap-2 border-b py-2')}>
            {instructor && <CalendarDays aria-hidden className="size-4 shrink-0 text-muted-foreground" />}{shortDay(noon(day))}
          </DayHeading>
          <ul className={cn('divide-y', !instructor && 'border-y')}>
            {lessons.filter((lesson) => isoDay(lesson.starts_at) === day).map((lesson) => <li key={lesson.id}
              className={cn('flex flex-wrap justify-between gap-x-3 py-1.5', instructor && 'items-center')}>
              {instructor ? <div className="grid gap-0.5">
                <span className="font-medium">{timeRange(lesson.starts_at, lesson.ends_at)}</span>
                <span className="text-[.8125rem] text-muted-foreground">{lesson.learner.name}</span>
              </div> : <span>{timeRange(lesson.starts_at, lesson.ends_at)} · {lesson.learner.name}</span>}
              <span className="text-muted-foreground">{lesson.minutes} min</span>
            </li>)}
          </ul>
        </section>)}
      </div>}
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
    <Loaded query={query} what="your hours">{(data) => <HoursStatement data={data} instructor />}</Loaded>
  </div>
}
