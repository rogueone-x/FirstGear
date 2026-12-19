import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router'
import { plainDate } from '@/features/learner/licenceDates'
import { LicenceLoadError } from '@/features/learner/LicenceDatesCard'
import { api, unwrap } from '@/shared/api/client'

export function Learners() {
  const learners = useQuery({
    queryKey: ['learners'],
    queryFn: () => unwrap(api.GET('/api/learners')),
    refetchInterval: 15_000,
  })
  const expiring = learners.data?.filter((learner) => learner.licence_dates.expiry_warning)

  return (
    <div className="mx-auto grid max-w-5xl gap-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold">Learners</h1>
        <Link className="inline-block py-2 font-medium text-primary underline" to="/office/learners/enquiries/new">
          New enquiry
        </Link>
      </div>
      {learners.isPending && <p role="status">Loading learners…</p>}
      {learners.isError && <LicenceLoadError message={learners.error.message} retry={() => void learners.refetch()} />}
      {expiring && expiring.length > 0 && (
        <section className="rounded-lg border p-4" aria-labelledby="expiry-heading">
          <h2 id="expiry-heading" className="text-lg font-semibold">Licence expirations needing attention</h2>
          <ul className="mt-2 grid gap-2">
            {expiring.map(({ id, name, licence_dates: dates }) => (
              <li key={id}>
                <Link className="inline-block py-2 text-primary underline" to={`/office/learners/${id}`}>
                  {name} — {dates.expiry_warning === 'expired' ? 'expired' : 'expires'} {plainDate(dates.licence!.expires_on)}
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}
      {learners.data?.length === 0 && <p>No learners yet.</p>}
      {learners.data && learners.data.length > 0 && (
        <ul className="divide-y rounded-lg border">
          {learners.data.map((learner) => (
            <li key={learner.id}>
              <Link to={`/office/learners/${learner.id}`} className="flex min-h-16 flex-wrap items-center justify-between gap-2 p-4 hover:bg-muted">
                <span className="font-semibold text-primary">{learner.name}</span>
                <span className="text-sm text-muted-foreground">{learner.phone}</span>
                <span className="text-sm">{learner.licence_dates.licence ? 'View licence dates' : 'Record licence'}</span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
