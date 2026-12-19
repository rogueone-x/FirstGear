import { ArrowRight, CalendarCheck, CalendarDays, Car, Check, ClipboardList, CreditCard, IdCard, MapPin } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router'
import { TaskLink } from '@/app/navigation'
import { latestDriving, nextTestStep, testDate } from '@/features/TestState'
import { useBill } from '@/features/learner/bill'
import { useDraft } from '@/features/learner/courseDraft'
import { ChangeFacts, changes, pickup } from '@/features/learner/LessonCard'
import { kindText } from '@/features/learner/LessonDetails'
import { useLicenceDates } from '@/features/learner/licenceDates'
import { joiningState, useHome, useJoining } from '@/features/learner/queries'
import { clockTime, count, dateText, dayAndTime, isoDay, longDay, money, shortDay } from '@/shared/format'
import { Button } from '@/shared/ui/button'
import { ErrorMessage } from '@/shared/ui/feedback'
import { Loaded, Notice, PageHeader, RowArrow, rowLink, Rows, Section, Tag } from '@/shared/ui/page'
import { useMe } from '@/shared/useMe'

const taskIcons = {
  draft: CalendarCheck,
  joining: ClipboardList,
  bill: CreditCard,
  licence: IdCard,
  theory: ClipboardList,
  test: CalendarDays,
}

type ToDo = {
  key: keyof typeof taskIcons
  title: string
  detail: string
  to: string
  amount?: string
  due?: string
  wait?: boolean
  first?: boolean
}

/** What the learner has to do, the nearest deadline first, and then what they are waiting for. */
export function useToDo() {
  const id = useMe().data?.learner?.id
  const [draft, joining, bill, licence] = [useDraft(id), useJoining(id), useBill(id), useLicenceDates(id)]
  const items: ToDo[] = []
  const now = licence.data?.now

  if (draft.data?.status === 'ready' && draft.data.lessons.length > 0 && draft.data.expires_at) {
    const due = draft.data.expires_at
    items.push({
      key: 'draft', title: `Review ${count(draft.data.lessons.length, 'held lesson')}`, detail: `Held until ${dayAndTime(due)}`,
      to: '/learner/lessons/draft', due, first: Boolean(now && Date.parse(due) - Date.parse(now) < 86_400_000),
    })
  }
  if (joining.data?.course) {
    const { missing, unchecked } = joiningState(joining.data)
    if (missing > 0) items.push({ key: 'joining', title: 'Finish joining', detail: `${count(missing, 'thing')} to send or sign`, to: '/learner/course/joining' })
    else if (unchecked > 0) items.push({ key: 'joining', title: 'Documents sent', detail: `Office to check ${count(unchecked, 'document')}`, to: '/learner/course/joining', wait: true })
  }
  if (bill.data && bill.data.balance_paise > 0) {
    const due = bill.data.reminder_due_on
    items.push({
      key: 'bill', title: 'Pay at Office', amount: money(bill.data.balance_paise),
      detail: due ? `Due by your test on ${dateText(due)}` : 'No due date recorded', to: '/learner/course/bill',
      ...(due && { due: `${due}T23:59:59+05:30` }),
    })
  }
  if (licence.data) {
    const dates = licence.data
    const test = latestDriving(dates)
    const step = nextTestStep(dates)
    if (dates.licence && dates.expiry_warning && test?.result !== 'passed') items.push({
      key: 'licence', title: dates.expiry_warning === 'expired' ? 'Licence expired' : 'Licence expiring',
      detail: `${dateText(dates.licence.expires_on)} · contact Office`, to: '/learner/course/test', due: `${dates.licence.expires_on}T23:59:59+05:30`,
    })
    if (dates.has_licence_track && !dates.licence && !dates.theory_ready) items.push({
      key: 'theory', title: 'Practise for the Learner’s Licence test', detail: 'Pass three practice tests in a row', to: '/learner/progress/practice',
    })
    if (test?.result === 'pending' && test.reservation !== 'reserved') items.push({
      key: 'test', title: `Driving test · ${dateText(testDate(test))}`, detail: step.title, to: '/learner/course/test', wait: true,
    })
  }
  const rank = (item: ToDo) => item.first ? 0 : item.due ? 1 : item.wait ? 3 : 2
  items.sort((a, b) => rank(a) - rank(b) || (a.due ?? '').localeCompare(b.due ?? ''))
  const sources = [draft, joining, bill, licence]
  return { items, isPending: sources.some((source) => source.isPending), failed: sources.some((source) => source.isError) }
}

export function ToDoRows({ items, back }: { items: ToDo[]; back: string }) {
  return <Rows>{items.map((item) => {
    const Icon = taskIcons[item.key]
    return <li key={item.key}>
      <TaskLink back={back} id={`todo-${item.key}`} to={item.to} className={rowLink}>
        <span aria-hidden className="flex shrink-0 items-center self-stretch border-r pr-3">
          <Icon className="size-5 text-muted-foreground" />
        </span>
        <span className="grid min-w-0 flex-1">
          <span className="font-medium">{item.title}</span>
          <span className="text-[.8125rem] text-muted-foreground">{item.detail}{item.wait && ' · nothing for you to do'}</span>
        </span>
        {item.amount && <span className="font-semibold tabular-nums">{item.amount}</span>}
        <RowArrow />
      </TaskLink>
    </li>
  })}</Rows>
}

const VISIBLE = 2

export function Home() {
  const home = useHome()
  const licence = useLicenceDates(useMe().data?.learner?.id)
  const toDo = useToDo()
  const [all, setAll] = useState(false)
  const hidden = toDo.items.length - VISIBLE
  return (
    <div className="grid gap-4">
      <PageHeader title="Today" context={licence.data && longDay(licence.data.now)} />
      <Loaded query={home} what="your next lesson">{({ banners, next_lesson: next, driving_test: test }) => {
        // A change to the next lesson is told once, together with that lesson.
        const own = next && banners.find((banner) => banner.lesson_id === next.id && banner.kind === 'lesson-change')
        // A reminder of the next event says nothing that isn't already below.
        const other = banners.filter((banner) => banner !== own && !(next && banner.lesson_id === next.id))
          .sort((a, b) => Number(b.kind === 'lesson-change') - Number(a.kind === 'lesson-change'))
        const isChange = other[0]?.kind === 'lesson-change'
        const shown = own ? undefined : other[0]
        const unsure = next?.kind === 'test' && test?.lesson?.id === next.id && test.reservation !== 'reserved'
        const today = licence.data && next && isoDay(licence.data.now) === isoDay(next.starts_at)
        return <>
          {shown && <Notice tone={isChange ? 'warning' : 'plain'}>
            <h2>{isChange ? 'Schedule changed' : 'Reminder'}</h2>
            <p className="whitespace-pre-line">{shown.text}</p>
            <TaskLink back="Today" id={`change-${shown.id}`} className="inline-flex min-h-11 items-center justify-self-start underline"
              to={shown.lesson_id ? `/learner/lessons/${shown.lesson_id}` : '/learner/lessons#changes'}>{!shown.lesson_id ? 'Open message' : isChange ? 'View change' : 'View details'}</TaskLink>
          </Notice>}
          <section aria-labelledby="next-title" className="grid gap-2">
            <h2 id="next-title">{unsure ? 'Next event' : 'Next confirmed event'}</h2>
            {next ? <div className={`rounded-lg border ${own ? 'border-warning/30 bg-warning-surface' : ''}`}>
              <div className="grid gap-3 p-3">
                {own && <p className="font-semibold text-warning">{changes(next).length > 0 ? 'The school changed this' : own.text.split('\n')[0]}</p>}
                <div className="grid grid-cols-[auto_minmax(0,1fr)] items-start gap-3">
                  <div className="grid gap-0.5 tabular-nums">
                    <span className="text-[.8125rem] text-muted-foreground">{today ? 'Today' : shortDay(next.starts_at)}</span>
                    <time dateTime={next.starts_at} className="text-xl font-semibold">{clockTime(next.starts_at)}</time>
                  </div>
                  <div className="grid gap-1 border-l pl-3">
                    <h3 className="text-[1.0625rem]">{kindText(next.kind)}</h3>
                    {!unsure && next.status === 'confirmed' && <Tag>
                      <Check aria-hidden className="mr-1 inline size-3.5 align-text-bottom" />Confirmed
                    </Tag>}
                  </div>
                </div>
                {own && <ChangeFacts lesson={next} />}
                <dl className="grid grid-cols-[auto_minmax(0,1fr)] gap-x-3 gap-y-2 border-t pt-3">
                  <div className="col-span-2 grid grid-cols-subgrid">
                    <dt className="flex items-start gap-2 text-muted-foreground"><MapPin aria-hidden className="mt-0.5 size-4 shrink-0" />Pick-up</dt>
                    <dd>{pickup(next)}</dd>
                  </div>
                  <div className="col-span-2 grid grid-cols-subgrid">
                    <dt className="flex items-start gap-2 text-muted-foreground"><Car aria-hidden className="mt-0.5 size-4 shrink-0" />With</dt>
                    <dd>{next.instructor.name} · {next.vehicle.name}</dd>
                  </div>
                </dl>
                {unsure && <p>The test time stands. Check with Office about the car.</p>}
              </div>
              <TaskLink back="Today" id="next-lesson" className="flex min-h-11 items-center justify-between gap-2 rounded-b-lg border-t px-3 font-medium underline hover:bg-muted/60"
                to={next.kind === 'test' ? '/learner/course/test' : `/learner/lessons/${next.id}`}>
                {own ? 'View change' : 'View details'}<ArrowRight aria-hidden className="size-4 shrink-0" />
              </TaskLink>
            </div> : <div className="grid justify-items-start gap-2">
              <p>You have nothing booked.</p>
              {home.data?.road_lesson_notice ? <p>{home.data.road_lesson_notice}</p>
                : <Button asChild><TaskLink back="Today" id="find-lesson" to="/learner/lessons/book">Find a lesson</TaskLink></Button>}
            </div>}
          </section>
          {(own ? other.length : other.length - 1) > 0 && <Link id="all-changes" className="inline-flex min-h-11 items-center justify-self-start underline"
            to="/learner/lessons#changes">All messages ({banners.length})</Link>}
        </>
      }}</Loaded>
      <Section id="todo-title" title="To do">
        {toDo.failed && <ErrorMessage>We couldn’t check everything, so something may be missing here.</ErrorMessage>}
        {toDo.isPending ? <p role="status">Checking…</p>
          : toDo.items.length === 0 ? !toDo.failed && <p className="text-muted-foreground">Nothing to do right now.</p>
          : <ToDoRows items={all ? toDo.items : toDo.items.slice(0, VISIBLE)} back="Today" />}
        {!all && hidden > 0 && <Button variant="ghost" className="justify-self-start" onClick={() => setAll(true)}>Show {count(hidden, 'more task')}</Button>}
      </Section>
    </div>
  )
}
