import { Card } from '@/shared/ui/card'
import { ErrorMessage, Loading } from '@/shared/ui/feedback'
import { Label } from '@/shared/ui/label'
import { RadioGroup, RadioGroupItem } from '@/shared/ui/radio-group'
import { useMutation, useQuery } from '@tanstack/react-query'
import { useId, useState } from 'react'
import { lessonOptionsSchema, optionKey, type LessonOption } from '@/features/learner/lessonOptions'
import { lessonTime } from '@/features/learner/lessonTime'
import { api, ApiError, unwrap } from '@/shared/api/client'
import { Button } from '@/shared/ui/button'

const BATCH = 8

export function MoveLesson({ lessonId, onMoved, onClose }: {
  lessonId: string
  onMoved: () => Promise<void>
  onClose: () => void
}) {
  const choicesId = useId()
  const params = { path: { lesson_id: lessonId } }
  const [selected, select] = useState<string | null>(null)
  const [showOthers, setShowOthers] = useState(false)
  const [limit, setLimit] = useState(BATCH)
  const [alternatives, setAlternatives] = useState<LessonOption[] | null>(null)
  const slots = useQuery({
    queryKey: ['move-slots', lessonId],
    queryFn: ({ signal }) => unwrap(api.GET('/api/lessons/{lesson_id}/move', { params, signal })),
    enabled: alternatives === null,
    retry: (count, error) => !(error instanceof ApiError && error.status >= 400 && error.status < 500) && count < 2,
  })
  const move = useMutation({
    mutationFn: (option: LessonOption) => unwrap(api.POST('/api/lessons/{lesson_id}/move', {
      params,
      body: { instructor_id: option.instructor.id, vehicle_id: option.vehicle.id, starts_at: option.starts_at },
    })),
    onSuccess: onMoved,
    onError(error) {
      if (error instanceof ApiError && error.code === 'SLOT_TAKEN') {
        const parsed = lessonOptionsSchema.safeParse(error.options)
        setAlternatives(parsed.success ? parsed.data : [])
        select(null)
      }
    },
  })

  const closed = [slots.error, move.error].some((error) => error instanceof ApiError && (
    error.code === 'PAST_CUTOFF' || error.status === 422
  ))
  const options = alternatives ?? slots.data?.options ?? []
  const current = selected === null
    ? (alternatives === null ? options[0] : undefined)
    : options.find((option) => optionKey(option) === selected)
  const visible = alternatives !== null || showOthers ? options.slice(0, limit) : current ? [current] : []
  const canSubmit = current && !closed && !move.isPending && !slots.isFetching && !slots.isError

  return (
    <Card asChild className="grid min-w-0 gap-3 p-4 sm:p-5"><form onSubmit={(event) => {
      event.preventDefault()
      if (canSubmit) move.mutate(current)
    }}>
      <h3 className="font-semibold">Move lesson</h3>
      {alternatives === null && slots.isPending && <Loading>Finding free times…</Loading>}
      {slots.isError && <ErrorMessage>{slots.error.message}</ErrorMessage>}
      {move.isError && <ErrorMessage>{move.error.message}</ErrorMessage>}
      {slots.isError && !closed && (
        <Button type="button" variant="outline" className="h-11" onClick={() => void slots.refetch()}>Try again</Button>
      )}
      {!closed && !slots.isError && (slots.isSuccess || alternatives !== null) && (
        options.length === 0 ? <p>No other free times found. Your lesson hasn’t moved.</p> : (
          <>
            <fieldset id={choicesId} disabled={move.isPending} className="grid min-w-0 gap-2">
              <legend id={`${choicesId}-label`} className="mb-2 text-sm font-medium">
                {alternatives !== null ? 'Closest available times' : showOthers ? 'Free times, best first' : current === options[0] ? 'Suggested time' : 'Selected time'}
              </legend>
              <RadioGroup name={choicesId} aria-labelledby={`${choicesId}-label`}
                disabled={move.isPending} value={current ? optionKey(current) : ''}
                onValueChange={select}>
                {visible.map((option) => (
                  <Label key={optionKey(option)} className="flex min-h-11 items-center gap-3 rounded-lg border p-3 font-normal has-[[data-state=checked]]:border-primary has-[[data-state=checked]]:bg-muted has-[:disabled]:opacity-60">
                    <RadioGroupItem value={optionKey(option)} />
                    <span className="min-w-0 wrap-anywhere">
                      <span className="block font-medium">{lessonTime(option.starts_at, option.ends_at)}</span>
                      {option.instructor.name} · {option.vehicle.name}
                      <span className="block text-muted-foreground">{option.reason}</span>
                    </span>
                  </Label>
                ))}
              </RadioGroup>
            </fieldset>
            {alternatives === null && options.length > 1 && (
              <Button type="button" variant="outline" className="h-11" aria-expanded={showOthers}
                aria-controls={choicesId} onClick={() => setShowOthers(!showOthers)}>
                {showOthers ? 'Hide other free times' : 'See other free times'}
              </Button>
            )}
            {showOthers && limit < options.length && (
              <Button type="button" variant="outline" className="h-11" onClick={() => setLimit(limit + BATCH)}>
                Show more times
              </Button>
            )}
            <Button type="submit" className="h-11" disabled={!canSubmit}>
              {move.isPending ? 'Moving…' : 'Confirm move'}
            </Button>
          </>
        )
      )}
      <Button type="button" variant="outline" className="h-11" disabled={move.isPending} onClick={onClose}>
        Keep current lesson
      </Button>
    </form></Card>
  )
}
