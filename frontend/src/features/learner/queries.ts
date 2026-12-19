import { useQuery } from '@tanstack/react-query'
import { api, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'

export type Lesson = components['schemas']['LearnerLesson']

export const useHome = () => useQuery({
  queryKey: ['learner-home'],
  queryFn: ({ signal }) => unwrap(api.GET('/api/learners/me/home', { signal })),
  refetchInterval: 15_000,
})

export const useSchedule = (learnerId?: string) => useQuery({
  queryKey: ['learner-schedule', learnerId],
  queryFn: ({ signal }) => unwrap(api.GET('/api/learners/{learner_id}/lessons', {
    params: { path: { learner_id: learnerId! } }, signal,
  })),
  enabled: Boolean(learnerId),
})

export const useJoining = (learnerId?: string) => useQuery({
  queryKey: ['documents', learnerId],
  queryFn: () => unwrap(api.GET('/api/learners/{learner_id}/documents', { params: { path: { learner_id: learnerId! } } })),
  enabled: Boolean(learnerId),
})

export const documentNames = { id: 'ID', address: 'Address proof', photo: 'Photo' } as const

/** What is left of joining: what the learner has to send or sign, and what Office has to check. */
export function joiningState({ documents, signed_at }: components['schemas']['Joining']) {
  const kinds = Object.keys(documentNames)
  const sent = documents.filter((document) => kinds.includes(document.kind))
  const missing = kinds.length - sent.length + (signed_at ? 0 : 1)
  return { total: kinds.length + 1, missing, unchecked: sent.filter((document) => !document.checked_at).length }
}
