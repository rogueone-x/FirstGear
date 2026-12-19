import { useQuery } from '@tanstack/react-query'
import { api, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'

export type AttentionItem = components['schemas']['AttentionItem']
export type Day = components['schemas']['Day']
export type DayLesson = components['schemas']['DayLesson']
export type Plan = components['schemas']['RecoveryPlan']
export type PlanItem = components['schemas']['RecoveryItem']

export const useAttention = () => useQuery({
  queryKey: ['attention'],
  queryFn: () => unwrap(api.GET('/api/attention')),
  refetchInterval: 4_000,
})

/** One school day. Without a date it is today, by the school's clock. */
export const useDay = (date: string, enabled = true) => useQuery({
  queryKey: ['office-day', date],
  queryFn: () => unwrap(api.GET('/api/day', { params: { query: date ? { date } : {} } })),
  refetchInterval: 5_000,
  enabled,
})

export const planKey = (id: string) => ['recovery-plan', id] as const
export const fetchPlan = (id: string) => unwrap(api.GET('/api/recovery-plans/{plan_id}', {
  params: { path: { plan_id: id } },
}))
export const usePlan = (id: string) => useQuery({
  queryKey: planKey(id), queryFn: () => fetchPlan(id), refetchInterval: 5_000, enabled: id !== '',
})

/** One person as the People list shows them, with what they need next. */
export const useLearnerSummary = (id: string) => useQuery({
  queryKey: ['learners', 'summary', id],
  queryFn: async () => (await unwrap(api.GET('/api/learners', { params: { query: { learner_id: Number(id) } } })))[0] ?? null,
  refetchInterval: 15_000,
  enabled: /^\d+$/.test(id),
})

export const useLearnerLessons = (id: string) => useQuery({
  queryKey: ['office-lesson-history', id],
  queryFn: () => unwrap(api.GET('/api/learners/{learner_id}/lessons', { params: { path: { learner_id: id } } })),
  enabled: id !== '',
})

export const lessonPath = (id: string, date: string) => `/office/schedule/lessons/${id}?date=${date}`
