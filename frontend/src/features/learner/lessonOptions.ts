import { z } from 'zod'
import type { components } from '@/shared/api/schema'

export type LessonOption = components['schemas']['Option']
const ref = z.object({ id: z.string(), name: z.string() })
export const lessonOptionsSchema = z.array(z.object({
  instructor: ref,
  vehicle: ref,
  starts_at: z.iso.datetime({ offset: true }),
  ends_at: z.iso.datetime({ offset: true }),
  reason: z.string(),
}))

export const optionKey = (option: LessonOption) => `${option.starts_at}/${option.instructor.id}/${option.vehicle.id}`
