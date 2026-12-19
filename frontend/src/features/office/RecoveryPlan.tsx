import { Card } from '@/shared/ui/card'
import { ErrorMessage, Loading } from '@/shared/ui/feedback'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link, useParams } from 'react-router'
import { api, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { Button } from '@/shared/ui/button'

type Item = components['schemas']['RecoveryItem']
type Option = components['schemas']['Option']
type Approval = components['schemas']['Approval']

const zone = 'Asia/Kolkata'
const timeFormat = new Intl.DateTimeFormat('en-IN', {
  timeZone: zone, hour: 'numeric', minute: '2-digit', hour12: true,
})
const dayFormat = new Intl.DateTimeFormat('en-IN', {
  timeZone: zone, weekday: 'short', day: 'numeric', month: 'short',
})

/** The time, with its day if that isn't the lesson's own. */
function when(value: string, lessonStart: string) {
  const [day, time] = [dayFormat, timeFormat].map((format) => format.format(new Date(value)))
  return day === dayFormat.format(new Date(lessonStart)) ? time : `${day}, ${time}`
}

function Fix({ option, lesson }: { option: Option; lesson: Item['lesson'] }) {
  return (
    <>
      {option.vehicle.name} with {option.instructor.name}, {when(option.starts_at, lesson.starts_at)}
      <span className="text-muted-foreground"> · {option.reason}</span>
    </>
  )
}

const lessons = (count: number) => (count === 1 ? '1 lesson' : `${count} lessons`)

/** Whose chosen fix became another one, besides the lesson Office was choosing for. */
function alsoChanged(before: Item[], after: Item[], chosenFor: string) {
  const fix = (item?: Item) => JSON.stringify(item && item.chosen !== null ? item.options[item.chosen] : null)
  return after
    .filter((item) => item.id !== chosenFor && fix(item) !== fix(before.find(({ id }) => id === item.id)))
    .map((item) => item.lesson.learner.name)
}

function outcome({ applied, stale, undecided }: Approval) {
  const left = stale.length + undecided.length
  return [
    `${lessons(applied.length)} moved.`,
    stale.length > 0 && `${lessons(stale.length)} could no longer have the chosen fix, so there are new options.`,
    left > 0 && `${lessons(left)} still ${left === 1 ? 'needs' : 'need'} you.`,
  ].filter(Boolean).join(' ')
}

function AffectedLesson({ item, onChoose, disabled }: {
  item: Item
  onChoose?: (option: number) => void // Left out when the plan is closed
  disabled: boolean
}) {
  const { lesson, options, chosen } = item
  if (!item.is_open) {
    return (
      <Card asChild className="grid gap-3 p-4 sm:p-5"><li>
        <h2 className="font-semibold">{lesson.learner.name}</h2>
        {item.told
          ? (
              <p>
                <b>✓ Moved:</b> {lesson.vehicle.name} with {lesson.instructor.name},{' '}
                {dayFormat.format(new Date(lesson.starts_at))}, {timeFormat.format(new Date(lesson.starts_at))}
              </p>
            )
          : ['drafted', 'confirmed'].includes(lesson.status)
            ? (
                <p>
                  Nothing to fix: moved outside this plan to {lesson.vehicle.name} with {lesson.instructor.name},{' '}
                  {dayFormat.format(new Date(lesson.starts_at))}, {timeFormat.format(new Date(lesson.starts_at))}.
                </p>
              )
            : <p>Nothing to fix: this lesson is {lesson.status.replaceAll('_', ' ')}.</p>}
      </li></Card>
    )
  }
  const fix = chosen === null ? null : options[chosen]
  const others = options.map((option, index) => ({ option, index })).filter(({ index }) => index !== chosen)
  return (
    <Card asChild className="grid gap-3 p-4 sm:p-5"><li>
      <h2 className="font-semibold">
        {timeFormat.format(new Date(lesson.starts_at))} · {lesson.learner.name}
        {lesson.kind === 'test' && ' · Driving test'}
      </h2>
      <p className="text-sm text-muted-foreground">
        Now: {lesson.vehicle.name} with {lesson.instructor.name}
      </p>
      {fix
        ? <p><b>Proposed:</b> <Fix option={fix} lesson={lesson} /></p>
        : <p><b>Needs your decision.</b> {item.decision_reason}</p>}
      {others.length > 0 && (
        <div className="text-sm">
          <p>{fix ? 'Alternatives' : 'Options'}</p>
          <ul className="space-y-2 pt-1">
            {others.map(({ option, index }) => (
              <li key={`${option.starts_at} ${option.instructor.id} ${option.vehicle.id}`}
                className="flex items-center gap-3">
                {onChoose && (
                  <Button variant="outline" className="h-11" disabled={disabled}
                    aria-label={`Choose ${option.vehicle.name} with ${option.instructor.name}, ${when(option.starts_at, lesson.starts_at)} for ${lesson.learner.name}`}
                    onClick={() => onChoose(index)}>
                    Choose
                  </Button>
                )}
                <span><Fix option={option} lesson={lesson} /></span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </li></Card>
  )
}

/** The same plan can be opened on its own or docked beneath the Day. */
export function RecoveryPlan({ dockedPlanId }: { dockedPlanId?: string }) {
  const { planId: routePlanId = '' } = useParams()
  const planId = dockedPlanId ?? routePlanId
  const queryClient = useQueryClient()
  const plan = useQuery({
    queryKey: ['recovery-plan', planId],
    queryFn: () => unwrap(api.GET('/api/recovery-plans/{plan_id}', {
      params: { path: { plan_id: planId } },
    })),
    refetchInterval: 5_000,
  })
  const [affected, setAffected] = useState<string[]>([])
  const choose = useMutation({
    mutationFn: ({ itemId, chosen }: { itemId: string; chosen: number }) =>
      unwrap(api.PUT('/api/recovery-plans/{plan_id}/items/{item_id}', {
        params: { path: { plan_id: planId, item_id: itemId } }, body: { chosen },
      })),
    onMutate: () => ({ before: plan.data?.items ?? [] }),
    onSuccess: async (changed, { itemId }, { before }) => {
      setAffected(alsoChanged(before, changed.items, itemId))
      queryClient.setQueryData(['recovery-plan', planId], changed)
      await queryClient.invalidateQueries({ queryKey: ['attention'] })
    },
    // The plan may have changed since it was loaded.
    onError: () => queryClient.invalidateQueries({ queryKey: ['recovery-plan', planId] }),
  })
  const approve = useMutation({
    mutationFn: () => unwrap(api.POST('/api/recovery-plans/{plan_id}/approve', {
      params: { path: { plan_id: planId } },
    })),
    onMutate: () => choose.reset(),
    onSettled: () => Promise.all(
      [['recovery-plan', planId], ['attention'], ['office-day'], ['vehicles'], ['vehicle'], ['instructors']]
        .map((queryKey) => queryClient.invalidateQueries({ queryKey })),
    ),
  })
  const returnVehicle = useMutation({
    mutationFn: (vehicleId: string) => unwrap(api.POST('/api/vehicles/{vehicle_id}/return', {
      params: { path: { vehicle_id: vehicleId } },
    })),
    onSuccess: () => Promise.all([
      queryClient.invalidateQueries({ queryKey: ['recovery-plan', planId] }),
      queryClient.invalidateQueries({ queryKey: ['attention'] }),
      queryClient.invalidateQueries({ queryKey: ['office-day'] }),
    ]),
  })

  if (plan.isPending) return <Loading>Loading the Recovery Plan…</Loading>
  if (plan.isError) {
    return (
      <div role="alert">
        <p>Could not load the Recovery Plan. {plan.error.message}</p>
        <Button variant="outline" className="mt-2 h-11" onClick={() => void plan.refetch()}>
          Try again
        </Button>
      </div>
    )
  }

  const { cause, closed_at, items, unreached, waiting } = plan.data
  const { vehicle, instructor } = cause
  const ready = items.filter((item) => item.is_open && item.chosen !== null).length
  const busy = choose.isPending || approve.isPending || returnVehicle.isPending
  return (
    <section className="max-w-3xl space-y-4" aria-labelledby="plan-title">
      {!dockedPlanId && <Link className="text-primary underline" to="/office">Back to Today</Link>}
      <h1 id="plan-title">Recovery Plan: {cause.title}</h1>
      {closed_at
        ? <p role="status">This plan is closed.</p>
        : <p>Lessons move only when you approve. Learners get an email and a Home message when their lesson moves.</p>}
      {unreached.length > 0 && (
        <Card asChild className="grid gap-3 p-4 sm:p-5"><section aria-label="Learners to call">
          <h2 className="font-semibold">Couldn’t reach these learners by email</h2>
          <ul className="space-y-2">
            {unreached.map(({ learner, phone }) => (
              <li key={learner.id} className="flex flex-wrap items-center gap-2">
                <span>{learner.name}</span>
                <Button asChild variant="outline" className="h-11"><a href={`tel:${phone}`} aria-label={`Call ${learner.name}`}>Call {phone}</a></Button>
              </li>
            ))}
          </ul>
        </section></Card>
      )}
      {waiting && (
        <p className="rounded-lg border p-4">
          <b>{waiting.learner.name} is waiting now.</b>{' '}
          <a className="inline-block min-h-11 rounded border px-4 py-2 text-primary underline"
            href={`tel:${waiting.phone}`}>Call {waiting.phone}</a>
        </p>
      )}
      {items.length === 0 && <p>No lessons are affected.</p>}
      <ol className="space-y-3">
        {items.map((item) => (
          <AffectedLesson key={item.id} item={item} disabled={busy}
            onChoose={closed_at ? undefined : (chosen) => {
              approve.reset()
              choose.mutate({ itemId: item.id, chosen })
            }} />
        ))}
      </ol>
      {choose.isSuccess && affected.length > 0 && (
        <p role="status">That choice also changed the fix for {affected.join(', ')}. Check before approving.</p>
      )}
      {choose.isError && <ErrorMessage>{choose.error.message}</ErrorMessage>}
      {approve.isError && <ErrorMessage>{approve.error.message}</ErrorMessage>}
      {approve.isSuccess && <p role="status">{outcome(approve.data)}</p>}
      {!closed_at && ready > 0 && (
        <Button className="h-11" disabled={busy} onClick={() => approve.mutate()}>
          Approve {ready} {ready === 1 ? 'fix' : 'fixes'}
        </Button>
      )}
      {!closed_at && vehicle && (
        <div className="space-y-2">
          <Button variant="outline" className="h-11" disabled={busy}
            onClick={() => returnVehicle.mutate(vehicle.id)}>
            Return {vehicle.name} to service
          </Button>
          <p className="text-sm text-muted-foreground">
            Use this once it is fixed. Lessons that haven’t moved go ahead in it, and this plan closes.
          </p>
          {returnVehicle.isError && <ErrorMessage>{returnVehicle.error.message}</ErrorMessage>}
        </div>
      )}
      {!closed_at && instructor && (
        <p className="text-sm text-muted-foreground">
          If {instructor.name} can teach after all, change the leave in{' '}
          <Link className="text-primary underline" to="/office/instructors">Instructors</Link>.
          Lessons that haven’t moved and no longer clash with it go ahead.
        </p>
      )}
    </section>
  )
}
