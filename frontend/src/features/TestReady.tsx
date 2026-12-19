import { Badge } from '@/shared/ui/badge'
import { Card } from '@/shared/ui/card'
import { ErrorMessage } from '@/shared/ui/feedback'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useProgress } from './learner/useProgress'
import { api, unwrap } from '@/shared/api/client'
import { Button } from '@/shared/ui/button'

export function TestReady({ id }: { id: string }) {
  const progress = useProgress(id)
  const status = progress.data?.test_ready
  const cache = useQueryClient()
  const change = useMutation({
    mutationFn: (confirmed: boolean) => unwrap(api.POST('/api/learners/{learner_id}/test-ready', {
      params: { path: { learner_id: id } }, body: { confirmed },
    })),
    onSuccess: () => cache.invalidateQueries({ queryKey: ['progress', id] }),
  })
  if (progress.isError) return <ErrorMessage>{progress.error.message}</ErrorMessage>
  if (!status) return null
  return <Card asChild className="grid gap-3 p-4 sm:p-5"><section>
    <h2 className="font-semibold">Test-Ready · RTO driving test</h2>
    <Badge variant={status.confirmed_by ? "default" : "secondary"}>{status.confirmed_by ? `Confirmed by ${status.confirmed_by}` : 'Not confirmed'}</Badge>
    {status.can_change && <>
      {status.suggested && <p>All driving skills are rated Getting there or Confident. Consider confirming Test-Ready.</p>}
      <Button className="min-h-11" disabled={change.isPending} onClick={() => change.mutate(!status.confirmed_by)}>
        {status.confirmed_by ? 'Withdraw Test-Ready' : 'Confirm Test-Ready'}
      </Button>
      {change.isError && <ErrorMessage>{change.error.message}</ErrorMessage>}
    </>}
  </section></Card>
}
