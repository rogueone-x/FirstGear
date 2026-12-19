import { useQuery } from '@tanstack/react-query'
import { api, unwrap } from '@/shared/api/client'

export function useDraft(learnerId?: string) {
  return useQuery({
    queryKey: ['course-draft', learnerId],
    queryFn: ({ signal }) => unwrap(api.GET('/api/learners/{learner_id}/draft', {
      params: { path: { learner_id: learnerId! } }, signal,
    })),
    enabled: Boolean(learnerId),
    refetchInterval: 15_000,
  })
}
