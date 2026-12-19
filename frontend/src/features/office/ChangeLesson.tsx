import { ErrorMessage, Loading } from '@/shared/ui/feedback'
import { Label } from '@/shared/ui/label'
import { NativeSelect } from '@/shared/ui/native-select'
import { Checkbox } from '@/shared/ui/checkbox'
import { RadioGroup, RadioGroupItem } from '@/shared/ui/radio-group'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useId, useState, type ReactNode } from 'react'
import { optionKey } from '@/features/learner/lessonOptions'
import { lessonTime } from '@/features/learner/lessonTime'
import { api, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { Button } from '@/shared/ui/button'
import { Input } from '@/shared/ui/input'

type Lesson = components['schemas']['DayLesson']
type Option = components['schemas']['MoveOption']
type Need = components['schemas']['OverridableNeedEnum']

const BATCH = 8
const timeFormat = new Intl.DateTimeFormat('en-IN', {
  timeZone: 'Asia/Kolkata', hour: 'numeric', minute: '2-digit', hour12: true,
})
const dayFormat = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Kolkata' }) // YYYY-MM-DD
const brokenNeed: Record<Need, string> = {
  LEARNER_AVAILABLE: 'It’s at a time they said they can’t do.',
  WOMAN_INSTRUCTOR: 'They said they must have a woman instructor.',
  ONE_A_DAY: 'They already have a lesson or driving test that day.',
}

/** A change by hand, after which everything that shows lessons is loaded again. */
function useLessonChange<T>(
  change: (input: T) => Promise<{ call_phone?: string }>,
  onDone: (input: T, phone?: string) => void,
) {
  const client = useQueryClient()
  return useMutation({
    mutationFn: change,
    onSuccess: (result, input) => onDone(input, result.call_phone),
    // After a refusal too, because then something has changed since it was loaded.
    onSettled: () => Promise.all(
      [['office-day'], ['attention'], ['recovery-plan'], ['office-move-slots'], ['instructors'], ['vehicles'], ['vehicle']]
        .map((queryKey) => client.invalidateQueries({ queryKey })),
    ),
  })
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

function MoveByHand({ lesson, now, onMoved, onClose }: {
  lesson: Lesson
  now: string
  onClose: () => void
  onMoved: (option: Option, phone?: string) => void
}) {
  const id = useId()
  const today = dayFormat.format(new Date(now))
  const isTest = lesson.kind === 'test'
  const [day, setDay] = useState(dayFormat.format(new Date(lesson.starts_at)))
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
  const move = useLessonChange((option: Option) => unwrap(api.POST('/api/lessons/{lesson_id}/move', {
    params,
    body: {
      instructor_id: option.instructor.id, vehicle_id: option.vehicle.id, starts_at: option.starts_at,
      reason, override: option.breaks,
    },
  })), onMoved)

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
      <h3 className="font-semibold">Move lesson</h3>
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
                  {times.map((value) => <option key={value} value={value}>{timeFormat.format(new Date(value))}</option>)}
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
      {move.isError && <ErrorMessage>{move.error.message}</ErrorMessage>}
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

function CancelByHand({ lesson, onCancelled, onClose }: {
  lesson: Lesson
  onCancelled: (phone?: string) => void
  onClose: () => void
}) {
  const [reason, setReason] = useState('')
  const cancel = useLessonChange((why: string) => unwrap(api.POST('/api/lessons/{lesson_id}/cancel', {
    params: { path: { lesson_id: lesson.id } }, body: { reason: why },
  })), (_, phone) => onCancelled(phone))
  return (
    <form className="grid gap-3" onSubmit={(event) => {
      event.preventDefault()
      if (reason.trim() && !cancel.isPending) cancel.mutate(reason)
    }}>
      <h3 className="font-semibold">Cancel lesson</h3>
      <p>This won’t use up one of {lesson.learner.name}’s lessons.
        {lesson.kind === 'test' && ' It doesn’t cancel the driving test with the RTO.'}</p>
      <Reason value={reason} onChange={setReason} disabled={cancel.isPending} />
      {cancel.isError && <ErrorMessage>{cancel.error.message}</ErrorMessage>}
      <div className="flex flex-wrap gap-2">
        <Button type="submit" variant="destructive" className="h-11" disabled={!reason.trim() || cancel.isPending}>
          {cancel.isPending ? 'Cancelling…' : 'Cancel this lesson'}
        </Button>
        <LeaveAsItIs disabled={cancel.isPending} onClose={onClose} />
      </div>
    </form>
  )
}

/** Lets Office move or cancel the lesson selected on the day board. */
export function ChangeLesson({ lesson, now, onChanged }: {
  lesson: Lesson
  now: string
  onChanged: (notice: ReactNode) => void
}) {
  const [doing, setDoing] = useState<'move' | 'cancel' | null>(null)
  const { name } = lesson.learner
  if (!['drafted', 'confirmed'].includes(lesson.status) || new Date(lesson.starts_at) <= new Date(now)) return null
  const onClose = () => setDoing(null)
  const tell = (what: string, phone?: string) => onChanged(<>
    {name}’s {lesson.kind === 'test' ? 'test reservation' : 'lesson'} is {what}.{' '}
    {phone ? <>
      Couldn’t reach {name} by email.{' '}
      <Button asChild variant="outline" className="h-11"><a href={`tel:${phone}`}>Call {name}</a></Button>
    </> : 'Email sent.'}
  </>)
  return (
    <div className="mt-3 border-t pt-3">
      {doing === 'move' && <MoveByHand lesson={lesson} now={now} onClose={onClose} onMoved={(option, phone) => tell(
        `now ${lessonTime(option.starts_at, option.ends_at)} with ${option.instructor.name} in ${option.vehicle.name}`,
        phone,
      )} />}
      {doing === 'cancel' && <CancelByHand lesson={lesson} onClose={onClose} onCancelled={phone => tell('cancelled', phone)} />}
      {doing === null && (
        <div className="flex flex-wrap gap-2">
          <Button variant="outline" className="h-11" onClick={() => setDoing('move')}>Move lesson</Button>
          <Button variant="outline" className="h-11" onClick={() => setDoing('cancel')}>Cancel lesson</Button>
        </div>
      )}
    </div>
  )
}
