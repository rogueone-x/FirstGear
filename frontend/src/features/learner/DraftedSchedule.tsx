import { Card } from '@/shared/ui/card'
import { ErrorMessage } from '@/shared/ui/feedback'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useId, useState } from 'react'
import { ArrowDown } from 'lucide-react'
import type { useDraft } from '@/features/learner/courseDraft'
import { LessonCard } from '@/features/learner/LessonCard'
import { MoveLesson } from '@/features/learner/MoveLesson'
import { api, ApiError, unwrap } from '@/shared/api/client'
import { Button } from '@/shared/ui/button'

const expiryFormat = new Intl.DateTimeFormat('en-IN', {
  timeZone: 'Asia/Kolkata', dateStyle: 'medium', timeStyle: 'short',
})

export function DraftedSchedule({ learnerId, draft }: { learnerId: string; draft: ReturnType<typeof useDraft> }) {
  const client = useQueryClient()
  const confirmationId = useId()
  const [editing, setEditing] = useState<string | null>(null)
  const [notice, setNotice] = useState('')

  async function refresh() {
    await Promise.all([
      client.invalidateQueries({ queryKey: ['course-draft', learnerId] }),
      client.invalidateQueries({ queryKey: ['learner-home'] }),
      client.invalidateQueries({ queryKey: ['learner-schedule', learnerId] }),
      client.invalidateQueries({ queryKey: ['course-slots', learnerId] }),
      client.invalidateQueries({ queryKey: ['move-slots'], refetchType: 'none' }),
    ])
  }

  const accept = useMutation({
    mutationFn: (id: string) => unwrap(api.POST('/api/learners/{learner_id}/draft/accept', {
      params: { path: { learner_id: learnerId } }, body: { draft_id: id },
    })),
    async onSuccess() {
      setNotice('Your drafted lessons are confirmed.')
      await refresh()
    },
    async onError(error) {
      if (error instanceof ApiError && error.code === 'DRAFT_LAPSED') await refresh()
    },
  })

  if (draft.isPending) return <p role="status">Checking for a drafted schedule…</p>
  if (draft.isError) return (
    <div className="grid gap-2">
      <ErrorMessage>{draft.error.message}</ErrorMessage>
      <Button variant="outline" className="h-11" onClick={() => void draft.refetch()}>Retry draft</Button>
    </div>
  )

  const { id, status, expires_at: expiresAt, lessons, still_to_schedule: remaining } = draft.data
  const isEditing = lessons.some((lesson) => lesson.id === editing && lesson.can_move)
  if (status === 'none' || (status === 'accepted' && !remaining && !notice)) return null
  const canAccept = status === 'ready' && id && lessons.length > 0

  return (
    <Card asChild className="grid gap-3 p-4 sm:p-5"><section id="draft-schedule" aria-labelledby="draft-title">
      <h2 id="draft-title" className="font-semibold">Drafted schedule</h2>
      {notice && <p role="status">{notice}</p>}
      {accept.isError && <ErrorMessage>{accept.error.message}</ErrorMessage>}
      {status === 'lapsed' && <p>This draft has lapsed. Ask Office to draft your course again.</p>}
      {status === 'ready' && expiresAt && (
        <p>Accept before <time dateTime={expiresAt}>{expiryFormat.format(new Date(expiresAt))} IST</time>.</p>
      )}
      {!!remaining && <p>{remaining} {remaining === 1 ? 'lesson is' : 'lessons are'} still unscheduled.</p>}
      {canAccept && lessons.length > 4 && (
        <Button asChild variant="outline" className="justify-self-start">
          <a href={`#${confirmationId}`}><ArrowDown />Go to schedule confirmation</a>
        </Button>
      )}
      {lessons.map((lesson) => (
        <div key={lesson.id} id={status === 'ready' ? `lesson-${lesson.id}` : undefined} tabIndex={-1} className="grid gap-2">
          <LessonCard lesson={lesson} />
          {lesson.can_move && editing === lesson.id ? (
            <MoveLesson lessonId={lesson.id}
              onClose={() => setEditing(null)} onMoved={async () => {
                await refresh()
                setEditing(null)
                setNotice('Draft lesson changed.')
              }} />
          ) : lesson.can_move && (
            <Button variant="outline" className="h-11" disabled={accept.isPending || isEditing}
              onClick={() => { accept.reset(); setNotice(''); setEditing(lesson.id) }}>
              Change time
            </Button>
          )}
        </div>
      ))}
      {canAccept && (
        <Button id={confirmationId} className="h-11 scroll-mt-(--content-scroll-offset)"
          disabled={accept.isPending || isEditing} onClick={() => accept.mutate(id)}>
          {accept.isPending ? 'Confirming…' : `Accept all ${lessons.length}`}
        </Button>
      )}
    </section></Card>
  )
}
