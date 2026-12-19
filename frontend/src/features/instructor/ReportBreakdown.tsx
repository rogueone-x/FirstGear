import { useMutation, useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { api, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { Button } from '@/shared/ui/button'

function affected(count: number) {
  if (count === 0) return 'No lessons are affected today.'
  return `${count} ${count === 1 ? 'lesson is' : 'lessons are'} affected. Nothing moves until Office approves the new plan.`
}

/** One tap to report, and one to confirm that it is the right vehicle. */
export function ReportBreakdown({ vehicle }: { vehicle: components['schemas']['Ref'] }) {
  const [confirming, setConfirming] = useState(false)
  const report = useMutation({
    mutationFn: () => unwrap(api.POST('/api/vehicles/{vehicle_id}/breakdown', {
      params: { path: { vehicle_id: vehicle.id } },
    })),
  })
  const today = useQuery({
    queryKey: ['instructor-today-breakdown', vehicle.id],
    queryFn: () => unwrap(api.GET('/api/instructors/me/today')),
    enabled: report.isSuccess,
    refetchInterval: 15_000,
  })

  if (report.isSuccess) {
    const changed = today.data?.lessons.filter((lesson) => lesson.changed_by_school).length ?? 0
    return (
      <p role="status" className="rounded-md border p-3">
        <b>Office has been told.</b>{' '}
        {changed > 0
          ? `${changed} ${changed === 1 ? 'lesson has' : 'lessons have'} moved after Office approved. Check your updated Today lessons.`
          : affected(report.data.affected_lessons)}
      </p>
    )
  }
  if (!confirming) {
    return (
      <Button variant="outline" className="min-h-11" onClick={() => setConfirming(true)}>
        Report breakdown
      </Button>
    )
  }
  return (
    <div role="group" aria-label={`Report ${vehicle.name}`} className="space-y-3 rounded-md border p-3">
      <p><b>Is it {vehicle.name}?</b> It will go out of service until Office returns it.</p>
      {report.isError && <p role="alert" className="text-sm text-destructive">{report.error.message}</p>}
      <div className="flex flex-wrap gap-2">
        <Button variant="destructive" className="min-h-11" disabled={report.isPending}
          onClick={() => report.mutate()}>
          {report.isPending ? 'Reporting…' : `Yes, report ${vehicle.name}`}
        </Button>
        <Button variant="outline" className="min-h-11" disabled={report.isPending}
          onClick={() => setConfirming(false)}>
          Cancel
        </Button>
      </div>
    </div>
  )
}
