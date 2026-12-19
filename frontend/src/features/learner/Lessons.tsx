import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { BookLesson } from '@/features/learner/BookLesson'
import { LessonCard } from '@/features/learner/LessonCard'
import { MoveLesson } from '@/features/learner/MoveLesson'
import { api, ApiError, unwrap } from '@/shared/api/client'
import { Button } from '@/shared/ui/button'
import { useMe } from '@/shared/useMe'

export function Lessons() {
  const { data: me } = useMe()
  const learnerId = me?.learner?.id
  const client = useQueryClient()
  const [booking, setBooking] = useState(false)
  const [notice, setNotice] = useState('')
  const [cancelling, setCancelling] = useState<string | null>(null)
  const [moving, setMoving] = useState<string | null>(null)
  const schedule = useQuery({
    queryKey: ['learner-schedule', learnerId],
    queryFn: ({ signal }) => unwrap(api.GET('/api/learners/{learner_id}/lessons', {
      params: { path: { learner_id: learnerId ?? '' } }, signal,
    })),
    enabled: learnerId !== undefined,
  })

  async function refreshLessons() {
    await Promise.all([
      client.invalidateQueries({ queryKey: ['learner-home'] }),
      client.invalidateQueries({ queryKey: ['learner-schedule', learnerId] }),
      client.invalidateQueries({ queryKey: ['course-slots', learnerId] }),
      client.invalidateQueries({ queryKey: ['move-slots'], refetchType: 'none' }),
    ])
  }

  async function onBooked() {
    await refreshLessons()
    setBooking(false)
    setNotice('Lesson booked.')
  }

  async function onMoved() {
    await refreshLessons()
    setMoving(null)
    setNotice('Lesson moved. No lesson was used.')
  }

  const cancellation = useMutation({
    mutationFn: ({ id, usesLesson }: { id: string; usesLesson: boolean }) => unwrap(
      api.POST('/api/lessons/{lesson_id}/cancel', {
        params: { path: { lesson_id: id } },
        body: { expected_uses_lesson: usesLesson },
      }),
    ),
    async onSuccess(result) {
      await refreshLessons()
      setCancelling(null)
      setNotice(result.uses_lesson ? 'Lesson cancelled. This used one lesson.' : 'Lesson cancelled. No lesson was used.')
    },
    async onError(error) {
      if (error instanceof ApiError && (error.code === 'CANCELLATION_CHANGED' || error.status === 422)) {
        await schedule.refetch()
      }
    },
  })

  return (
    <div className="grid gap-4">
      <h1 className="text-2xl font-semibold">Lessons</h1>
      {schedule.isPending && <p role="status">Loading your lessons…</p>}
      {schedule.isError && (
        <>
          <p role="alert">{schedule.error.message}</p>
          <Button variant="outline" className="h-11" onClick={() => void schedule.refetch()}>Try again</Button>
        </>
      )}
      {notice && <p role="status">{notice}</p>}
      {cancellation.isError && <p role="alert">{cancellation.error.message}</p>}
      {schedule.data && (
        <>
          <section className="grid gap-2" aria-labelledby="upcoming-lessons">
            <h2 id="upcoming-lessons" className="font-semibold">Upcoming</h2>
            {schedule.data.upcoming.length === 0 && <p className="text-muted-foreground">No upcoming lessons.</p>}
            {schedule.data.upcoming.map((lesson) => (
              <div key={lesson.id} className="grid gap-2">
                <LessonCard lesson={lesson} />
                {moving === lesson.id ? (
                  <MoveLesson lessonId={lesson.id} onMoved={onMoved} onClose={() => setMoving(null)} />
                ) : lesson.can_move ? (
                  <Button variant="outline" className="h-11" disabled={moving !== null || cancelling !== null}
                    onClick={() => { setMoving(lesson.id); setNotice(''); cancellation.reset() }}>
                    Move lesson
                  </Button>
                ) : lesson.can_cancel && (
                  <p className="text-sm text-muted-foreground">You can only move a lesson up to 3 hours before it starts.</p>
                )}
                {lesson.can_cancel && (cancelling === lesson.id ? (
                  <div className="grid gap-2">
                    <Button variant="destructive" className="min-h-11 whitespace-normal"
                      disabled={cancellation.isPending || schedule.isError}
                      onClick={() => cancellation.mutate({ id: lesson.id, usesLesson: lesson.cancel_uses_lesson })}>
                      {cancellation.isPending ? 'Cancelling…' : lesson.cancel_uses_lesson
                        ? 'Cancel lesson, uses 1 lesson' : 'Cancel lesson, no lesson used'}
                    </Button>
                    <Button variant="outline" className="h-11" disabled={cancellation.isPending}
                      onClick={() => { setCancelling(null); cancellation.reset() }}>
                      Keep lesson
                    </Button>
                  </div>
                ) : (
                  <Button variant="outline" className="h-11" disabled={cancellation.isPending || moving !== null}
                    onClick={() => { setCancelling(lesson.id); setNotice(''); cancellation.reset() }}>
                    Cancel lesson
                  </Button>
                ))}
              </div>
            ))}
            {schedule.data.still_to_schedule === null && <p>Office can help you set up a course.</p>}
            {schedule.data.still_to_schedule === 0 && <p>No course lessons left to schedule.</p>}
            {!booking && (schedule.data.still_to_schedule ?? 0) > 0 && (
              <Button className="h-11" disabled={moving !== null} onClick={() => { setBooking(true); setNotice('') }}>
                Find free times
              </Button>
            )}
            {booking && moving === null && learnerId && (schedule.data.still_to_schedule ?? 0) > 0 && (
              <BookLesson learnerId={learnerId} today={schedule.data.today} onBooked={onBooked} />
            )}
          </section>
          <section className="grid gap-2" aria-labelledby="past-lessons">
            <h2 id="past-lessons" className="font-semibold">Past</h2>
            {schedule.data.past.length === 0 && <p className="text-muted-foreground">No lesson history yet.</p>}
            {schedule.data.past.map((lesson) => <LessonCard key={lesson.id} lesson={lesson} />)}
          </section>
        </>
      )}
    </div>
  )
}
