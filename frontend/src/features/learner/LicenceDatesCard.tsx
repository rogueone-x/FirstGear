import { cn } from 'cn'
import { IdCard } from 'lucide-react'
import { Notice, Section } from '@/shared/ui/page'
import { ErrorMessage } from '@/shared/ui/feedback'
import { plainDate, type LicenceDates } from '@/features/learner/licenceDates'
import { Button } from '@/shared/ui/button'

export function LicenceDatesCard({ dates, learner = false }: { dates: LicenceDates; learner?: boolean }) {
  const { licence } = dates
  return (
    <Section id="licence-heading" title={dates.has_licence_track ? 'Learner’s Licence' : 'Full licence'}>
      <div className={learner ? 'grid gap-3 rounded-lg border bg-card p-3' : 'contents'}>
        {!dates.has_licence_track && (
          <p className="text-sm text-muted-foreground">Refresher learners use a full licence and have no Licence Track.</p>
        )}
        {licence ? (
          <>
            <p className={cn('text-sm text-muted-foreground', learner && 'flex items-center gap-2')}>
              {learner && <IdCard aria-hidden className="size-5 shrink-0" />}
              <span>Licence number: {learner ? <b className="text-foreground">{licence.number}</b> : licence.number}</span>
            </p>
            <dl className={cn('grid gap-3 sm:grid-cols-3', learner && [
              'border-t pt-3 sm:divide-x sm:gap-0 sm:[&>div]:px-3 sm:[&>div:first-child]:pl-0 sm:[&>div:last-child]:pr-0',
              !dates.earliest_driving_test_on && 'sm:grid-cols-2',
            ])}>
              <div><dt className="text-sm text-muted-foreground">Issued on</dt><dd className={learner ? 'font-semibold' : undefined}>{plainDate(licence.issued_on)}</dd></div>
              {dates.earliest_driving_test_on && (
                <div>
                  <dt className="text-sm text-muted-foreground">Earliest driving test</dt>
                  <dd className="font-semibold">{plainDate(dates.earliest_driving_test_on)}</dd>
                </div>
              )}
              <div><dt className="text-sm text-muted-foreground">Valid through</dt><dd className="font-semibold">{plainDate(licence.expires_on)}</dd></div>
            </dl>
            {dates.expiry_warning && (
              <Notice role="status" tone={dates.expiry_warning === 'expired' ? 'urgent' : 'warning'}>
                {dates.expiry_warning === 'expired'
                  ? `This licence expired on ${plainDate(licence.expires_on)}. Contact Office before taking more road lessons or a driving test.`
                  : `This licence ${dates.days_until_expiry === 0 ? 'expires today' : `expires in ${dates.days_until_expiry} days`}. Contact Office to plan the next step.`}
              </Notice>
            )}
          </>
        ) : (
          <p className="text-sm text-muted-foreground">Office has not recorded a {dates.has_licence_track ? 'Learner’s Licence' : 'full licence'} yet.</p>
        )}
        <p className={cn('text-sm', learner && licence && 'border-t pt-3')}>
          {dates.road_lessons_bookable
            ? 'The licence requirement for road lessons is met. Lessons still depend on available times and course requirements.'
            : 'Road lessons cannot be booked until Office records a valid licence.'}
        </p>
      </div>
    </Section>
  )
}

export function LicenceLoadError({ message, retry }: { message: string; retry: () => void }) {
  return (
    <div className="grid justify-items-start gap-3">
      <ErrorMessage className="text-sm text-destructive">{message}</ErrorMessage>
      <Button variant="outline" className="h-11" onClick={retry}>Try again</Button>
    </div>
  )
}
