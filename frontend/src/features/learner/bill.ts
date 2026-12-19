import { useQuery } from '@tanstack/react-query'
import { api, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'

export type Bill = components['schemas']['Bill']
export const billKey = (id: string | undefined) => ['learner-bill', id] as const
const currency = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' })
export const money = (paise: number) => currency.format(paise / 100)

export function useBill(id: string | undefined) {
  return useQuery({
    queryKey: billKey(id), enabled: Boolean(id),
    queryFn: ({ signal }) => unwrap(api.GET('/api/learners/{learner_id}/bill', {
      params: { path: { learner_id: id ?? '' } }, signal,
    })),
  })
}
