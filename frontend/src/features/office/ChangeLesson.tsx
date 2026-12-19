import { ErrorMessage, Loading } from '@/shared/ui/feedback'
import { Label } from '@/shared/ui/label'
import { NativeSelect } from '@/shared/ui/native-select'
import { Checkbox } from '@/shared/ui/checkbox'
import { RadioGroup, RadioGroupItem } from '@/shared/ui/radio-group'
import { useQuery } from '@tanstack/react-query'
import { useId, useState } from 'react'
import { UnsavedChanges } from '@/app/navigation'
import { optionKey } from '@/features/learner/lessonOptions'
import { lessonTime } from '@/features/learner/lessonTime'
import { api, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { Button } from '@/shared/ui/button'
import { Input } from '@/shared/ui/input'
import { Refusal, useChange } from '@/shared/ui/page'
import { clockTime, isoDay } from '@/shared/format'

type Lesson = components['schemas']['DayLesson']
type Option = components['schemas']['MoveOption']
type Need = components['schemas']['OverridableNeedEnum']

const BATCH = 8
const brokenNeed: Record<Need, string> = {
  LEARNER_AVAILABLE: 'It’s at a time they said they can’t do.',
  WOMAN_INSTRUCTOR: 'They said they must have a woman instructor.',
  ONE_A_DAY: 'They already have a lesson or driving test that day.',
}

/** Why the school is making a change by hand, which every such change needs. */
export function Reason({ label = 'Why is the school changing this lesson?', value, onChange, disabled }: {
  label?: string
  value: string
  onChange: (value: string) => void
  disabled: boolean
}) {
  const id = useId()
  return (
    <div className="grid max-w-xl gap-1">
      <Label htmlFor={id} className="text-sm font-medium">{label}</Label>
      <Input id={id} className="h-11" required maxLength={500} value={value} disabled={disabled}
        aria-describedby={`${id}-help`} onChange={(event) => onChange(event.target.value)} />
      <p id={`${id}-help`} className="text-sm text-muted-foreground">Kept in the school’s records. The learner doesn’t see it.</p>
    </div>
  )
}

export function MoveByHand({ lesson, now, onMoved, onClose }: {
  lesson: Lesson
  now: string
  onClose: () => void
  onMoved: (option: Option, phone?: string) => void
}) {
  const id = useId()
  const today = isoDay(now)
  const isTest = lesson.kind === 'test'
  const [day, setDay] = useState(isoDay(lesson.starts_at))
  const [time, setTime] = useState('')
  const [limit, setLimit] = useState(BATCH)
  const [selected, select] = useState<string | null>(null)
  const [agreedTo, setAgreedTo] = useState<string | null>(null)
  const [reason, setReason] = useState('')
  const params = { path: { lesson_id: lesson.id } }
  const slots = useQuery({
    queryKey: ['office-move-slots', lesson.id, day],
    queryFn: ({ signal }) => unwrap(api.GET('/api/lessons/{lesson_id}/move', {
      params: { ...params, query: { day } }, signal,
    })),
    enabled: day >= today,
  })
  const move = useChange((option: Option) => unwrap(api.POST('/api/lessons/{lesson_id}/move', {
    params,
    body: {
      instructor_id: option.instructor.id, vehicle_id: option.vehicle.id, starts_at: option.starts_at,
      reason, override: option.breaks,
    },
  })), { onSuccess: (result, option) => onMoved(option, result.call_phone) })

  function choose(key: string | null) {
    select(key)
    setAgreedTo(null)
    move.reset()
  }

  const all = day >= today ? slots.data?.options ?? [] : []
  const times = [...new Set(all.map((option) => option.starts_at))].sort()
  const options = all.filter((option) => !time || option.starts_at === time)
  const current = options.find((option) => optionKey(option) === selected)
  const needsAgreement = current !== undefined && current.breaks.length > 0
  // Loading the slots again can add a Need to the same one, and the learner hasn't agreed to that.
  const agreement = current ? `${optionKey(current)} ${current.breaks.join()}` : ''
  const agreed = agreedTo === agreement
  const canSubmit = current && reason.trim() && (!needsAgreement || agreed) && !move.isPending && !slots.isFetching

  return (
    <form className="grid gap-3" onSubmit={(event) => {
      event.preventDefault()
      if (canSubmit) move.mutate(current)
    }}>
      <UnsavedChanges when={reason.trim() !== '' && !move.isSuccess} />
      <h2>Move lesson</h2>
      {isTest
        ? <p>The RTO sets the time of a driving test, so only its vehicle or instructor can change.</p>
        : (
            <div className="flex flex-wrap gap-3">
              <div className="grid gap-1">
                <Label htmlFor={`${id}-day`} className="text-sm font-medium">Day</Label>
                <Input id={`${id}-day`} type="date" className="h-11 w-44" required min={today} value={day}
                  disabled={move.isPending}
                  onChange={(event) => { setDay(event.target.value); setTime(''); setLimit(BATCH); choose(null) }} />
              </div>
              <div className="grid gap-1">
                <Label htmlFor={`${id}-time`} className="text-sm font-medium">Time</Label>
                <NativeSelect id={`${id}-time`} value={time}
                  disabled={move.isPending}
                  onChange={(event) => { setTime(event.target.value); setLimit(BATCH); choose(null) }}>
                  <option value="">Any, best first</option>
                  {times.map((value) => <option key={value} value={value}>{clockTime(value)}</option>)}
                </NativeSelect>
              </div>
            </div>
          )}
      {day < today && <ErrorMessage>Choose today or a later date.</ErrorMessage>}
      {day >= today && slots.isPending && <Loading>Finding slots…</Loading>}
      {slots.isError && (
        <div role="alert">
          <p>{slots.error.message}</p>
          <Button type="button" variant="outline" className="h-11" onClick={() => void slots.refetch()}>Try again</Button>
        </div>
      )}
      {slots.isSuccess && day >= today && options.length === 0 && (
        <p role="status">{isTest ? 'No other vehicle or instructor can make that time.' : 'No slots on this day. Try another.'}</p>
      )}
      {options.length > 0 && (
        <fieldset disabled={move.isPending} className="grid gap-2">
          <legend className="mb-2 text-sm font-medium">Choose a slot</legend>
          <div>
            <RadioGroup className="sm:grid-cols-2" name={`${id}-slot`} aria-label="Choose a slot"
              disabled={move.isPending} value={current ? optionKey(current) : ''}
              onValueChange={choose}>
              {options.slice(0, limit).map((option) => (
                <Label key={optionKey(option)} className="flex min-h-11 items-center gap-3 rounded-lg border p-3 font-normal has-[[data-state=checked]]:border-primary has-[[data-state=checked]]:bg-muted has-[:disabled]:opacity-60">
                  <RadioGroupItem value={optionKey(option)} />
                  <span>
                    <span className="block font-medium">{lessonTime(option.starts_at, option.ends_at)}</span>
                    {option.instructor.name} · {option.vehicle.name}
                    <span className="block text-muted-foreground">
                      {option.breaks.length > 0 ? `Needs ${lesson.learner.name}’s agreement` : option.reason}
                    </span>
                  </span>
                </Label>
              ))}
            </RadioGroup>
          </div>
          {limit < options.length && (
            <Button type="button" variant="outline" className="h-11 w-fit" onClick={() => setLimit(limit + BATCH)}>
              Show more slots
            </Button>
          )}
        </fieldset>
      )}
      {needsAgreement && (
        <div role="alert" className="grid gap-1 rounded-lg border border-destructive p-3">
          <p className="font-semibold">Agree this with {lesson.learner.name} first</p>
          <ul className="list-disc pl-5">
            {current.breaks.map((need) => <li key={need}>{brokenNeed[need]}</li>)}
          </ul>
          <Label className="flex min-h-11 items-center gap-3">
            <Checkbox checked={agreed} disabled={move.isPending}
              onCheckedChange={(checked) => setAgreedTo(checked === true ? agreement : null)} />
            {lesson.learner.name} has agreed to this
          </Label>
        </div>
      )}
      <Reason value={reason} onChange={setReason} disabled={move.isPending} />
      <Refusal error={move.error} />
      <div className="flex flex-wrap gap-2">
        <Button type="submit" className="h-11" disabled={!canSubmit}>
          {move.isPending ? 'Moving…' : 'Move lesson'}
        </Button>
        <LeaveAsItIs disabled={move.isPending} onClose={onClose} />
      </div>
    </form>
  )
}

function LeaveAsItIs({ disabled, onClose }: { disabled: boolean; onClose: () => void }) {
  return (
    <Button type="button" variant="outline" className="h-11" disabled={disabled} onClick={onClose}>
      Leave it as it is
    </Button>
  )
}

export function CancelByHand({ lesson, onCancelled, onClose }: {
  lesson: Lesson
  onCancelled: (phone?: string) => void
  onClose: () => void
}) {
  const [reason, setReason] = useState('')
  const cancel = useChange((why: string) => unwrap(api.POST('/api/lessons/{lesson_id}/cancel', {
    params: { path: { lesson_id: lesson.id } }, body: { reason: why },
  })), { onSuccess: (result) => onCancelled(result.call_phone) })
  return (
    <form className="grid gap-3" onSubmit={(event) => {
      event.preventDefault()
      if (reason.trim() && !cancel.isPending) cancel.mutate(reason)
    }}>
      <UnsavedChanges when={reason.trim() !== '' && !cancel.isSuccess} />
      <h2>Cancel {lesson.kind === 'test' ? 'the car reservation' : 'lesson'}</h2>
      <p>This won’t use up one of {lesson.learner.name}’s lessons.
        {lesson.kind === 'test' && ' The RTO appointment stays as it is, and will need a car.'}</p>
      <Reason value={reason} onChange={setReason} disabled={cancel.isPending} />
      <Refusal error={cancel.error} />
      <div className="flex flex-wrap gap-2">
        <Button type="submit" variant="destructive" className="h-11" disabled={!reason.trim() || cancel.isPending}>
          {cancel.isPending ? 'Cancelling…' : lesson.kind === 'test' ? 'Cancel car reservation' : 'Cancel lesson'}
        </Button>
        <LeaveAsItIs disabled={cancel.isPending} onClose={onClose} />
      </div>
    </form>
  )
}
