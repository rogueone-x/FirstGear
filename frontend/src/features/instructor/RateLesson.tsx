import { Dialog, DialogContent, DialogTitle, DialogDescription } from '@/shared/ui/dialog'
import { ErrorMessage } from '@/shared/ui/feedback'
import { Label } from '@/shared/ui/label'
import { Textarea } from '@/shared/ui/textarea'
import { NativeSelect } from '@/shared/ui/native-select'
import { useState } from 'react'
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
  const [selected, setSelected] = useState(() => weakest(lesson.skills).map(skill => skill.id))
  const [ratings, setRatings] = useState<Partial<Record<string, Rating>>>({})
  const [note, setNote] = useState('')
  const remaining = lesson.skills.filter(skill => !selected.includes(skill.id))
  const rows = selected.flatMap(skill_id => {
    const rating = ratings[skill_id]
    return rating ? [{ skill_id, rating }] : []
  })

  return (
    <Dialog open onOpenChange={open => { if (!open && !pending) cancel() }}>
      <DialogContent className="p-0" showCloseButton={false} onInteractOutside={event => event.preventDefault()}>
      <form className="flex max-h-[90dvh] flex-col" onSubmit={event => {
        event.preventDefault()
        if (!pending && rows.length === selected.length) save({ ratings: rows, note })
      }}>
        <DialogTitle className="border-b p-4 text-lg font-semibold">Complete lesson · {lesson.learner.name}</DialogTitle>
        <div className="space-y-3 overflow-y-auto p-4">
          <DialogDescription>Rate the skills practised today. Remove any you skipped.</DialogDescription>
          {selected.map(id => {
            const skill = lesson.skills.find(item => item.id === id)!
            return (
              <div key={id} role="group" aria-label={skill.name}>
                <div className="flex items-center justify-between gap-2">
                  <strong>{skill.name}</strong>
                  <Button type="button" aria-label={`Remove ${skill.name}`} variant="ghost" className="min-h-11"
                    onClick={() => setSelected(selected.filter(item => item !== id))}>Remove</Button>
                </div>
                <div className="grid grid-cols-3 gap-1">
                  {(Object.keys(labels) as Rating[]).map(level => (
                    <Button type="button" key={level} aria-pressed={ratings[id] === level}
                      variant={ratings[id] === level ? "default" : "outline"} className="min-h-11 px-1 text-xs"
                      onClick={() => setRatings({ ...ratings, [id]: level })}>{labels[level]}</Button>
                  ))}
                </div>
              </div>
            )
          })}
          {remaining.length > 0 && (
            <NativeSelect aria-label="Add skill" value=""
              onChange={event => setSelected([...selected, event.target.value])}>
              <option value="" disabled>Add skill</option>
              {remaining.map(skill => <option key={skill.id} value={skill.id}>{skill.name}</option>)}
            </NativeSelect>
          )}
          <Label className="gap-2">Note for learner and instructors (optional)
            <Textarea rows={2} maxLength={10000} value={note} onChange={event => setNote(event.target.value)} />
          </Label>
        </div>
        <div className="border-t p-3">
          {error && <ErrorMessage className="mb-2">{error}</ErrorMessage>}
          <div className="flex gap-2">
            <Button type="button" variant="outline" className="min-h-11" disabled={pending} onClick={cancel}>Cancel</Button>
            <Button type="submit" className="min-h-11 flex-1" disabled={pending || rows.length !== selected.length}>
              {pending ? 'Saving…' : selected.length ? 'Save and complete' : 'Complete without ratings'}
            </Button>
          </div>
        </div>
      </form>
      </DialogContent>
    </Dialog>
  )
}
