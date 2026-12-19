import { useQuery } from '@tanstack/react-query'
import { api, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'

export type LicenceDates = components['schemas']['LicenceSummary']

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

export function plainDate(value: string) {
  return new Intl.DateTimeFormat('en-IN', {
    day: 'numeric', month: 'long', year: 'numeric', timeZone: 'Asia/Kolkata',
  }).format(new Date(`${value}T00:00:00+05:30`))
}
