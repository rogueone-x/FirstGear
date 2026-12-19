import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { ReportBreakdown } from '@/features/instructor/ReportBreakdown'
import { RateLesson } from '@/features/instructor/RateLesson'
import { TestReady } from '../TestReady'
import { labels, weakest } from '@/features/skillLevels'
import { api, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { useToken } from '@/shared/session'
import { Button } from '@/shared/ui/button'

const timeFormat = new Intl.DateTimeFormat('en-IN', {
  timeZone: 'Asia/Kolkata', hour: 'numeric', minute: '2-digit', hour12: true,
})
const dateFormat = new Intl.DateTimeFormat('en-IN', {
  timeZone: 'Asia/Kolkata', weekday: 'long', day: 'numeric', month: 'long',
})
const time = (value: string) => timeFormat.format(new Date(value))

export function Today() {
  const token = useToken()
  const queryClient = useQueryClient()
  const [selection, setSelection] = useState<{ next: string | null; id: string | null } | null>(null)
  const [message, setMessage] = useState('')
  const [ratingLesson, setRatingLesson] = useState<components['schemas']['InstructorLesson'] | null>(null)
  const today = useQuery({
    queryKey: ['instructor-today', token],
    queryFn: () => unwrap(api.GET('/api/instructors/me/today')),
    enabled: token !== null,
    refetchInterval: 15_000,
  })
  const lessons = today.data?.lessons ?? []
  const next = lessons.find((lesson) => lesson.status === 'confirmed')
  const nextId = next?.id ?? null
  const expanded = selection?.next === nextId ? selection.id : nextId
  const mark = useMutation({
    mutationFn: ({ id, action, body }: {
      id: string
      action: 'complete' | 'no-show'
      body?: components['schemas']['CompleteLesson']
    }) =>
      action === 'complete'
        ? unwrap(api.POST('/api/lessons/{lesson_id}/complete', {
            params: { path: { lesson_id: id } }, body: body ?? {},
          }))
        : unwrap(api.POST('/api/lessons/{lesson_id}/no-show', {
            params: { path: { lesson_id: id } },
          })),
    onSuccess: async (_, variables) => {
      setRatingLesson(null)
      void queryClient.invalidateQueries({ queryKey: ['progress'] })
      setMessage(variables.action === 'complete' ? 'Lesson completed.' : 'No-show recorded.')
      await queryClient.invalidateQueries({ queryKey: ['instructor-today', token] })
    },
    onError: (error, variables) => {
      if (variables.action === 'no-show') setMessage(error.message)
    },
  })

  return (
    <section className="min-w-0 space-y-4" aria-labelledby="instructor-today-title">
      <h1 id="instructor-today-title" className="text-2xl font-semibold">Today</h1>
      {today.isPending && <p role="status">Loading your lessons…</p>}
      {today.isError && (
        <div role="alert">
          <p>Could not load your lessons. {today.error.message}</p>
          <Button variant="outline" className="mt-2 min-h-11" onClick={() => void today.refetch()}>
            Try again
          </Button>
        </div>
      )}
      {message && <p role="status">{message}</p>}
      {ratingLesson && <RateLesson lesson={ratingLesson} pending={mark.isPending} error={mark.error?.message}
        cancel={() => setRatingLesson(null)}
        save={body => mark.mutate({ id: ratingLesson.id, action: 'complete', body })} />}
      {today.isSuccess && lessons.length === 0 && (
        <div className="space-y-2 rounded-lg border p-4">
          <p>No lessons today</p>
          <p>
            {today.data.next_working_day
              ? `Next working day: ${dateFormat.format(new Date(`${today.data.next_working_day}T12:00:00+05:30`))}`
              : 'No upcoming working day is scheduled in the next year.'}
          </p>
        </div>
      )}
      <div className="space-y-3">
        {lessons.map((lesson) => {
          const isOpen = expanded === lesson.id
          const focus = weakest(lesson.skills)
          const canMark = lesson.status === 'confirmed' && today.data !== undefined &&
            new Date(lesson.starts_at).getTime() <= new Date(today.data.now).getTime()
          return (
            <article key={lesson.id} className="min-w-0 rounded-lg border bg-card">
              <button
                type="button"
                className="flex min-h-14 w-full items-center justify-between gap-2 p-4 text-left"
                aria-expanded={isOpen}
                onClick={() => setSelection({ next: nextId, id: isOpen ? null : lesson.id })}
              >
                <span className="min-w-0 break-words font-semibold">
                  {time(lesson.starts_at)} · {lesson.learner.name}
                </span>
                <span className="shrink-0 text-sm">{lesson.status.replaceAll('_', ' ')}</span>
              </button>
              {isOpen && (
                <div className="space-y-3 border-t p-4">
                  <p>{time(lesson.starts_at)}–{time(lesson.ends_at)} · {lesson.vehicle.name}</p>
                  {lesson.changed_by_school && <p role="status" className="font-semibold">
                    Office approved a change to this lesson. Check its new time and vehicle.
                  </p>}
                  {lesson.new_to_you && <p className="font-semibold">New to you</p>}
                  {lesson.last_note && <p className="break-words">Last note: {lesson.last_note}</p>}
                  {focus.length > 0 && (
                    <div className="rounded-lg bg-muted p-3 text-sm">
                      <h2 className="mb-1 font-semibold">Skills to practise</h2>
                      {focus.map(skill => <p key={skill.id}>{skill.name} · {labels[skill.rating!]}</p>)}
                    </div>
                  )}
                  <p className="break-words">Pick-up: {lesson.pickup_address || 'No pick-up'}</p>
                  <p className="break-all">
                    Phone: <a className="text-primary underline" href={`tel:${lesson.phone}`}>{lesson.phone}</a>
                  </p>
                  {lesson.status === 'confirmed' && (
                    <>
                      {!canMark && <p className="text-sm text-muted-foreground">Available once the lesson starts.</p>}
                      <div className="flex flex-wrap gap-2">
                        <Button className="min-h-11" disabled={!canMark || mark.isPending}
                          onClick={() => { mark.reset(); setMessage(''); setRatingLesson(lesson) }}>
                          Complete lesson
                        </Button>
                        <Button variant="outline" className="min-h-11" disabled={!canMark || mark.isPending}
                          onClick={() => mark.mutate({ id: lesson.id, action: 'no-show' })}>
                          No-show
                        </Button>
                      </div>
                    </>
                  )}
                  <ReportBreakdown vehicle={lesson.vehicle} />
                  {lesson.status !== 'no_show' && lesson.kind !== 'trial' && <TestReady id={lesson.learner.id} />}
                </div>
              )}
            </article>
          )
        })}
      </div>
    </section>
  )
}
