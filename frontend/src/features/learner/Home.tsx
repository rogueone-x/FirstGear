import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router'
import { LessonCard } from '@/features/learner/LessonCard'
import { api, unwrap } from '@/shared/api/client'
import { Button } from '@/shared/ui/button'

export function Home() {
  const client = useQueryClient()
  const home = useQuery({
    queryKey: ['learner-home'],
    queryFn: ({ signal }) => unwrap(api.GET('/api/learners/me/home', { signal })),
    refetchInterval: 15_000,
  })
  const dismiss = useMutation({
    mutationFn: (messageId: string) => unwrap(api.POST('/api/messages/{message_id}/seen', {
      params: { path: { message_id: messageId } },
    })),
    onSuccess: () => client.invalidateQueries({ queryKey: ['learner-home'] }),
  })

  return (
    <div className="grid gap-4">
      <h1 className="text-2xl font-semibold">Home</h1>
      <Link to="/learner/preferences" className="justify-self-start py-2 text-primary underline">Lesson needs and preferences</Link>
      {home.isPending && <p role="status">Loading your next lesson…</p>}
      {home.isError && (
        <div className="grid gap-2">
          <p role="alert">{home.error.message}</p>
          <Button variant="outline" className="h-11" onClick={() => void home.refetch()}>Try again</Button>
        </div>
      )}
      {home.data && (
        <>
          {home.data.banners.map((banner) => (
            <section key={banner.id} className="grid gap-2 rounded-lg border bg-card p-3" aria-label="Message from FirstGear">
              <p className="whitespace-pre-line">{banner.text}</p>
              {banner.lesson_id && <Link className="justify-self-start py-2 text-primary underline" to={`/learner/lessons#lesson-${banner.lesson_id}`}>Open lesson</Link>}
              <Button variant="outline" className="h-11 justify-self-start" disabled={dismiss.isPending}
                onClick={() => dismiss.mutate(banner.id)}>Dismiss message</Button>
              {dismiss.isError && dismiss.variables === banner.id && <p role="alert">{dismiss.error.message}</p>}
            </section>
          ))}
          <p><strong>{home.data.lessons_left}</strong> {home.data.lessons_left === 1 ? 'lesson' : 'lessons'} left</p>
          {home.data.road_lesson_notice && <p>{home.data.road_lesson_notice}</p>}
          {home.data.drafted_lessons > 0 && (
            <p>Your drafted schedule has {home.data.drafted_lessons} {home.data.drafted_lessons === 1 ? 'lesson' : 'lessons'} ready to review.</p>
          )}
          <section className="grid gap-2" aria-labelledby="next-lesson">
            <h2 id="next-lesson" className="font-semibold">Next lesson</h2>
            {home.data.next_lesson
              ? <LessonCard lesson={home.data.next_lesson} />
              : <p className="text-muted-foreground">You have no upcoming lessons.</p>}
          </section>
          <Button asChild className="h-11">
            <Link to="/learner/lessons">{home.data.drafted_lessons > 0 ? 'Review drafted schedule' : 'Go to Lessons'}</Link>
          </Button>
        </>
      )}
    </div>
  )
}
