import { ArrowRight, ChevronRight, Route, SlidersHorizontal } from 'lucide-react'
import { Empty, EmptyDescription } from '@/shared/ui/empty'
import { Card } from '@/shared/ui/card'
import { ErrorMessage, Loading } from '@/shared/ui/feedback'
import { Tracks } from '../Tracks'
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
      <h1>Home</h1>
      <Button asChild variant="outline" className="justify-between">
        <Link to="/learner/preferences"><SlidersHorizontal />Lesson needs and preferences<ChevronRight className="ml-auto" /></Link>
      </Button>
      {home.isPending && <Loading>Loading your next lesson…</Loading>}
      {home.isError && (
        <div className="grid gap-2">
          <ErrorMessage>{home.error.message}</ErrorMessage>
          <Button variant="outline" className="h-11" onClick={() => void home.refetch()}>Try again</Button>
        </div>
      )}
      {home.data && (
        <>
          {home.data.banners.map((banner) => (
            <Card asChild key={banner.id} className="grid gap-3 p-4 sm:p-5"><section aria-label="Message from FirstGear">
              <p className="whitespace-pre-line">{banner.text}</p>
              {banner.lesson_id && <Link className="justify-self-start py-2 text-primary underline" to={`/learner/lessons#lesson-${banner.lesson_id}`}>Open lesson</Link>}
              <Button variant="outline" className="h-11 justify-self-start" disabled={dismiss.isPending}
                onClick={() => dismiss.mutate(banner.id)}>Dismiss message</Button>
              {dismiss.isError && dismiss.variables === banner.id && <ErrorMessage>{dismiss.error.message}</ErrorMessage>}
            </section></Card>
          ))}
          <Card asChild className="grid gap-4 bg-primary p-5 text-primary-foreground"><section>
            <h2 className="flex items-center gap-2 text-lg"><Route className="size-5" />Next step</h2>
            <p>{home.data.next_step.detail}</p>
            <Button asChild variant="secondary" className="justify-between text-left">
              <Link to={home.data.next_step.target}>{home.data.next_step.title}<ArrowRight /></Link>
            </Button>
          </section></Card>
          <Card className="gap-4 p-5">
            <Tracks tracks={home.data.tracks} />
          <p className="border-t pt-3"><strong className="text-lg">{home.data.lessons_left}</strong> {home.data.lessons_left === 1 ? 'lesson' : 'lessons'} left</p>
          </Card>
          <section className="grid gap-2" aria-labelledby="next-lesson">
            <h2 id="next-lesson" className="font-semibold">Next lesson</h2>
            {home.data.next_lesson
              ? <LessonCard lesson={home.data.next_lesson} />
              : <Empty className="border p-6"><EmptyDescription>You have no upcoming lessons.</EmptyDescription></Empty>}
          </section>
        </>
      )}
    </div>
  )
}
