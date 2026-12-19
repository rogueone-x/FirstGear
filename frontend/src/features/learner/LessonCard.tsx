import { TaskLink } from '@/app/navigation'
import { kindText } from '@/features/learner/LessonDetails'
import type { Lesson } from '@/features/learner/queries'
import { clockTime, isoDay, shortDay, timeRange } from '@/shared/format'
import { Facts, RowArrow, rowLink, Rows, Tag } from '@/shared/ui/page'

const status: Record<Lesson['status'], string> = {
  drafted: 'Held, not confirmed', confirmed: 'Confirmed', completed: 'Completed', no_show: 'No-show',
  cancelled_by_learner: 'Cancelled by you', cancelled_by_school: 'Cancelled by the school',
}
export const lessonStatus = (lesson: Lesson, office = false) =>
  office && lesson.status === 'cancelled_by_learner' ? 'Cancelled by the learner' : status[lesson.status]

/** What the school changed about a lesson, field by field. */
export function changes(lesson: Lesson) {
  const before = lesson.changed_from
  if (!before) return []
  const at = (value: string) => isoDay(before.starts_at) === isoDay(lesson.starts_at) ? clockTime(value) : `${shortDay(value)}, ${clockTime(value)}`
  return ([['Time', at(before.starts_at), at(lesson.starts_at)], ['Vehicle', before.vehicle.name, lesson.vehicle.name],
    ['Instructor', before.instructor.name, lesson.instructor.name]] as const).filter(([, from, to]) => from !== to)
}

export function ChangeFacts({ lesson }: { lesson: Lesson }) {
  return <Facts facts={changes(lesson).map(([label, from, to]) => [label, <>{from} → <b>{to}</b></>])} />
}

export const pickup = (lesson: Lesson) => lesson.pickup_address || 'Not arranged'

/** Lessons by day, one thin row each. Every row opens its lesson. */
export function LessonRows({ lessons, to, back, office = false }: {
  lessons: Lesson[]
  to: (lesson: Lesson) => string
  back: string
  office?: boolean
}) {
  const days = [...new Set(lessons.map((lesson) => isoDay(lesson.starts_at)))]
  return <div className="grid gap-3">{days.map((day) => {
    const rows = lessons.filter((lesson) => isoDay(lesson.starts_at) === day)
    return <div key={day}>
      <h3 className="pb-1">{shortDay(rows[0].starts_at)}</h3>
      <Rows>{rows.map((lesson) => <li key={lesson.id}>
        <TaskLink back={back} id={`lesson-${lesson.id}`} to={to(lesson)} className={rowLink}>
          <span className="grid gap-0.5">
            <span className="font-medium tabular-nums">{timeRange(lesson.starts_at, lesson.ends_at)}{lesson.kind !== 'course' && ` · ${kindText(lesson.kind)}`}</span>
            <span className="text-[.8125rem] text-muted-foreground">{lesson.instructor.name} · {lesson.vehicle.name} · {lessonStatus(lesson, office)}</span>
            {lesson.changed_by_school && lesson.changed_from && <Tag tone="warning">Changed by the school</Tag>}
          </span><RowArrow />
        </TaskLink>
      </li>)}</Rows>
    </div>
  })}</div>
}
