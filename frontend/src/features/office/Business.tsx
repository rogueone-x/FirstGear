import { useMutation, useQuery } from '@tanstack/react-query'
import { Download, Printer } from 'lucide-react'
import type { ReactNode } from 'react'
import { oneOf, TaskLink, useQueryState } from '@/app/navigation'
import { api, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { count, dateText, hoursText, money } from '@/shared/format'
import { Button } from '@/shared/ui/button'
import { DataTable } from '@/shared/ui/data-table'
import { Choices, Loaded, PageHeader, Refusal } from '@/shared/ui/page'

type Report = components['schemas']['Business']
type Period = Report['period']
type View = '' | 'income' | 'dues' | 'outcomes' | 'fleet' | 'pay'

const views: readonly (readonly [View, string])[] = [
  ['', 'Summary'], ['income', 'Income'], ['dues', 'Who owes'], ['outcomes', 'Outcomes'], ['fleet', 'Fleet costs'], ['pay', 'Instructor pay'],
]
const none = 'Not enough data yet'

function Lines({ rows }: { rows: [string, ReactNode][] }) {
  return <dl className="divide-y border-y tabular-nums">{rows.map(([label, value]) => <div key={label} className="flex justify-between gap-4 py-1.5">
    <dt>{label}</dt><dd className="text-right">{value}</dd></div>)}</dl>
}

/** One part of the report. The printed report always has every part, whichever is on screen. */
function Part({ on, title, note, children }: { on: boolean; title: string; note?: string; children: ReactNode }) {
  return <section className={`${on ? 'grid' : 'hidden print:grid'} max-w-3xl gap-2 print:gap-1`}><h2>{title}</h2>{note && <p className="text-muted-foreground">{note}</p>}{children}</section>
}

function ratio({ count: passed, total, percent }: components['schemas']['Ratio'], unit: string) {
  return percent === null ? none : `${passed} of ${count(total, unit)} (${percent}%)`
}

function Detail({ data, view }: { data: Report; view: View }) {
  const owed = data.dues.reduce((sum, row) => sum + row.balance_paise, 0)
  const amount = (paise: number) => data.has_data ? money(paise) : none
  const outcomes: [string, ReactNode][] = [['Driving tests passed first time', ratio(data.first_try, 'learner')], ['Enquiries that enrolled', ratio(data.conversion, 'enquiry').replace(/enquirys/, 'enquiries')]]
  return <>
    <Part on={view === ''} title="Money">
      <Lines rows={[['School charges', amount(data.school_charges_paise)], ['Government fees', amount(data.government_fees_paise)],
        ['Payments received', amount(data.receipts_paise)], [`Balances on ${dateText(data.to_date)}`, `${money(owed)} from ${count(data.dues.length, 'learner')}`]]} />
    </Part>
    <Part on={view === 'income'} title="School charges" note="Charged in this period, including GST. This isn’t what was collected.">
      {!data.has_data ? <p>{none}</p> : <Lines rows={[...data.courses.map((row): [string, ReactNode] => [row.name, money(row.amount_paise)]), ['Extra lessons', money(data.extra_lessons_paise)],
        ['Licence services', money(data.licence_services_paise)], ['Refresher lessons', money(data.refresher_lessons_paise)], ['Total school charges', <b key="total">{money(data.school_charges_paise)}</b>]]} />}
    </Part>
    <Part on={view === 'income'} title="Government fees" note="Passed on to the RTO. Not school income, and no GST.">
      {!data.has_data ? <p>{none}</p> : <Lines rows={[['Government fees charged', money(data.government_fees_paise)]]} />}
    </Part>
    <Part on={view === 'income'} title="Payments received" note="Payments aren’t matched to charges, so this can differ from what was charged.">
      {!data.has_data ? <p>{none}</p> : <Lines rows={[['Cash', money(data.receipts_by_method_paise.cash)], ['Card', money(data.receipts_by_method_paise.card)], ['UPI', money(data.receipts_by_method_paise.upi)], ['Total received', <b key="total">{money(data.receipts_paise)}</b>]]} />}
    </Part>
    <Part on={view === 'dues'} title={`Who owes on ${dateText(data.to_date)}`}>
      {data.dues.length === 0 ? <p>Nobody owes anything.</p> : <DataTable label="Who owes" columns={[{ name: 'Learner', plain: true }, { name: 'Balance', numeric: true }]} rows={data.dues.map((row) => ({ key: String(row.learner_id), cells: [
        <TaskLink key="name" back="Business" id={`due-${row.learner_id}`} className="inline-flex min-h-9 items-center text-primary underline max-md:min-h-11 print:min-h-0" to={`/office/learners/${row.learner_id}/bill`}>{row.learner}</TaskLink>, money(row.balance_paise)] }))} />}
    </Part>
    <Part on={view === '' || view === 'outcomes'} title="Outcomes"><Lines rows={outcomes} /></Part>
    <Part on={view === 'fleet'} title="Fleet costs">
      {data.vehicles.length === 0 ? <p>{none}</p> : <DataTable label="Fleet costs" columns={[{ name: 'Vehicle', plain: true }, { name: 'Running cost', numeric: true }, { name: 'Breakdowns', numeric: true }]}
        rows={data.vehicles.map((row) => ({ key: row.name, cells: [row.name, money(row.cost_paise), row.breakdowns] }))} />}
    </Part>
    <Part on={view === 'pay'} title="Instructor pay" note="From lessons completed in this period.">
      {data.instructors.length === 0 ? <p>{none}</p> : <DataTable label="Instructor pay" columns={[{ name: 'Instructor', plain: true }, { name: 'Taught', numeric: true }, { name: 'Pay', numeric: true }]}
        rows={data.instructors.map((row) => ({ key: row.name, cells: [row.name, hoursText(row.minutes), money(row.pay_paise)] }))} />}
    </Part>
  </>
}

export function Business() {
  const [params, update] = useQueryState()
  const period = oneOf<Period>(params.get('period'), ['today', 'week', 'month'], 'today')
  const view = oneOf<View>(params.get('view'), views.map(([key]) => key), '')
  const query = useQuery({ queryKey: ['business', period], queryFn: () => unwrap(api.GET('/api/business', { params: { query: { period } } })) })
  const download = useMutation({
    mutationFn: async (selected: Period) => {
      const blob = await unwrap(api.GET('/api/business/export', { params: { query: { period: selected } }, parseAs: 'blob' }))
      const link = document.createElement('a')
      link.href = URL.createObjectURL(blob)
      link.download = `business-${selected}.csv`
      link.click()
      setTimeout(() => URL.revokeObjectURL(link.href), 1000)
    },
  })
  const { data } = query
  return <div className="mx-auto grid max-w-5xl gap-4 print:gap-2 print:text-xs print:[&_h2]:text-sm">
    <PageHeader title="Business" context={data && `${data.from_date === data.to_date ? dateText(data.from_date) : `${dateText(data.from_date)} to ${dateText(data.to_date)}`} (IST)`} actions={<>
      <Button variant="outline" disabled={!data || download.isPending} onClick={() => download.mutate(period)}><Download aria-hidden />Export CSV</Button>
      <Button variant="outline" disabled={!data} onClick={() => window.print()}><Printer aria-hidden />Print report</Button></>} />
    <div className="flex flex-wrap items-center gap-3 print:hidden">
      <Choices label="Period" value={period} onChange={(value) => update({ period: value === 'today' ? null : value })} options={[['today', 'Today'], ['week', 'This week'], ['month', 'This month']]} />
      <Choices label="Report" value={view} onChange={(value) => update({ view: value })} options={views} />
    </div>
    <p className="text-[.8125rem] text-muted-foreground print:hidden">Export and print have the full report for the period, not only what is on screen.</p>
    <Refusal error={download.error} />
    <Loaded query={query} what="the report">{(report) => <Detail data={report} view={view} />}</Loaded>
  </div>
}
