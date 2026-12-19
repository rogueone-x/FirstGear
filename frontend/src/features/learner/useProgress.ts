import { useQuery } from '@tanstack/react-query'
import { api, unwrap } from '@/shared/api/client'
import { useToken } from '@/shared/session'

export function useProgress(id?: string) {
  const token = useToken()
  return useQuery({
    queryKey: ['progress', id, token],
    enabled: !!id,
    queryFn: ({ signal }) => unwrap(api.GET('/api/learners/{learner_id}/progress', {
      params: { path: { learner_id: id! } }, signal,
    })),
    refetchInterval: 15_000,
  })
}
