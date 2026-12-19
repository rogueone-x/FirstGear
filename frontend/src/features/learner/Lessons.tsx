import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { BookLesson } from '@/features/learner/BookLesson'
import { LessonCard } from '@/features/learner/LessonCard'
import { api, unwrap } from '@/shared/api/client'
import { Button } from '@/shared/ui/button'
import { useMe } from '@/shared/useMe'

export function Lessons() {
  const { data: me } = useMe()
  const learnerId = me?.learner?.id
  const client = useQueryClient()
  const [booking, setBooking] = useState(false)
  const [booked, setBooked] = useState(false)
  const schedule = useQuery({
    queryKey: ['learner-schedule', learnerId],
    queryFn: ({ signal }) => unwrap(api.GET('/api/learners/{learner_id}/lessons', {
      params: { path: { learner_id: learnerId ?? '' } }, signal,
    })),
    enabled: learnerId !== undefined,
  })

  async function onBooked() {
    await Promise.all([
      client.invalidateQueries({ queryKey: ['learner-home'] }),
      client.invalidateQueries({ queryKey: ['learner-schedule', learnerId] }),
      client.invalidateQueries({ queryKey: ['course-slots', learnerId] }),
    ])
    setBooking(false)
    setBooked(true)
  }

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
      {booked && <p role="status">Lesson booked.</p>}
      {schedule.data && (
        <>
          <section className="grid gap-2" aria-labelledby="upcoming-lessons">
            <h2 id="upcoming-lessons" className="font-semibold">Upcoming</h2>
            {schedule.data.upcoming.length === 0 && <p className="text-muted-foreground">No upcoming lessons.</p>}
            {schedule.data.upcoming.map((lesson) => <LessonCard key={lesson.id} lesson={lesson} />)}
            {schedule.data.still_to_schedule === null && <p>Office can help you set up a course.</p>}
            {schedule.data.still_to_schedule === 0 && <p>No course lessons left to schedule.</p>}
            {!booking && (schedule.data.still_to_schedule ?? 0) > 0 && (
              <Button className="h-11" onClick={() => { setBooking(true); setBooked(false) }}>
                Find free times
              </Button>
            )}
            {booking && learnerId && (schedule.data.still_to_schedule ?? 0) > 0 && (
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
