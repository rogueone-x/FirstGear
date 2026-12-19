import { Printer } from 'lucide-react'
import { Card } from '@/shared/ui/card'
import { type Bill, money } from '@/features/learner/bill'
import { plainDate } from '@/features/learner/licenceDates'
import { Button } from '@/shared/ui/button'

const methods = { cash: 'Cash', card: 'Card', upi: 'UPI' }

export function BillCard({ bill }: { bill: Bill }) {
  return (
    <Card asChild className="grid gap-5 p-4 tabular-nums sm:p-5 print:bg-white print:text-black"><article>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div><h2 className="text-xl font-semibold">FirstGear bill</h2><p>{bill.learner}</p></div>
        <Button type="button" variant="outline" className="h-11 print:hidden" onClick={() => window.print()}><Printer />Print bill</Button>
      </div>
      <section className="grid gap-1">
        <h3 className="font-semibold">School fees</h3>
        {bill.school_charges.length === 0 && <p>No school fees recorded.</p>}
        {bill.school_charges.map((row, index) => (
          <div key={index} className="break-inside-avoid border-b pb-1">
            <p className="flex flex-wrap justify-between gap-x-2"><span className="wrap-anywhere">{row.description}</span><strong>{money(row.amount_paise)}</strong></p>
            <p className="text-sm">{money(row.amount_paise - row.gst_paise)} before GST + {money(row.gst_paise)} GST</p>
          </div>
        ))}
      </section>
      <section className="grid gap-1">
        <h3 className="font-semibold">Government fees (no GST)</h3>
        {bill.government_fees.length === 0 && <p>No government fees recorded.</p>}
        {bill.government_fees.map((row, index) => (
          <p key={index} className="flex flex-wrap justify-between gap-x-2 border-b pb-1"><span className="wrap-anywhere">{row.description}</span><strong>{money(row.amount_paise)}</strong></p>
        ))}
      </section>
      <section className="grid gap-1">
        <h3 className="font-semibold">Payments</h3>
        {bill.payments.length === 0 && <p>No payments recorded.</p>}
        {bill.payments.map((row) => (
          <p key={row.id} className="flex flex-wrap justify-between gap-x-2 border-b pb-1">
            <span>{plainDate(row.received_at.slice(0, 10))} · {methods[row.method]}</span><strong>{money(row.amount_paise)}</strong>
          </p>
        ))}
      </section>
      <dl className="grid grid-cols-[1fr_auto] gap-x-3 gap-y-2 rounded-lg bg-muted p-4">
        <dt>Total charges</dt><dd>{money(bill.total_paise)}</dd>
        <dt>Paid</dt><dd>{money(bill.paid_paise)}</dd>
        <dt className="font-bold">{bill.balance_paise < 0 ? 'Credit' : 'Balance due'}</dt>
        <dd className="font-bold">{money(Math.abs(bill.balance_paise))}</dd>
      </dl>
    </article></Card>
  )
}
