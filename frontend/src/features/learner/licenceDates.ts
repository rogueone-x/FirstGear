import { useQuery } from '@tanstack/react-query'
import { api, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'

export type LicenceDates = components['schemas']['LicenceDetail']

export function useLicenceDates(learnerId: string | undefined) {
  return useQuery({
    queryKey: ['licence', learnerId],
    queryFn: () => unwrap(api.GET('/api/learners/{learner_id}/licence', {
      params: { path: { learner_id: learnerId! } },
    })),
    enabled: Boolean(learnerId),
    refetchInterval: 15_000,
  })
}

export { dateText as plainDate } from '@/shared/format'
