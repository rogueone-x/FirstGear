import { useEffect, useRef, useState } from 'react'
import { labels, weakest, type Rating } from '@/features/skillLevels'
import type { components } from '@/shared/api/schema'
import { Button } from '@/shared/ui/button'

type Props = {
  lesson: components['schemas']['InstructorLesson']
  pending: boolean
  error?: string
  cancel: () => void
  save: (body: components['schemas']['CompleteLesson']) => void
}

export function RateLesson({ lesson, pending, error, cancel, save }: Props) {
  const dialog = useRef<HTMLDialogElement>(null)
  const [selected, setSelected] = useState(() => weakest(lesson.skills).map(skill => skill.id))
  const [ratings, setRatings] = useState<Partial<Record<string, Rating>>>({})
  const [note, setNote] = useState('')
  const remaining = lesson.skills.filter(skill => !selected.includes(skill.id))
  const rows = selected.flatMap(skill_id => {
    const rating = ratings[skill_id]
    return rating ? [{ skill_id, rating }] : []
  })

  useEffect(() => {
    const modal = dialog.current!
    modal.showModal()
    return () => modal.close()
  }, [])

  return (
    <dialog ref={dialog} aria-labelledby="rating-title" onCancel={event => {
      event.preventDefault()
      if (!pending) cancel()
    }} className="m-auto w-[calc(100%-1rem)] max-w-md rounded-xl bg-background text-foreground backdrop:bg-black/50">
      <form className="flex max-h-[90dvh] flex-col" onSubmit={event => {
        event.preventDefault()
        if (!pending && rows.length === selected.length) save({ ratings: rows, note })
      }}>
        <h2 id="rating-title" className="border-b p-4 text-lg font-semibold">Complete lesson · {lesson.learner.name}</h2>
        <div className="space-y-3 overflow-y-auto p-4">
          <p className="text-sm">Rate the skills practised today. Remove any you skipped.</p>
          {selected.map(id => {
            const skill = lesson.skills.find(item => item.id === id)!
            return (
              <div key={id} role="group" aria-label={skill.name}>
                <div className="flex items-center justify-between gap-2">
                  <strong>{skill.name}</strong>
                  <button type="button" aria-label={`Remove ${skill.name}`} className="min-h-11 text-sm underline"
                    onClick={() => setSelected(selected.filter(item => item !== id))}>Remove</button>
                </div>
                <div className="grid grid-cols-3 gap-1">
                  {(Object.keys(labels) as Rating[]).map(level => (
                    <button type="button" key={level} aria-pressed={ratings[id] === level}
                      className="min-h-11 rounded-lg border px-1 text-sm aria-pressed:bg-primary aria-pressed:text-primary-foreground"
                      onClick={() => setRatings({ ...ratings, [id]: level })}>{labels[level]}</button>
                  ))}
                </div>
              </div>
            )
          })}
          {remaining.length > 0 && (
            <select aria-label="Add skill" value="" className="h-11 w-full rounded-lg border bg-background px-2"
              onChange={event => setSelected([...selected, event.target.value])}>
              <option value="" disabled>Add skill</option>
              {remaining.map(skill => <option key={skill.id} value={skill.id}>{skill.name}</option>)}
            </select>
          )}
          <label className="grid gap-1 text-sm">Note for learner and instructors (optional)
            <textarea rows={2} maxLength={10000} value={note} onChange={event => setNote(event.target.value)}
              className="rounded-lg border p-2 text-base" />
          </label>
        </div>
        <div className="border-t p-3">
          {error && <p role="alert" className="mb-2">{error}</p>}
          <div className="flex gap-2">
            <Button type="button" variant="outline" className="min-h-11" disabled={pending} onClick={cancel}>Cancel</Button>
            <Button type="submit" className="min-h-11 flex-1" disabled={pending || rows.length !== selected.length}>
              {pending ? 'Saving…' : selected.length ? 'Save and complete' : 'Complete without ratings'}
            </Button>
          </div>
        </div>
      </form>
    </dialog>
  )
}
