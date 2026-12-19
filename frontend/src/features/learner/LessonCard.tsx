import { lessonTime } from '@/features/learner/lessonTime'
import type { components } from '@/shared/api/schema'

type Lesson = components['schemas']['LearnerLesson']

const statusLabel: Record<Lesson['status'], string> = {
  drafted: 'Drafted',
  confirmed: 'Confirmed',
  completed: 'Completed',
  no_show: 'No-show',
  cancelled_by_learner: 'Cancelled by you',
  cancelled_by_school: 'Cancelled by the school',
}

export function LessonCard({ lesson }: { lesson: Lesson }) {
  return (
    <article className="grid gap-1 rounded-lg border p-3 text-sm wrap-anywhere">
      {lesson.kind === 'test' && <p className="font-semibold">Driving test</p>}
      <time dateTime={lesson.starts_at} className="font-semibold">
        {lessonTime(lesson.starts_at, lesson.ends_at)}
      </time>
      <p>{lesson.instructor.name} · {lesson.vehicle.name}</p>
      <p className="text-muted-foreground">
        {lesson.pickup_address ? `Pick-up: ${lesson.pickup_address}` : 'No home pick-up'}
      </p>
      <p>{statusLabel[lesson.status]}</p>
    </article>
  )
}
