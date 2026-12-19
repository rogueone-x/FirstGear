import { shortDay, timeRange } from '@/shared/format'

export const lessonTime = (startsAt: string, endsAt: string) => `${shortDay(startsAt)} · ${timeRange(startsAt, endsAt)}`
