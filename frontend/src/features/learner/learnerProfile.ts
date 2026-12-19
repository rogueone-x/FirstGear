import { useQuery } from '@tanstack/react-query'
import { api, unwrap } from '@/shared/api/client'

export const profileKey = (learnerId: string | undefined) => ['learner-profile', learnerId] as const

export function useLearnerProfile(learnerId: string | undefined) {
  return useQuery({
    queryKey: profileKey(learnerId),
    queryFn: ({ signal }) => unwrap(api.GET('/api/learners/{learner_id}/profile', {
      params: { path: { learner_id: learnerId ?? '' } }, signal,
    })),
    enabled: Boolean(learnerId),
  })
}
