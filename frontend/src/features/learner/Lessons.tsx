import { Empty, EmptyDescription } from '@/shared/ui/empty'
import { ErrorMessage, Loading } from '@/shared/ui/feedback'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { useLocation } from 'react-router'
import { BookLesson } from '@/features/learner/BookLesson'
import { billKey, money } from './bill'
import { useDraft } from '@/features/learner/courseDraft'
import { DraftedSchedule } from '@/features/learner/DraftedSchedule'
import { LessonCard } from '@/features/learner/LessonCard'
import { MoveLesson } from '@/features/learner/MoveLesson'
import { StepTarget } from './StepTarget'
import { api, ApiError, unwrap } from '@/shared/api/client'
import { Button } from '@/shared/ui/button'
import { useMe } from '@/shared/useMe'

export function Lessons() {
  const { hash } = useLocation()
  const { data: me } = useMe()
  const learnerId = me?.learner?.id
  const draft = useDraft(learnerId)
  const client = useQueryClient()
  const [booking, setBooking] = useState(hash === '#book')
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
  const remaining = draft.data ? draft.data.still_to_schedule : schedule.data?.still_to_schedule
  const price = remaining === 0 ? schedule.data?.extra_price_paise : null
  const canBook = draft.data && !draft.data.road_lesson_notice && ((remaining ?? 0) > 0 || Boolean(price))
  const linkedId = /^#lesson-(\d+)$/.exec(hash)?.[1]
  const linkedLessonIsVisible = Boolean(linkedId && (
    schedule.data?.upcoming.some((lesson) => lesson.id === linkedId)
    || schedule.data?.past.some((lesson) => lesson.id === linkedId)
    || (draft.data?.status === 'ready' && draft.data.lessons.some((lesson) => lesson.id === linkedId))
  ))

  useEffect(() => {
    if (!linkedLessonIsVisible) return
    const target = document.getElementById(`lesson-${linkedId}`)
    target?.focus({ preventScroll: true })
    target?.scrollIntoView({ block: 'start' })
  }, [linkedId, linkedLessonIsVisible])

  async function refreshLessons() {
    await Promise.all([
      client.invalidateQueries({ queryKey: ['learner-home'] }),
      client.invalidateQueries({ queryKey: ['course-draft', learnerId] }),
      client.invalidateQueries({ queryKey: ['learner-schedule', learnerId] }),
      client.invalidateQueries({ queryKey: ['course-slots', learnerId] }),
      client.invalidateQueries({ queryKey: ['extra-slots', learnerId] }),
      client.invalidateQueries({ queryKey: billKey(learnerId) }),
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
    mutationFn: ({ id, usesLesson, keeps }: { id: string; usesLesson: boolean; keeps: boolean }) => unwrap(
      api.POST('/api/lessons/{lesson_id}/cancel', {
        params: { path: { lesson_id: id } },
        body: { expected_uses_lesson: usesLesson, expected_keeps_charge: keeps },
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
      <h1>Lessons</h1>
      {draft.data?.road_lesson_notice && <p>{draft.data.road_lesson_notice}</p>}
      {learnerId && <DraftedSchedule key={learnerId} learnerId={learnerId} draft={draft} />}
      {schedule.isPending && <Loading>Loading your lessons…</Loading>}
      {schedule.isError && (
        <>
          <ErrorMessage>{schedule.error.message}</ErrorMessage>
          <Button variant="outline" className="h-11" onClick={() => void schedule.refetch()}>Try again</Button>
        </>
      )}
      {notice && <p role="status">{notice}</p>}
      {cancellation.isError && <ErrorMessage>{cancellation.error.message}</ErrorMessage>}
      {schedule.data && (
        <>
          <section className="grid gap-4" aria-labelledby="upcoming-lessons">
            <h2 id="upcoming-lessons" className="font-semibold">Upcoming</h2>
            {schedule.data.upcoming.length === 0 && <Empty className="border p-6"><EmptyDescription>No upcoming lessons.</EmptyDescription></Empty>}
            {schedule.data.upcoming.map((lesson) => (
              <div key={lesson.id} id={`lesson-${lesson.id}`} tabIndex={-1} className="grid scroll-mt-4 gap-2 rounded-xl target:ring-2">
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
                      onClick={() => cancellation.mutate({ id: lesson.id, usesLesson: lesson.cancel_uses_lesson, keeps: lesson.cancel_keeps_charge })}>
                      {cancellation.isPending ? 'Cancelling…' : lesson.kind === 'extra'
                        ? lesson.cancel_keeps_charge ? 'Cancel and keep charge' : 'Cancel and remove charge'
                        : lesson.cancel_uses_lesson
                        ? 'Cancel lesson, uses 1 lesson' : 'Cancel lesson, no lesson used'}
                    </Button>
                    <Button variant="outline" className="h-11" disabled={cancellation.isPending}
                      onClick={() => { setCancelling(null); cancellation.reset() }}>
                      Keep lesson
                    </Button>
                  </div>
                ) : (
                  <Button variant="ghost" className="h-11" disabled={cancellation.isPending || moving !== null}
                    onClick={() => { setCancelling(lesson.id); setNotice(''); cancellation.reset() }}>
                    Cancel lesson
                  </Button>
                ))}
              </div>
            ))}
            {remaining === null && <p>Office can help you set up a course.</p>}
            {remaining === 0 && <p>No course lessons left to schedule.</p>}
            {!booking && canBook && (
              <Button className="h-11" disabled={moving !== null} onClick={() => { setBooking(true); setNotice('') }}>
                {price ? `Extra Lesson · ${money(price)} including GST` : 'Find free times'}
              </Button>
            )}
            {booking && moving === null && learnerId && canBook && (
              <StepTarget id="book">
                {hash === '#book' && !price && <p>Use your included lessons before paying for extra lessons.</p>}
                <BookLesson key={price ?? 'course'} kind={price ? 'extra' : 'course'} price={price}
                  learnerId={learnerId} today={schedule.data.today} onBooked={onBooked} />
              </StepTarget>
            )}
          </section>
          <section className="grid gap-4" aria-labelledby="past-lessons">
            <h2 id="past-lessons" className="font-semibold">Past</h2>
            {schedule.data.past.length === 0 && <Empty className="border p-6"><EmptyDescription>No lesson history yet.</EmptyDescription></Empty>}
            {schedule.data.past.map((lesson) => (
              <div key={lesson.id} id={`lesson-${lesson.id}`} tabIndex={-1}><LessonCard lesson={lesson} /></div>
            ))}
          </section>
        </>
      )}
    </div>
  )
}
