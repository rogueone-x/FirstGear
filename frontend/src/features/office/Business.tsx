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

  return <main className="mx-auto max-w-5xl space-y-6 p-6 print:space-y-2 print:p-0 print:text-xs print:[&_tr]:break-inside-avoid print:[&_li]:break-inside-avoid print:[&_h2]:break-after-avoid print:[&_section]:p-2">
    <h1 className="text-2xl font-bold">Business</h1>
    <div role="group" aria-label="Business period" className="flex flex-wrap gap-2 print:hidden">
      {periods.map((option) => <button key={option.value} type="button"
        aria-pressed={period === option.value} onClick={() => setPeriod(option.value)}
        className={`rounded-md border px-4 py-2 ${period === option.value ? 'bg-primary text-primary-foreground' : 'bg-background'}`}>
        {option.label}
      </button>)}
      <button className="rounded-md border px-4" disabled={!data || download.isPending}
        onClick={() => download.mutate(period)}>Download CSV</button>
      <button className="rounded-md border px-4" disabled={!data} onClick={() => window.print()}>Print / Save PDF</button>
      {download.isError && <p role="alert">{download.error.message}</p>}
    </div>
    {query.isPending && <p role="status">Loading Business…</p>}
    {query.isError && <p role="alert">{query.error.message}</p>}
    {data && <>
      {!data.has_data ? <p role="status">Not enough data yet</p> : <>
        <section className="rounded-lg border bg-card p-4">
          <h2 className="text-lg font-semibold">School charges · {range}</h2>
          <p>GST-inclusive charges recorded in this period, not payments collected.</p>
          <ul>
            {data.courses.map((course) => figure(course.name, course.amount_paise))}
            {figure('Extra lessons', data.extra_lessons_paise)}
            {figure('Licence services', data.licence_services_paise)}
            {figure('Refresher lessons', data.refresher_lessons_paise)}
            {figure('Total school charges', data.school_charges_paise)}
          </ul>
        </section>
        <section className="rounded-lg border bg-card p-4">
          <h2 className="text-lg font-semibold">Government fees · {range}</h2>
          <p>Not school income; no GST.</p>
          <ul>{figure('Government fees charged', data.government_fees_paise)}</ul>
        </section>
        <section className="rounded-lg border bg-card p-4">
          <h2 className="text-lg font-semibold">Payments received · {range}</h2>
          <p>Receipts are not allocated to charges, so this total can differ from school charges.</p>
          <ul>
            {figure('Cash received', data.receipts_by_method_paise.cash)}
            {figure('Card received', data.receipts_by_method_paise.card)}
            {figure('UPI received', data.receipts_by_method_paise.upi)}
            {figure('Total received', data.receipts_paise)}
          </ul>
        </section>
      </>}
      <section className="rounded-lg border bg-card p-4">
        <h2 className="text-lg font-semibold">Outcomes · {range}</h2>
        {([['First-try driving test passes', data.first_try], ['Enquiries that enrolled', data.conversion]] as const)
          .map(([label, ratio]) => <p key={label}>{label}: {ratio.percent === null ? 'Not enough data yet'
            : `${ratio.count} of ${ratio.total} (${ratio.percent}%)`}</p>)}
      </section>
      <section className="rounded-lg border bg-card p-4">
        <h2 className="text-lg font-semibold">Vehicles · {range}</h2>
        {data.vehicles.length ? <table className="w-full text-right">
          <thead><tr><th className="text-left">Vehicle</th><th>Running cost</th><th>Breakdowns</th></tr></thead>
          <tbody>{data.vehicles.map((row, index) => <tr key={index} className="border-t">
            <td className="py-2 text-left">{row.name}</td><td>{money(row.cost_paise)}</td><td>{row.breakdowns}</td>
          </tr>)}</tbody>
        </table> : <p>Not enough data yet</p>}
      </section>
      <section className="rounded-lg border bg-card p-4">
        <h2 className="text-lg font-semibold">Instructor hours and pay · {range}</h2>
        {data.instructors.length ? <table className="w-full text-right">
          <thead><tr><th className="text-left">Instructor</th><th>Teaching time</th><th>Pay</th></tr></thead>
          <tbody>{data.instructors.map((row, index) => <tr key={index} className="border-t">
            <td className="py-2 text-left">{row.name}</td>
            <td>{Math.floor(row.minutes / 60)} h {row.minutes % 60} min</td><td>{money(row.pay_paise)}</td>
          </tr>)}</tbody>
        </table> : <p>Not enough data yet</p>}
      </section>
      <section className="rounded-lg border bg-card p-4">
        <h2 className="text-lg font-semibold">Who owes money · as of {data.to_date} (Asia/Kolkata)</h2>
        {data.dues.length ? <ul>{data.dues.map((due) => <li key={due.learner_id}
          className="flex justify-between gap-4 border-b py-2">
          <Link className="underline" to={`/office/learners/${due.learner_id}/bill`}>{due.learner}</Link>
          <strong>{money(due.balance_paise)} due as of {data.to_date}</strong>
        </li>)}</ul> : <p>No outstanding balances.</p>}
      </section>
    </>}
  </main>
}
