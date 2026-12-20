import { ArrowRight, TriangleAlert } from 'lucide-react'
import { TaskLink } from '@/app/navigation'
import { decisionText, hasStarted, isOver, useIncidents, useToday, type Lesson } from '@/features/instructor/queries'
import { LessonStatus, Marks, Meet, RecordActions, ReportBreakdown, When } from '@/features/instructor/Teaching'
import { clockTime, longDay, noon } from '@/shared/format'
import { ErrorMessage } from '@/shared/ui/feedback'
import { Loaded, Notice, PageHeader, RowArrow, rowLink, Rows, Section } from '@/shared/ui/page'

function LessonRow({ lesson, unrecorded = false }: { lesson: Lesson; unrecorded?: boolean }) {
  return <li><TaskLink back="Today" id={`lesson-${lesson.id}`} to={`/instructor/lessons/${lesson.id}`} className={rowLink}>
    <time dateTime={lesson.starts_at} className="flex w-[4.5rem] shrink-0 items-center self-stretch border-r pr-2 text-[.8125rem] font-medium tabular-nums">
      {clockTime(lesson.starts_at)}
    </time>
    <div className="flex min-w-0 flex-1 flex-col gap-1 min-[460px]:flex-row min-[460px]:items-center min-[460px]:gap-3">
      <div className="grid min-w-0 flex-1 gap-0.5">
        <span className="font-semibold">{lesson.learner.name}</span>
        <span className="text-[.8125rem] text-muted-foreground">{lesson.vehicle.name}</span>
        <Marks lesson={lesson} />
      </div>
      <span className="text-[.8125rem] text-muted-foreground"><LessonStatus lesson={lesson} unrecorded={unrecorded} /></span>
    </div>
    <RowArrow />
  </TaskLink></li>
}

export function Today() {
  const today = useToday()
  const incidents = useIncidents()
  return (
    <div className="grid gap-4">
      <PageHeader title="Today" context={today.data && longDay(noon(today.data.date))} />
      {incidents.isError && <ErrorMessage>Couldn’t check the breakdowns you reported. Don’t assume they are settled.</ErrorMessage>}
      {incidents.data?.map((incident) => <Notice key={incident.id} tone={incident.returned_at ? 'plain' : 'warning'}>
        <div className="flex items-start gap-3">
          <span aria-hidden className="flex items-center self-stretch border-r pr-3"><TriangleAlert className="size-5 shrink-0" /></span>
          <div className="grid gap-1">
            <p className="font-semibold">{incident.vehicle.name} · reported {clockTime(incident.reported_at)}</p>
            <p>{decisionText(incident)}. {incident.returned_at ? 'Back in service.' : 'Still out of service.'}</p>
          </div>
        </div>
        <TaskLink back="Today" id={`incident-${incident.id}`} className="inline-flex min-h-11 items-center gap-2 justify-self-start underline" to={`/instructor/incidents/${incident.id}`}>
          Check status <ArrowRight aria-hidden className="size-4" />
        </TaskLink>
      </Notice>)}
      <Loaded query={today} what="your lessons">{({ lessons, now, next_working_day: nextDay }) => {
        const open = lessons.filter((lesson) => lesson.status === 'confirmed')
        const main = open.find((lesson) => hasStarted(lesson, now) && !isOver(lesson, now)) ?? open.find((lesson) => !hasStarted(lesson, now))
        const late = open.filter((lesson) => lesson !== main && isOver(lesson, now))
        const rest = lessons.filter((lesson) => lesson !== main && !late.includes(lesson))
        const started = main && hasStarted(main, now)
        return <>
          {lessons.length === 0 && <div className="grid gap-1 border-y py-4"><h2>No lessons today</h2>
            <p>{nextDay ? `Next working day: ${longDay(noon(nextDay))}` : 'No working day is scheduled in the next year.'}</p></div>}
          {lessons.length > 0 && !main && <p>No more lessons today.</p>}
          {main && <section aria-labelledby="main-lesson" className="grid gap-3 rounded-lg border bg-card p-3">
            <h2 id="main-lesson" className="text-[.8125rem] leading-4 font-normal text-muted-foreground">{started ? 'Now' : 'Next'}</h2>
            <When lesson={main} /><Marks lesson={main} />
            <div className="grid gap-2 border-t pt-3"><Meet lesson={main} showVehicle /></div>
            <div className="flex flex-wrap items-center gap-2 border-t pt-3">
              <RecordActions lesson={main} started={Boolean(started)} back="Today" />
              <ReportBreakdown key={main.id} vehicle={main.vehicle} />
              <TaskLink back="Today" id="main-details" to={`/instructor/lessons/${main.id}`} className="inline-flex min-h-11 items-center gap-2 px-1 underline">
                Lesson details <ArrowRight aria-hidden className="size-4" />
              </TaskLink>
            </div>
          </section>}
          {late.length > 0 && <Section id="late-title" title={`Needs recording (${late.length})`}><Rows>{late.map((lesson) => <LessonRow key={lesson.id} lesson={lesson} unrecorded />)}</Rows></Section>}
          {rest.length > 0 && <Section id="rest-title" title="Rest of today"><Rows>{rest.map((lesson) => <LessonRow key={lesson.id} lesson={lesson} />)}</Rows></Section>}
        </>
      }}</Loaded>
    </div>
  )
}
