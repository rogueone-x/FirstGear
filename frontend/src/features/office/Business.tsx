import { Table, TableHeader, TableBody, TableRow, TableHead, TableCell } from '@/shared/ui/table'
import { Download, Printer } from 'lucide-react'
import { Card } from '@/shared/ui/card'
import { ErrorMessage, Loading } from '@/shared/ui/feedback'
import { Button } from '@/shared/ui/button'
import { useMutation, useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router'
import { api, unwrap } from '@/shared/api/client'
import { useToken } from '@/shared/session'

type Period = 'today' | 'week' | 'month'
const periods: { value: Period; label: string }[] = [
  { value: 'today', label: 'Today' },
  { value: 'week', label: 'This week' },
  { value: 'month', label: 'This month' },
]
const money = (paise: number) => new Intl.NumberFormat('en-IN', {
  style: 'currency', currency: 'INR',
}).format(paise / 100)

export function Business() {
  const [period, setPeriod] = useState<Period>('today')
  const token = useToken()
  const query = useQuery({
    queryKey: ['business', token, period],
    queryFn: () => unwrap(api.GET('/api/business', { params: { query: { period } } })),
    enabled: token !== null,
  })
  const data = query.data
  const download = useMutation({
    mutationFn: async (selected: Period) => {
      const blob = await unwrap(api.GET('/api/business/export', {
        params: { query: { period: selected } }, parseAs: 'blob',
      }))
      const link = document.createElement('a')
      link.href = URL.createObjectURL(blob)
      link.download = `business-${selected}.csv`
      link.click()
      setTimeout(() => URL.revokeObjectURL(link.href), 1000)
    },
  })
  const range = data && `${data.from_date} – ${data.to_date} (Asia/Kolkata)`

  function figure(label: string, paise: number) {
    return <li key={label} className="flex justify-between gap-4 border-b py-2">
      <span>{label} · {range}</span><strong>{money(paise)}</strong>
    </li>
  }

  return <div className="mx-auto max-w-5xl space-y-6 print:space-y-2 print:p-0 print:text-xs print:[&_tr]:break-inside-avoid print:[&_li]:break-inside-avoid print:[&_h2]:break-after-avoid print:[&_td]:py-1 print:[&_table]:text-xs print:[&_li]:py-1 print:[&_h2]:text-sm">
    <h1>Business</h1>
    <div role="group" aria-label="Business period" className="flex flex-wrap gap-2 print:hidden">
      {periods.map((option) => <Button key={option.value} type="button"
        aria-pressed={period === option.value} onClick={() => setPeriod(option.value)}
        variant={period === option.value ? 'default' : 'outline'}>
        {option.label}
      </Button>)}
      <Button variant="outline" disabled={!data || download.isPending}
        onClick={() => download.mutate(period)}><Download />Download CSV</Button>
      <Button variant="outline" disabled={!data} onClick={() => window.print()}><Printer />Print / Save PDF</Button>
      {download.isError && <ErrorMessage>{download.error.message}</ErrorMessage>}
    </div>
    {query.isPending && <Loading>Loading Business…</Loading>}
    {query.isError && <ErrorMessage>{query.error.message}</ErrorMessage>}
    {data && <>
      {!data.has_data ? <p role="status">Not enough data yet</p> : <>
        <Card asChild className="gap-2 p-5 tabular-nums print:gap-1 print:p-2 print:text-xs"><section>
          <h2 className="text-lg font-semibold">School charges · {range}</h2>
          <p>GST-inclusive charges recorded in this period, not payments collected.</p>
          <ul>
            {data.courses.map((course) => figure(course.name, course.amount_paise))}
            {figure('Extra lessons', data.extra_lessons_paise)}
            {figure('Licence services', data.licence_services_paise)}
            {figure('Refresher lessons', data.refresher_lessons_paise)}
            {figure('Total school charges', data.school_charges_paise)}
          </ul>
        </section></Card>
        <Card asChild className="gap-2 p-5 tabular-nums print:gap-1 print:p-2 print:text-xs"><section>
          <h2 className="text-lg font-semibold">Government fees · {range}</h2>
          <p>Not school income; no GST.</p>
          <ul>{figure('Government fees charged', data.government_fees_paise)}</ul>
        </section></Card>
        <Card asChild className="gap-2 p-5 tabular-nums print:gap-1 print:p-2 print:text-xs"><section>
          <h2 className="text-lg font-semibold">Payments received · {range}</h2>
          <p>Receipts are not allocated to charges, so this total can differ from school charges.</p>
          <ul>
            {figure('Cash received', data.receipts_by_method_paise.cash)}
            {figure('Card received', data.receipts_by_method_paise.card)}
            {figure('UPI received', data.receipts_by_method_paise.upi)}
            {figure('Total received', data.receipts_paise)}
          </ul>
        </section></Card>
      </>}
      <Card asChild className="gap-2 p-5 tabular-nums print:gap-1 print:p-2 print:text-xs"><section>
        <h2 className="text-lg font-semibold">Outcomes · {range}</h2>
        {([['First-try driving test passes', data.first_try], ['Enquiries that enrolled', data.conversion]] as const)
          .map(([label, ratio]) => <p key={label}>{label}: {ratio.percent === null ? 'Not enough data yet'
            : `${ratio.count} of ${ratio.total} (${ratio.percent}%)`}</p>)}
      </section></Card>
      <Card asChild className="gap-2 p-5 tabular-nums print:gap-1 print:p-2 print:text-xs"><section>
        <h2 className="text-lg font-semibold">Vehicles · {range}</h2>
        {data.vehicles.length ? <Table className="w-full text-right">
          <TableHeader><TableRow><TableHead className="text-left">Vehicle</TableHead><TableHead className="text-right">Running cost</TableHead><TableHead className="text-right">Breakdowns</TableHead></TableRow></TableHeader>
          <TableBody>{data.vehicles.map((row, index) => <TableRow key={index} className="border-t">
            <TableCell className="py-2 text-left">{row.name}</TableCell><TableCell>{money(row.cost_paise)}</TableCell><TableCell>{row.breakdowns}</TableCell>
          </TableRow>)}</TableBody>
        </Table> : <p>Not enough data yet</p>}
      </section></Card>
      <Card asChild className="gap-2 p-5 tabular-nums print:gap-1 print:p-2 print:text-xs"><section>
        <h2 className="text-lg font-semibold">Instructor hours and pay · {range}</h2>
        {data.instructors.length ? <Table className="w-full text-right">
          <TableHeader><TableRow><TableHead className="text-left">Instructor</TableHead><TableHead className="text-right">Teaching time</TableHead><TableHead className="text-right">Pay</TableHead></TableRow></TableHeader>
          <TableBody>{data.instructors.map((row, index) => <TableRow key={index} className="border-t">
            <TableCell className="py-2 text-left">{row.name}</TableCell>
            <TableCell>{Math.floor(row.minutes / 60)} h {row.minutes % 60} min</TableCell><TableCell>{money(row.pay_paise)}</TableCell>
          </TableRow>)}</TableBody>
        </Table> : <p>Not enough data yet</p>}
      </section></Card>
      <Card asChild className="gap-2 p-5 tabular-nums print:gap-1 print:p-2 print:text-xs"><section>
        <h2 className="text-lg font-semibold">Who owes money · as of {data.to_date} (Asia/Kolkata)</h2>
        {data.dues.length ? <ul>{data.dues.map((due) => <li key={due.learner_id}
          className="flex justify-between gap-4 border-b py-2">
          <Link className="underline" to={`/office/learners/${due.learner_id}/bill`}>{due.learner}</Link>
          <strong>{money(due.balance_paise)} due as of {data.to_date}</strong>
        </li>)}</ul> : <p>No outstanding balances.</p>}
      </section></Card>
    </>}
  </div>
}
