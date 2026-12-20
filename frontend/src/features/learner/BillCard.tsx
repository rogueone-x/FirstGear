import { cn } from 'cn'
import { Printer } from 'lucide-react'
import { type Bill, money } from '@/features/learner/bill'
import { plainDate } from '@/features/learner/licenceDates'
import { Button } from '@/shared/ui/button'

const methods = { cash: 'Cash', card: 'Card', upi: 'UPI' }

export function BillCard({ bill, learner = false }: { bill: Bill; learner?: boolean }) {
  const sectionClass = cn('grid gap-1', learner && 'border-t pt-3')
  const lineClass = cn('border-b pb-1', learner && 'last:border-b-0 last:pb-0')
  return (
    <article id="statement" className={cn(
      'grid gap-5 tabular-nums print:border-0 print:bg-white print:text-black',
      learner ? 'gap-3 rounded-lg border bg-card p-3 sm:p-4 print:p-0' : 'border-t pt-4',
    )}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="min-w-0"><h2>FirstGear bill</h2><p className={learner ? 'text-muted-foreground print:text-black' : undefined}>{bill.learner}</p></div>
        <Button type="button" variant="outline" className="h-11 print:hidden" onClick={() => window.print()}><Printer aria-hidden />Print bill</Button>
      </div>
      <section className={sectionClass}>
        <h3 className="font-semibold">School fees</h3>
        {bill.school_charges.length === 0 && <p>No school fees recorded.</p>}
        {bill.school_charges.map((row, index) => (
          <div key={index} className={cn('break-inside-avoid', lineClass)}>
            <p className="flex flex-wrap justify-between gap-x-2"><span className="wrap-anywhere">{row.description}</span><strong>{money(row.amount_paise)}</strong></p>
            <p className={cn('text-sm', learner && 'text-muted-foreground print:text-black')}>{money(row.amount_paise - row.gst_paise)} before GST + {money(row.gst_paise)} GST</p>
          </div>
        ))}
      </section>
      <section className={sectionClass}>
        <h3 className="font-semibold">Government fees (no GST)</h3>
        {bill.government_fees.length === 0 && <p>No government fees recorded.</p>}
        {bill.government_fees.map((row, index) => (
          <p key={index} className={cn('flex flex-wrap justify-between gap-x-2', lineClass)}><span className="wrap-anywhere">{row.description}</span><strong>{money(row.amount_paise)}</strong></p>
        ))}
      </section>
      <section className={sectionClass}>
        <h3 className="font-semibold">Payments</h3>
        {bill.payments.length === 0 && <p>No payments recorded.</p>}
        {bill.payments.map((row) => (
          <p key={row.id} className={cn('flex flex-wrap justify-between gap-x-2', lineClass)}>
            <span>{plainDate(row.received_at.slice(0, 10))} · {methods[row.method]}</span><strong>{money(row.amount_paise)}</strong>
          </p>
        ))}
      </section>
      <dl className={cn('grid grid-cols-[1fr_auto] [&_dd]:text-right gap-x-3 gap-y-2 rounded-lg bg-muted/60 p-3',
        learner && 'break-inside-avoid border print:bg-white')}>
        <dt>Total charges</dt><dd>{money(bill.total_paise)}</dd>
        <dt>Paid</dt><dd>{money(bill.paid_paise)}</dd>
        <dt className="font-bold">{bill.balance_paise < 0 ? 'Credit' : 'Balance due'}</dt>
        <dd className="font-bold">{money(Math.abs(bill.balance_paise))}</dd>
      </dl>
    </article>
  )
}
