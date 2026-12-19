import { ErrorMessage } from '@/shared/ui/feedback'
import { Refusal, Section, useChange } from '@/shared/ui/page'
import { useProgress } from './learner/useProgress'
import { api, unwrap } from '@/shared/api/client'
import { Button } from '@/shared/ui/button'

export function TestReady({ id }: { id: string }) {
  const progress = useProgress(id)
  const status = progress.data?.test_ready
  const change = useChange((confirmed: boolean) => unwrap(api.POST('/api/learners/{learner_id}/test-ready', {
      params: { path: { learner_id: id } }, body: { confirmed },
  })))
  if (progress.isError) return <ErrorMessage>{progress.error.message}</ErrorMessage>
  if (!status) return null
  return <Section id="test-ready" title="Driving readiness">
    <p>{status.confirmed_by ? `Confirmed by ${status.confirmed_by}` : 'Not confirmed by an instructor'}</p>
    {status.can_change && <>
      {status.suggested && <p>All driving skills are rated Getting there or Confident. Consider confirming Test-Ready.</p>}
      <Button variant="outline" className="justify-self-start" disabled={change.isPending} onClick={() => change.mutate(!status.confirmed_by)}>
        {status.confirmed_by ? 'Withdraw Test-Ready' : 'Confirm Test-Ready'}
      </Button>
      <Refusal error={change.error} />
    </>}
  </Section>
}
