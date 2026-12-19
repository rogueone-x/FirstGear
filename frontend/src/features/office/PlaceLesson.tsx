import { Card } from '@/shared/ui/card'
import { ErrorMessage, Loading } from '@/shared/ui/feedback'
import { Label } from '@/shared/ui/label'
import { Checkbox } from '@/shared/ui/checkbox'
import { RadioGroup, RadioGroupItem } from '@/shared/ui/radio-group'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useId, useState } from 'react'
import { Link, useParams } from 'react-router'
import { lessonTime } from '@/features/learner/lessonTime'
import { Reason } from '@/features/office/ChangeLesson'
import { ApiError, api, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { Button } from '@/shared/ui/button'

type Option = components['schemas']['PlacingOption']
type Overridable = components['schemas']['OverridableNeedEnum']

const key = (option: Option) => `${option.starts_at}/${option.instructor.id}/${option.vehicle.id}`
// Refusals that asking again won't change.
const FINAL = ['ALREADY_EXISTS', 'DRAFT_LAPSED', 'NO_LESSONS_LEFT', 'NOT_FOUND']
const dayFormat = new Intl.DateTimeFormat('en-IN', {
  timeZone: 'Asia/Kolkata', weekday: 'short', day: 'numeric', month: 'short',
})

function BackToToday() {
  return <Button asChild variant="outline" className="h-11"><Link to="/office">Back to Today</Link></Button>
}

/**
 * Where a lesson that drafting couldn't place could go instead. Office picks one, agrees with the
 * learner any Need it breaks, and places it. It opens on its own, or inside Office Today.
 */
export function PlaceLesson({ unplacedId, onPlaced }: { unplacedId?: string, onPlaced?: (message: string) => void }) {
  const { unplacedId: routeId = '' } = useParams()
  const id = unplacedId ?? routeId
  const formId = useId()
  const client = useQueryClient()
  const [selected, select] = useState<string | null>(null)
  const [agreedTo, setAgreedTo] = useState<string | null>(null)
  const [reason, setReason] = useState('')
  const [placed, setPlaced] = useState('')
  const lesson = useQuery({
    queryKey: ['unplaced-lesson', id],
    queryFn: () => unwrap(api.GET('/api/unplaced-lessons/{unplaced_id}', {
      params: { path: { unplaced_id: id } },
    })),
  })
  const place = useMutation({
    mutationFn: (option: Option) => unwrap(api.POST('/api/unplaced-lessons/{unplaced_id}/place', {
      params: { path: { unplaced_id: id } },
      body: {
        instructor_id: option.instructor.id, vehicle_id: option.vehicle.id, starts_at: option.starts_at,
        reason, override: option.breaks.map((broken) => broken.need as Overridable),
      },
    })),
    onSuccess: (_, option) => {
      const name = lesson.data?.learner.name ?? 'The learner'
      const message = `${name}’s lesson is now ${lessonTime(option.starts_at, option.ends_at)} with `
        + `${option.instructor.name} in ${option.vehicle.name}. Learners aren’t messaged yet, so call ${name}.`
      setPlaced(message)
      onPlaced?.(message)
    },
    // After a refusal too, because then the options have changed. A placed lesson has none to fetch.
    onSettled: (_, error) => Promise.all([
      client.invalidateQueries({ queryKey: ['unplaced-lesson', id], refetchType: error ? 'active' : 'none' }),
      client.invalidateQueries({ queryKey: ['attention'] }),
      client.invalidateQueries({ queryKey: ['office-day'] }),
    ]),
  })

  // Office Today shows the message itself, as this form goes with its item.
  if (placed) {
    return onPlaced ? null : <div className="grid justify-items-start gap-2"><p role="status">{placed}</p><BackToToday /></div>
  }
  if (lesson.isPending) return <Loading>Finding the closest options…</Loading>
  if (lesson.isError) {
    const isFinal = lesson.error instanceof ApiError && FINAL.includes(lesson.error.code)
    return (
      <div className="grid justify-items-start gap-2">
        <ErrorMessage>{lesson.error.message}</ErrorMessage>
        {!isFinal && <Button variant="outline" className="h-11" onClick={() => void lesson.refetch()}>Try again</Button>}
        {!unplacedId && <BackToToday />}
      </div>
    )
  }

  const { learner, phone, options, ideal_day: idealDay } = lesson.data
  const current = options.find((option) => key(option) === selected)
  const canChooseAny = options.some((option) => option.can_choose)
  const hasFreeSlot = options.some((option) => option.breaks.length === 0)
  const needsAgreement = current !== undefined && current.breaks.length > 0
  // Loading the options again can add a Need to the same slot, and the learner hasn't agreed to that.
  const agreement = current ? `${key(current)} ${current.breaks.map((broken) => broken.need).join()}` : ''
  const agreed = agreedTo === agreement
  const canPlace = current?.can_choose && reason.trim() && (!needsAgreement || agreed)
    && !place.isPending && !lesson.isFetching

  return (
    <Card asChild className="grid max-w-3xl gap-3 p-4 sm:p-5"><form onSubmit={(event) => {
      event.preventDefault()
      if (current && canPlace) place.mutate(current)
    }}>
      <h3 className="font-semibold">
        {learner.name}’s lesson around {dayFormat.format(new Date(`${idealDay}T12:00:00+05:30`))}
      </h3>
      {options.length > 0 && !canChooseAny && (
        <p role="status">
          None of the closest slots can be chosen. Put right what stops them, then come back to place this lesson.
        </p>
      )}
      {canChooseAny && <p>
        {hasFreeSlot ? 'A slot that meets every Need has come free.' : 'Nothing meets every Need.'} Call{' '}
        <a className="text-primary underline" href={`tel:${phone}`}>{learner.name} on {phone}</a>{' '}
        to agree {hasFreeSlot ? 'it' : 'one of the closest slots'}.
      </p>}
      {options.length === 0 && (
        <p role="status">
          No slots are left in the days searched for this lesson. Once {learner.name}’s draft has been accepted or has
          lapsed, draft the course again from <Link className="text-primary underline" to="/office/learners">Learners</Link>.
        </p>
      )}
      <fieldset disabled={place.isPending} className="grid gap-2">
        <legend className="mb-1 text-sm font-medium">Closest slots</legend>
        <RadioGroup name={`${formId}-slot`} aria-label="Closest slots"
          disabled={place.isPending} value={current ? key(current) : ''}
          onValueChange={value => { select(value); setAgreedTo(null); place.reset() }}>
          {options.map((option) => (
            <Label key={key(option)} className="flex min-h-11 items-start gap-3 rounded-lg border p-3 font-normal has-[[data-state=checked]]:border-primary has-[[data-state=checked]]:bg-muted has-[:disabled]:opacity-60">
              <RadioGroupItem value={key(option)} disabled={!option.can_choose} />
              <span>
                <span className="block font-medium">{lessonTime(option.starts_at, option.ends_at)}</span>
                {option.instructor.name} · {option.vehicle.name}
                {option.breaks.length === 0
                  ? <span className="block text-muted-foreground">Meets every Need</span>
                  : (
                      <ul className="list-disc pl-5 text-muted-foreground">
                        {option.breaks.map((broken) => (
                          <li key={broken.need}>
                            {broken.text}{!broken.can_override && ' Office can’t override this.'}
                          </li>
                        ))}
                      </ul>
                    )}
                {!option.can_choose && <b className="block">Can’t be chosen</b>}
              </span>
            </Label>
          ))}
        </RadioGroup>
      </fieldset>
      {needsAgreement && (
        <div role="alert" className="grid gap-1 rounded-lg border border-destructive p-3">
          <p className="font-semibold">Agree this with {learner.name} first</p>
          <Label className="flex min-h-11 items-center gap-3">
            <Checkbox checked={agreed} disabled={place.isPending}
              onCheckedChange={(checked) => setAgreedTo(checked === true ? agreement : null)} />
            {learner.name} has agreed to this
          </Label>
        </div>
      )}
      <Reason label="Why is the school placing this lesson?" value={reason} onChange={setReason}
        disabled={place.isPending} />
      {place.isError && <ErrorMessage>{place.error.message}</ErrorMessage>}
      <div className="flex flex-wrap gap-2">
        <Button type="submit" className="h-11" disabled={!canPlace}>
          {place.isPending ? 'Placing…' : 'Place lesson'}
        </Button>
        {!unplacedId && <BackToToday />}
      </div>
    </form></Card>
  )
}
