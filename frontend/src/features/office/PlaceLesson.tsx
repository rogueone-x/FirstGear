import { Loading } from '@/shared/ui/feedback'
import { Label } from '@/shared/ui/label'
import { Checkbox } from '@/shared/ui/checkbox'
import { RadioGroup, RadioGroupItem } from '@/shared/ui/radio-group'
import { useQuery } from '@tanstack/react-query'
import { useId, useState } from 'react'
import { Link, useParams } from 'react-router'
import { BackLink, TaskLink, UnsavedChanges } from '@/app/navigation'
import { lessonTime } from '@/features/learner/lessonTime'
import { Reason } from '@/features/office/ChangeLesson'
import { ApiError, api, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { dayAndTime, noon, shortDay } from '@/shared/format'
import { Button } from '@/shared/ui/button'
import { CallLink, Facts, Notice, Outcome, PageHeader, Refusal, useChange } from '@/shared/ui/page'

type Option = components['schemas']['PlacingOption']
type Overridable = components['schemas']['OverridableNeedEnum']

const key = (option: Option) => `${option.starts_at}/${option.instructor.id}/${option.vehicle.id}`
// Refusals that asking again won't change.
const FINAL = ['ALREADY_EXISTS', 'DRAFT_LAPSED', 'NO_LESSONS_LEFT', 'NOT_FOUND']
const back = <BackLink to="/office" label="Today" />

/** Where a lesson that drafting couldn't place could go instead. Office picks one and agrees it by phone. */
export function PlaceLesson() {
  const { unplacedId: id = '' } = useParams()
  const formId = useId()
  const [selected, select] = useState<string | null>(null)
  const [agreedTo, setAgreedTo] = useState<string | null>(null)
  const [reason, setReason] = useState('')
  const [placed, setPlaced] = useState<{ time: string; status: string; learner: { id: string; name: string }; phone: string } | null>(null)
  const lesson = useQuery({
    queryKey: ['unplaced-lesson', id],
    queryFn: () => unwrap(api.GET('/api/unplaced-lessons/{unplaced_id}', {
      params: { path: { unplaced_id: id } },
    })),
  })
  const place = useChange((option: Option) => unwrap(api.POST('/api/unplaced-lessons/{unplaced_id}/place', {
    params: { path: { unplaced_id: id } },
    body: {
      instructor_id: option.instructor.id, vehicle_id: option.vehicle.id, starts_at: option.starts_at,
      reason, override: option.breaks.map((broken) => broken.need as Overridable),
    },
  })), {
    onSuccess(result, option) {
      setPlaced({
        time: `${lessonTime(option.starts_at, option.ends_at)} with ${option.instructor.name} in ${option.vehicle.name}`,
        status: result.status, learner: lesson.data!.learner, phone: lesson.data!.phone,
      })
    },
  })

  if (placed) {
    return <div className="mx-auto grid max-w-3xl gap-4">
      <PageHeader back={back} title={`${placed.learner.name}’s lesson`} />
      <Outcome title={placed.status === 'confirmed' ? 'Lesson confirmed' : 'Lesson held in the draft'}>
        <p>{placed.time}.{placed.status !== 'confirmed' && ` It is confirmed once ${placed.learner.name} accepts the draft.`}</p>
        <p>FirstGear didn’t send a notice for this placement. Office to call.</p>
      </Outcome>
      <div className="flex flex-wrap gap-2"><CallLink name={placed.learner.name} phone={placed.phone} primary />
        <Button asChild variant="outline"><Link to={`/office/learners/${placed.learner.id}/schedule`}>See {placed.learner.name}’s schedule</Link></Button></div>
    </div>
  }
  if (lesson.data === undefined || lesson.isError) {
    const isFinal = lesson.error instanceof ApiError && FINAL.includes(lesson.error.code)
    return <div className="mx-auto grid max-w-3xl gap-4">
      <PageHeader back={back} title="Place a lesson" />
      {lesson.isPending ? <Loading>Finding the closest options…</Loading> : <>
        <Refusal error={lesson.error} />
        <div className="flex flex-wrap gap-2">
          {!isFinal && <Button variant="outline" onClick={() => void lesson.refetch()}>Try again</Button>}
          {lesson.data && <Button asChild variant="outline"><Link to={`/office/learners/${lesson.data.learner.id}/schedule`}>See {lesson.data.learner.name}’s schedule</Link></Button>}
        </div>
      </>}
    </div>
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
    <div className="mx-auto grid max-w-3xl gap-4">
    <PageHeader back={back} title={`Place ${learner.name}’s lesson`}
      context={`Planned for around ${shortDay(noon(idealDay))}`} actions={<CallLink name={learner.name} phone={phone} />} />
    <Facts facts={[
      ['Place it by', dayAndTime(lesson.data.deadline)],
      ['Draft', lesson.data.draft_state === 'held' ? 'Held, and waiting for the learner to accept' : 'Accepted. This lesson is confirmed as soon as it is placed'],
    ]} />
    <UnsavedChanges when={reason.trim() !== ''} />
    <form className="grid gap-3" onSubmit={(event) => {
      event.preventDefault()
      if (current && canPlace) place.mutate(current)
    }}>
      {options.length > 0 && !canChooseAny && (
        <p role="status">
          None of the closest slots can be chosen. Put right what stops them, then come back to place this lesson.
        </p>
      )}
      {canChooseAny && <p>{hasFreeSlot ? 'A time that meets everything has come free.' : `Nothing meets everything, so ${learner.name} has to agree to an exception.`}</p>}
      {options.length === 0 && (
        <p role="status">
          No times are left in the days searched for this lesson. Once {learner.name}’s draft has been accepted or has
          lapsed, draft the rest of the course again from{' '}
          <TaskLink back="this lesson" id="to-schedule" className="text-primary underline" to={`/office/learners/${learner.id}/schedule`}>their schedule</TaskLink>.
        </p>
      )}
      {options.length > 0 && <fieldset disabled={place.isPending} className="grid gap-2">
        <legend className="mb-1 text-sm font-medium">Closest times</legend>
        <RadioGroup name={`${formId}-slot`} aria-label="Closest times"
          disabled={place.isPending} value={current ? key(current) : ''}
          onValueChange={value => { select(value); setAgreedTo(null); place.reset() }}>
          {options.map((option) => (
            <Label key={key(option)} className="flex min-h-11 items-start gap-3 rounded-lg border p-3 font-normal has-[[data-state=checked]]:border-primary has-[[data-state=checked]]:bg-muted has-[:disabled]:opacity-60">
              <RadioGroupItem value={key(option)} disabled={!option.can_choose} />
              <span>
                <span className="block font-medium">{lessonTime(option.starts_at, option.ends_at)}</span>
                {option.instructor.name} · {option.vehicle.name}
                {option.breaks.length === 0
                  ? <span className="block text-muted-foreground">Meets everything</span>
                  : (
                      <ul className="list-disc pl-5 text-muted-foreground">
                        {option.breaks.map((broken) => (
                          <li key={broken.need}>
                            {broken.text}{!broken.can_override && ' Office can’t override this.'}
                          </li>
                        ))}
                      </ul>
                    )}
                {!option.can_choose && <b className="block">Unavailable</b>}
              </span>
            </Label>
          ))}
        </RadioGroup>
      </fieldset>}
      {current && needsAgreement && (
        <Notice tone="warning">
          <p className="font-semibold">Agree this exception with {learner.name} first</p>
          <ul className="list-disc pl-5">{current.breaks.map((broken) => <li key={broken.need}>{broken.text}</li>)}</ul>
          <Label className="flex min-h-11 items-center gap-3">
            <Checkbox checked={agreed} disabled={place.isPending}
              onCheckedChange={(checked) => setAgreedTo(checked === true ? agreement : null)} />
            {learner.name} has agreed to this
          </Label>
        </Notice>
      )}
      {current && <Reason label="Why is the school placing this lesson here?" value={reason} onChange={setReason}
        disabled={place.isPending} />}
      <Refusal error={place.error} />
      {options.length > 0 && <Button type="submit" className="justify-self-start" disabled={!canPlace}>
        {place.isPending ? 'Placing…' : 'Place lesson'}
      </Button>}
    </form></div>
  )
}
