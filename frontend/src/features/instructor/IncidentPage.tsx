import { useQuery } from '@tanstack/react-query'
import { CalendarDays, ClipboardCheck } from 'lucide-react'
import { Link, useParams } from 'react-router'
import { BackLink } from '@/app/navigation'
import { decisionText } from '@/features/instructor/queries'
import { api, ApiError, unwrap } from '@/shared/api/client'
import { dayAndTime } from '@/shared/format'
import { Button } from '@/shared/ui/button'
import { Facts, Loaded, Notice, PageHeader } from '@/shared/ui/page'

/** What became of a breakdown this instructor reported. Other people's lessons stay with Office. */
export function IncidentPage() {
  const { planId = '' } = useParams()
  const incident = useQuery({
    queryKey: ['instructor-incidents', planId],
    queryFn: () => unwrap(api.GET('/api/instructors/me/incidents/{plan_id}', { params: { path: { plan_id: planId } } })),
    refetchInterval: 15_000,
  })
  const gone = incident.error instanceof ApiError && incident.error.status === 404
  return <div className="grid gap-4">
    <PageHeader back={<BackLink to="/instructor" label="Today" />} title={incident.data ? `${incident.data.vehicle.name} breakdown` : 'Breakdown report'} />
    {gone ? <p>This record isn’t available.</p> : <Loaded query={incident} what="this report">{(data) => <>
      <Notice role="status" className="grid-cols-[auto_minmax(0,1fr)] items-center gap-3">
        <span aria-hidden className="flex items-center self-stretch border-r pr-3"><ClipboardCheck className="size-5" /></span>
        <b>Office has received your report.</b>
      </Notice>
      <div className="grid gap-3 rounded-lg border bg-card p-3">
        <Facts facts={[
          ['Reported', dayAndTime(data.reported_at)], ['Lessons', decisionText(data)],
          ['Vehicle', data.returned_at ? `Back in service since ${dayAndTime(data.returned_at)}` : 'Out of service until Office returns it'],
        ]} className="gap-y-0 divide-y [&>div]:py-2" />
        <p className="border-t pt-3">Any change to your own lessons shows in Today once Office approves it.</p>
      </div>
    </>}</Loaded>}
    {incident.isError && !gone && <p>We can’t say whether this is settled. Check your lessons in Today.</p>}
    <Button asChild className="justify-self-start"><Link to="/instructor"><CalendarDays aria-hidden />Check my lessons</Link></Button>
  </div>
}
