import { useQuery } from '@tanstack/react-query'
import { api, unwrap } from '@/shared/api/client'

export function useProgress(id?: string) {
  return useQuery({
    queryKey: ['progress', id],
    enabled: !!id,
    queryFn: ({ signal }) => unwrap(api.GET('/api/learners/{learner_id}/progress', {
      params: { path: { learner_id: id! } }, signal,
    })),
    refetchInterval: 15_000,
  })
}
