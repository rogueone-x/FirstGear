import { useQuery } from '@tanstack/react-query'
import { api, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'

export type Lesson = components['schemas']['InstructorLesson']
export type Incident = components['schemas']['Incident']

export const useToday = () => useQuery({
  queryKey: ['instructor-today'], queryFn: () => unwrap(api.GET('/api/instructors/me/today')), refetchInterval: 15_000,
})
export const useIncidents = () => useQuery({
  queryKey: ['instructor-incidents'], queryFn: () => unwrap(api.GET('/api/instructors/me/incidents')), refetchInterval: 15_000,
})

export const hasStarted = (lesson: Lesson, now: string) => new Date(lesson.starts_at) <= new Date(now)
export const isOver = (lesson: Lesson, now: string) => new Date(lesson.ends_at) <= new Date(now)

/** What Office has decided. It says nothing about whether the vehicle works again. */
export function decisionText({ state, remaining, affected }: Incident) {
  switch (state) {
    case 'no_lessons': return 'No lessons today were affected'
    case 'awaiting_office': return `Office to decide on ${affected} affected ${affected === 1 ? 'lesson' : 'lessons'}`
    case 'partly_decided': return `Office has decided on some lessons, ${remaining} to go`
    case 'decided': return 'Office has settled the affected lessons'
  }
}
