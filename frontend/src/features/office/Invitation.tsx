import { useQuery } from '@tanstack/react-query'
import { api, ApiError, unwrap } from '@/shared/api/client'
import { dayAndTime } from '@/shared/format'
import { Button } from '@/shared/ui/button'
import { Loaded, Notice, Refusal, useChange } from '@/shared/ui/page'

/** Whether a learner can log in yet, which is apart from whether they are enrolled. */
export function Invitation({ learnerId }: { learnerId: string }) {
  const path = { learner_id: learnerId }
  const invitation = useQuery({
    queryKey: ['invitation', learnerId],
    queryFn: () => unwrap(api.GET('/api/learners/{learner_id}/invitation', { params: { path } })),
    // The email is tried in the background, so look again until it has been.
    refetchInterval: ({ state }) => state.data?.email_status === 'pending' ? 4_000 : false,
  })
  const resend = useChange(() => unwrap(api.POST('/api/learners/{learner_id}/invitation/reissue', { params: { path } })))
  if (invitation.error instanceof ApiError && invitation.error.status === 404) return <p>No login. This learner has no email on record.</p>
  return <Loaded query={invitation} what="the invitation">{(data) => {
    if (data.activated) return null
    const failed = data.email_status === 'failed'
    return <Notice tone={failed || data.expired ? 'warning' : 'plain'} aria-label="Invitation">
      <p><b>{data.expired ? 'The invitation has expired.' : {
        sent: 'Invitation sent.', pending: 'Invitation being sent…', failed: 'The invitation email couldn’t be sent.', unknown: 'Invitation made.',
      }[data.email_status ?? 'unknown']}</b>{' '}
        {failed && 'They are enrolled, so there is nothing to enrol again. '}
        {data.email} · password not set yet{!data.expired && !failed && `, link works until ${dayAndTime(data.expires_at)}`}</p>
      {data.can_reissue && <Button variant="outline" className="justify-self-start" disabled={resend.isPending} onClick={() => resend.mutate()}>{resend.isPending ? 'Sending…' : 'Send a new invitation'}</Button>}
      {data.can_reissue && <p className="text-[.8125rem]">A new invitation stops the earlier link from working.</p>}
      <Refusal error={resend.error} />
    </Notice>
  }}</Loaded>
}
