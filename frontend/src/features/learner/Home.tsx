import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router'
import { LessonCard } from '@/features/learner/LessonCard'
import { api, unwrap } from '@/shared/api/client'
import { Button } from '@/shared/ui/button'

export function Home() {
  const home = useQuery({
    queryKey: ['learner-home'],
    queryFn: ({ signal }) => unwrap(api.GET('/api/learners/me/home', { signal })),
  })

  return (
    <div className="grid gap-4">
      <h1 className="text-2xl font-semibold">Home</h1>
      {home.isPending && <p role="status">Loading your next lesson…</p>}
      {home.isError && (
        <div className="grid gap-2">
          <p role="alert">{home.error.message}</p>
          <Button variant="outline" className="h-11" onClick={() => void home.refetch()}>Try again</Button>
        </div>
      )}
      {home.data && (
        <>
          <p><strong>{home.data.lessons_left}</strong> {home.data.lessons_left === 1 ? 'lesson' : 'lessons'} left</p>
          <section className="grid gap-2" aria-labelledby="next-lesson">
            <h2 id="next-lesson" className="font-semibold">Next lesson</h2>
            {home.data.next_lesson
              ? <LessonCard lesson={home.data.next_lesson} />
              : <p className="text-muted-foreground">You have no upcoming lessons.</p>}
          </section>
          <Button asChild className="h-11"><Link to="/learner/lessons">Go to Lessons</Link></Button>
        </>
      )}
    </div>
  )
}
