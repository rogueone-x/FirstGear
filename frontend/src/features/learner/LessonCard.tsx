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

function Details({ title, place }: { title: string; place: NonNullable<Lesson['changed_from']> }) {
  return (
    <div className="min-w-0">
      <p className="font-medium">{title}</p>
      <p>{lessonTime(place.starts_at, place.ends_at)}</p>
      <p>{place.instructor.name}</p>
      <p>{place.vehicle.name}</p>
    </div>
  )
}

export function LessonCard({ lesson }: { lesson: Lesson }) {
  return (
    <article className="grid gap-1 rounded-lg border p-3 text-sm wrap-anywhere">
      {lesson.kind === 'test' && <p className="font-semibold">Driving test</p>}
      {lesson.kind === 'trial' && <p className="font-semibold">Trial Lesson</p>}
      {lesson.kind === 'extra' && <p className="font-semibold">Extra Lesson</p>}
      <time dateTime={lesson.starts_at} className="font-semibold">
        {lessonTime(lesson.starts_at, lesson.ends_at)}
      </time>
      <p>{lesson.instructor.name} · {lesson.vehicle.name}</p>
      <p className="text-muted-foreground">
        {lesson.pickup_address ? `Pick-up: ${lesson.pickup_address}` : 'No home pick-up'}
      </p>
      <p>{statusLabel[lesson.status]}</p>
      {lesson.changed_by_school && (lesson.can_move || lesson.can_cancel) && (
        <div className="mt-1 grid gap-2 border-t pt-2">
          <p className="font-semibold">The school changed this lesson</p>
          {lesson.changed_from && (
            <div className="grid grid-cols-2 gap-3">
              <Details title="Before" place={lesson.changed_from} />
              <Details title="Now" place={lesson} />
            </div>
          )}
          <p>You can {lesson.can_cancel ? 'move or cancel' : 'move'} this free of charge.</p>
        </div>
      )}
    </article>
  )
}
