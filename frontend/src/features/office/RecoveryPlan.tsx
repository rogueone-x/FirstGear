import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useParams } from 'react-router'
import { api, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { Button } from '@/shared/ui/button'

type Item = components['schemas']['RecoveryItem']
type Option = components['schemas']['Option']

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

function AffectedLesson({ item }: { item: Item }) {
  const { lesson, options, chosen } = item
  const fix = chosen === null ? null : options[chosen]
  const others = options.filter((_, index) => index !== chosen)
  return (
    <li className="space-y-2 rounded-lg border bg-card p-4">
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
          <ul className="list-disc pl-5">
            {others.map((option) => (
              <li key={`${option.starts_at} ${option.instructor.id} ${option.vehicle.id}`}>
                <Fix option={option} lesson={lesson} />
              </li>
            ))}
          </ul>
        </div>
      )}
    </li>
  )
}

/** A plain list for now. Ticket 07 adds choosing and approving, and ticket 10 the finished screen. */
export function RecoveryPlan() {
  const { planId = '' } = useParams()
  const queryClient = useQueryClient()
  const plan = useQuery({
    queryKey: ['recovery-plan', planId],
    queryFn: () => unwrap(api.GET('/api/recovery-plans/{plan_id}', {
      params: { path: { plan_id: planId } },
    })),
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

  if (plan.isPending) return <p role="status">Loading the Recovery Plan…</p>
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

  const { cause, closed_at, items, waiting } = plan.data
  return (
    <section className="max-w-3xl space-y-4" aria-labelledby="plan-title">
      <Link className="text-primary underline" to="/office">Back to Today</Link>
      <h1 id="plan-title" className="text-2xl font-semibold">Recovery Plan: {cause.title}</h1>
      {closed_at
        ? <p role="status">This plan is closed.</p>
        : <p>Nothing has moved and nobody has been told yet.</p>}
      {waiting && (
        <p className="rounded-lg border p-4">
          <b>{waiting.learner.name} is waiting now.</b>{' '}
          <a className="text-primary underline" href={`tel:${waiting.phone}`}>Call {waiting.phone}</a>
        </p>
      )}
      {items.length === 0 && <p>No lessons are affected.</p>}
      <ol className="space-y-3">
        {items.map((item) => <AffectedLesson key={item.id} item={item} />)}
      </ol>
      {!closed_at && (
        <div className="space-y-2">
          <Button variant="outline" className="h-11" disabled={returnVehicle.isPending}
            onClick={() => returnVehicle.mutate(cause.vehicle.id)}>
            Return {cause.vehicle.name} to service
          </Button>
          <p className="text-sm text-muted-foreground">
            Use this once it is fixed. Lessons that haven’t moved go ahead in it, and this plan closes.
          </p>
          {returnVehicle.isError && <p role="alert">{returnVehicle.error.message}</p>}
        </div>
      )}
    </section>
  )
}
