import { ChevronLeft, ChevronRight } from 'lucide-react'
import { Link } from 'react-router'
import { BackLink, oneOf, useQueryState } from '@/app/navigation'
import { AttentionPage, AttentionRail, UrgentCount } from '@/features/office/Attention'
import { Agenda, Board, Legend, type By } from '@/features/office/Board'
import { useDay, usePlan } from '@/features/office/queries'
import { addDays, clockTime, count, isDate, isoDay, longDay, noon, shortDay } from '@/shared/format'
import { Button } from '@/shared/ui/button'
import { Input } from '@/shared/ui/input'
import { Choices, Loaded, Notice, PageHeader, Section } from '@/shared/ui/page'

/** The day's board, with whatever the address asks it to show. */
function Schedule({ full = false }: { full?: boolean }) {
  const [params, update] = useQueryState()
  const by = oneOf<By>(params.get('by'), ['vehicle', 'instructor'], 'vehicle')
  const as = oneOf(params.get('as'), ['board', 'agenda'], 'board')
  const asked = params.get('incident')
  const incidentId = full && asked && /^\d+$/.test(asked) ? asked : ''
  const plan = usePlan(incidentId)
  const first = plan.data?.items[0]?.lesson.starts_at
  const requested = params.get('date')
  const date = isDate(requested) ? requested : first ? isoDay(first) : ''
  const day = useDay(date, !incidentId || !plan.isPending)
  // Only a lesson that the incident really has is pointed out.
  const lesson = plan.data?.items.find((item) => item.lesson.id === params.get('lesson'))?.lesson.id ?? null
  const shown = day.data?.date ?? date
  const today = day.data && isoDay(day.data.now)
  const back = incidentId ? 'the schedule' : full ? 'the schedule' : 'Today'
  const View = as === 'agenda' ? Agenda : Board

  return (
    <Section id="schedule-title" title={<>Schedule{shown && ` · ${shortDay(noon(shown))}`}</>}
      actions={!full && <Button asChild variant="outline">
        <Link to={`/office?${new URLSearchParams({ view: 'schedule', by, ...(isDate(requested) && { date: requested }) })}`}>Full schedule</Link>
      </Button>}>
      <div className="flex flex-wrap items-center gap-2">
        <Button variant="outline" disabled={!today || shown === today} onClick={() => update({ date: null })}>Today</Button>
        <Button variant="outline" size="icon" className="max-md:size-11" aria-label="Previous day" disabled={!shown} onClick={() => update({ date: addDays(shown, -1) })}><ChevronLeft /></Button>
        <Button variant="outline" size="icon" className="max-md:size-11" aria-label="Next day" disabled={!shown} onClick={() => update({ date: addDays(shown, 1) })}><ChevronRight /></Button>
        <Input aria-label="Schedule date" type="date" className="h-9 w-40 max-md:h-11" value={shown}
          onChange={(event) => { if (isDate(event.target.value)) update({ date: event.target.value }) }} />
        <Choices label="Show lanes by" value={by} options={[['vehicle', 'Vehicles'], ['instructor', 'Instructors']]}
          onChange={(value) => update({ by: value === 'vehicle' ? null : value })} />
        <Choices label="Show as" value={as} options={[['board', 'Board'], ['agenda', 'Agenda list']]}
          onChange={(value) => update({ as: value === 'board' ? null : value })} />
      </div>
      {incidentId && plan.data && <Notice>
        <p>Showing what is proposed for <b>{plan.data.cause.title}</b>. Dashed blocks are proposals. Nothing has moved until Office approves it.</p>
      </Notice>}
      {incidentId && plan.isError && <Notice tone="warning" role="status">Couldn’t load that incident, so only the schedule is shown.</Notice>}
      <Loaded query={day} what="the schedule">{(data) => <>
        {data.lessons.length === 0 && <p>No lessons are booked on this date.</p>}
        <View key={`${data.date}-${by}`} day={data} by={by} plan={plan.data} focused={lesson} back={back} />
        {as === 'board' && <Legend by={by} />}
      </>}</Loaded>
    </Section>
  )
}

export function Today() {
  const [params] = useQueryState()
  const view = oneOf(params.get('view'), ['schedule', 'attention', 'both'], 'both')
  const today = useDay('')
  const now = today.data && `${longDay(today.data.now)} · ${clockTime(today.data.now)} IST`

  if (view === 'attention') {
    return <div className="mx-auto grid max-w-4xl gap-5">
      <PageHeader back={<BackLink to="/office" label="Today" />} title="All attention" context={now}
        actions={<Button asChild variant="outline"><Link to="/office?view=schedule">Open schedule</Link></Button>} />
      <AttentionPage />
    </div>
  }
  if (view === 'schedule') {
    return <div className="grid gap-5">
      <PageHeader back={<BackLink to="/office" label="Today" />} title="Schedule" context={now} actions={<UrgentCount />} />
      <Schedule full />
    </div>
  }
  return (
    <div className="grid gap-5">
      <PageHeader title="Today" context={now} actions={
        <div className="flex flex-wrap items-center gap-3 min-[1120px]:hidden">
          <Button asChild variant="outline" className="max-md:min-h-11">
            <Link id="open-schedule" to="/office?view=schedule">Open schedule</Link>
          </Button>
          {today.data && <p className="text-muted-foreground">{count(today.data.lessons.length, 'lesson')} today</p>}
        </div>
      } />
      <div className="grid items-start gap-6 min-[1120px]:grid-cols-[19rem_minmax(0,1fr)]">
        <AttentionRail />
        <div className="hidden min-w-0 min-[1120px]:block"><Schedule /></div>
      </div>
    </div>
  )
}
