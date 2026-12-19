import type { components } from '@/shared/api/schema'

export type Skill = components['schemas']['SkillLevel']
export type Rating = components['schemas']['RatingEnum']
export const labels = {
  needs_work: 'Needs work',
  getting_there: 'Getting there',
  confident: 'Confident',
} satisfies Record<Rating, string>

export function weakest(skills: Skill[]) {
  return skills.filter(({ rating }) => rating === 'needs_work' || rating === 'getting_there').slice(0, 3)
}
