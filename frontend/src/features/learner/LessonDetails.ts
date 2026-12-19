import type { components } from '@/shared/api/schema'

const kinds: Record<string, string> = {
  test: 'Driving test', trial: 'Trial lesson', extra: 'Extra lesson', course: 'Course lesson',
}
export const kindText = (kind: string) => kinds[kind] ?? kind

const statuses: Record<components['schemas']['StatusEnum'], string> = {
  drafted: 'Held, not yet accepted',
  confirmed: 'Confirmed',
  completed: 'Completed',
  no_show: 'No-show',
  cancelled_by_learner: 'Cancelled by the learner',
  cancelled_by_school: 'Cancelled by the school',
}
export const statusText = (status: string) => (statuses as Record<string, string>)[status] ?? status
