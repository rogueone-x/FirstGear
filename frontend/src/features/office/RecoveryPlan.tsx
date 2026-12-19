import { useRef, useState, type ReactNode } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { Link, useParams } from 'react-router'
import { BackLink, TaskLink } from '@/app/navigation'
import { kindText, statusText } from '@/features/learner/LessonDetails'
import { fetchPlan, lessonPath, planKey, usePlan, type Plan, type PlanItem } from '@/features/office/queries'
import { api, ApiError, unwrap } from '@/shared/api/client'
import type { components } from '@/shared/api/schema'
import { clockTime, count, dayAndTime, isoDay } from '@/shared/format'
import { useMedia } from '@/shared/useMedia'
import { Button } from '@/shared/ui/button'
import { CallLink, Loaded, Notice, Outcome, PageHeader, Refusal, Section, useChange } from '@/shared/ui/page'

type Option = components['schemas']['Option']
type Call = components['schemas']['Call']
type Outcomes = components['schemas']['OutcomeEnum']

/** The time, with its day if that isn't the lesson's own. */
const when = (value: string, lessonStart: string) =>
  isoDay(value) === isoDay(lessonStart) ? clockTime(value) : dayAndTime(value)

const fixOf = (item: PlanItem) => item.chosen === null ? null : item.options[item.chosen]
const seen = (item: PlanItem) => JSON.stringify([item.is_open, fixOf(item), item.lesson.starts_at, item.lesson.vehicle.id, item.lesson.instructor.id])

/** Whose row isn't what Office reviewed. */
function changedSince(reviewed: Plan, current: Plan) {
  const before = new Map(reviewed.items.map((item) => [item.id, seen(item)]))
  return current.items.filter((item) => before.get(item.id) !== seen(item))
}

/** The plan as reviewed, except for rows that have yet to be looked at. */
const notYetReviewed = (plan: Plan, before: Plan, rows: string[]): Plan => ({
  ...plan, review_revision: '',
  items: plan.items.map((item) => rows.includes(item.id) ? before.items.find(({ id }) => id === item.id) ?? item : item),
})

// Calls

const callText = (call: Call) => `${call.outcome === 'reached' ? 'Reached' : 'No answer'} at ${dayAndTime(call.at)}, by ${call.by}`

/** Someone to call, and what came of it. Opening the phone records nothing. */
function Contact({ planId, name, phone, subject, call, primary, children }: {
  planId: string
  name: string
  phone: string
  subject: { message_id: number } | { waiting_item_id: number }
  call: Call | null
  primary?: boolean
  children: ReactNode
}) {
  const client = useQueryClient()
  const record = useChange((outcome: Outcomes) => unwrap(api.POST('/api/recovery-plans/{plan_id}/contact-outcomes', {
    params: { path: { plan_id: planId } }, body: { ...subject, outcome },
  })), { onSuccess: (plan) => client.setQueryData(planKey(planId), plan) })
  return (
    <div className="grid gap-2">
      {children}
      <div className="flex flex-wrap items-center gap-2">
        <CallLink name={name} phone={phone} primary={primary} />
        <div role="group" aria-label={`After calling ${name}`} className="flex flex-wrap items-center gap-2">
          <span className="text-[.8125rem]">After calling:</span>
          <Button variant="outline" disabled={record.isPending} onClick={() => record.mutate('reached')}>Reached</Button>
          <Button variant="outline" disabled={record.isPending} onClick={() => record.mutate('no_answer')}>No answer</Button>
        </div>
      </div>
      {call && <p role="status" className="text-[.8125rem]">{callText(call)}{call.outcome === 'no_answer' && '. Still to be reached.'}</p>}
      <Refusal error={record.error} />
    </div>
  )
}

const emailText = {
  pending: 'Email not confirmed yet', sent: 'Email sent', failed: 'Email could not be sent', skipped: 'No email address',
}

function Outreach({ plan }: { plan: Plan }) {
  const [all, setAll] = useState(false)
  const owed = plan.contacts.filter((row) => row.needs_call)
  const others = plan.contacts.filter((row) => !row.needs_call)
  if (plan.contacts.length === 0) return null
  return (
    <Section id="contact" title={owed.length > 0 ? `Contact needed (${owed.length})` : 'Learners told'}>
      {owed.length > 0 && <ul className="grid gap-4">
        {(all ? owed : owed.slice(0, 1)).map((row) => <li key={row.message_id}>
          <Contact planId={plan.id} name={row.learner.name} phone={row.phone} call={row.call}
            subject={{ message_id: Number(row.message_id) }}>
            <p><b>{row.learner.name}</b> · {emailText[row.email_status]} · Office to call. In-app notice created {dayAndTime(row.posted_at)}.</p>
          </Contact>
        </li>)}
      </ul>}
      {!all && owed.length > 1 && <Button variant="outline" className="justify-self-start" onClick={() => setAll(true)}>Show {owed.length - 1} more</Button>}
      {others.length > 0 && <details open={owed.length === 0}>
        <summary className="min-h-9 cursor-pointer py-1.5">{count(others.length, 'learner')} with no call needed</summary>
        <ul className="grid gap-1 pl-4">
          {others.map((row) => <li key={row.message_id}>
            {row.learner.name} · In-app notice created · {emailText[row.email_status]}{row.call && ` · ${callText(row.call)}`}
          </li>)}
        </ul>
        <p className="pt-1 pl-4 text-[.8125rem] text-muted-foreground">None of these show that the message has been read.</p>
      </details>}
    </Section>
  )
}

// One affected lesson

function Change({ label, from, to }: { label: string; from: string; to: string }) {
  return from === to ? <span className="text-muted-foreground">Same {label}</span>
    : <span><s className="text-muted-foreground no-underline">{from}</s> <span aria-hidden>→</span><span className="sr-only"> becomes </span> <b>{to}</b></span>
}

function Proposal({ item, option }: { item: PlanItem; option: Option }) {
  const { lesson } = item
  return (
    <span className="flex flex-wrap gap-x-4 gap-y-0.5">
      <Change label="time" from={clockTime(lesson.starts_at)} to={when(option.starts_at, lesson.starts_at)} />
      <Change label="vehicle" from={lesson.vehicle.name} to={option.vehicle.name} />
      <Change label="instructor" from={lesson.instructor.name} to={option.instructor.name} />
    </span>
  )
}

function Affected({ item, plan, isOpen, toggle, choose, busy }: {
  item: PlanItem
  plan: Plan
  isOpen: boolean
  toggle: () => void
  choose: (option: number) => void
  busy: boolean
}) {
  const { lesson, options, chosen } = item
  const fix = fixOf(item)
  const name = lesson.learner.name
  const others = options.map((option, index) => ({ option, index })).filter(({ index }) => index !== chosen)
  const isTest = lesson.kind === 'test'
  const links = <span className="flex flex-wrap gap-x-4">
    <TaskLink back="the incident" id={`compare-${item.id}`} className="inline-flex min-h-9 items-center text-primary underline"
      to={`/office?view=schedule&incident=${plan.id}&date=${isoDay(lesson.starts_at)}&lesson=${lesson.id}`}>Compare schedule</TaskLink>
    <TaskLink back="the incident" id={`by-hand-${item.id}`} className="inline-flex min-h-9 items-center text-primary underline"
      to={lessonPath(lesson.id, isoDay(lesson.starts_at))}>Change by hand</TaskLink>
  </span>
  return (
    <li className="py-2.5">
      <div className="grid items-start gap-x-4 gap-y-1 md:grid-cols-[13rem_minmax(0,1fr)_auto]">
        <h3 id={`item-${item.id}`} tabIndex={-1}><span className="tabular-nums">{clockTime(lesson.starts_at)}</span> · {name}
          {lesson.kind !== 'course' && <span className="block font-normal">{kindText(lesson.kind)}</span>}</h3>
        <div className="grid gap-0.5">
          {fix ? <>
            <Proposal item={item} option={fix} />
            <span className="text-[.8125rem] text-muted-foreground">Suggested: {fix.reason}</span>
          </> : <span><b>Needs a decision.</b> {item.decision_reason}{isTest && ' The test must keep the RTO’s time.'}</span>}
        </div>
        {options.length > 0
          ? others.length > 0 && <Button variant={fix ? 'ghost' : 'outline'} aria-expanded={isOpen} aria-controls={`options-${item.id}`} onClick={toggle}>
            {fix ? 'Other options' : 'Review options'}<span className="sr-only"> for {name}</span>
          </Button>
          : links}
      </div>
      {isOpen && <div id={`options-${item.id}`} className="mt-2 grid gap-2 border-l-2 pl-3">
        <ul className="divide-y">
          {others.map(({ option, index }) => (
            <li key={`${option.starts_at} ${option.instructor.id} ${option.vehicle.id}`} className="flex flex-wrap items-center justify-between gap-x-4 gap-y-1 py-2">
              <span className="grid gap-0.5"><Proposal item={item} option={option} />
                <span className="text-[.8125rem] text-muted-foreground">{option.reason}</span></span>
              <Button variant="outline" disabled={busy} onClick={() => choose(index)}
                aria-label={`Use this option for ${name}: ${option.vehicle.name} with ${option.instructor.name}, ${when(option.starts_at, lesson.starts_at)}`}>
                Use this option
              </Button>
            </li>
          ))}
        </ul>
        {links}
      </div>}
    </li>
  )
}

function Resolved({ items }: { items: PlanItem[] }) {
  if (items.length === 0) return null
  return (
    <details>
      <summary className="min-h-9 cursor-pointer py-1.5">Resolved ({items.length})</summary>
      <ul className="grid gap-1.5 pl-4">{items.map(({ id, lesson, told }) => {
        const now = `${lesson.vehicle.name} with ${lesson.instructor.name}, ${dayAndTime(lesson.starts_at)}`
        return <li key={id}><b>{lesson.learner.name}</b> · {told ? `Moved to ${now}`
          : ['drafted', 'confirmed'].includes(lesson.status) ? `Settled outside this plan: ${now}`
          : statusText(lesson.status)}</li>
      })}</ul>
    </details>
  )
}

// The incident

function Incident({ plan }: { plan: Plan }) {
  const client = useQueryClient()
  const wide = useMedia('(min-width: 48rem)')
  // Office approves what it has looked at. Polling may bring something else in the meantime.
  const [reviewed, setReviewed] = useState(plan)
  const [openId, setOpenId] = useState<string | null>(null)
  const commit = useRef<HTMLButtonElement>(null)
  const reviewTitle = useRef<HTMLHeadingElement>(null)
  const { cause, items, waiting } = plan
  const body = { expected_review_revision: plan.review_revision }
  const path = { plan_id: plan.id }

  function refused(error: Error) {
    const current = error instanceof ApiError && error.code === 'REVIEW_CHANGED' ? error.options[0] : null
    if (current) client.setQueryData(planKey(plan.id), current)
  }
  const choose = useChange(({ item, chosen }: { item: PlanItem; chosen: number }) =>
    unwrap(api.PUT('/api/recovery-plans/{plan_id}/items/{item_id}', {
      params: { path: { ...path, item_id: item.id } }, body: { ...body, chosen },
    })), {
    onSuccess(changed, { item }) {
      client.setQueryData(planKey(plan.id), changed)
      const others = changedSince(plan, changed).map(({ id }) => id).filter((id) => id !== item.id)
      setReviewed(others.length > 0 ? notYetReviewed(changed, plan, others) : changed)
      setOpenId(null)
      document.getElementById(`item-${item.id}`)?.focus()
    },
    onError: refused,
  })
  const approve = useChange(async () => {
    const result = await unwrap(api.POST('/api/recovery-plans/{plan_id}/approve', { params: { path }, body }))
    return { result, after: await fetchPlan(plan.id).catch(() => null) }
  }, {
    onSuccess({ result, after }) {
      setOpenId(null)
      if (!after) return
      client.setQueryData(planKey(plan.id), after)
      setReviewed(result.stale.length > 0 ? notYetReviewed(after, plan, result.stale) : after)
    },
    onError: refused,
  })

  const open = plan.closed_at ? [] : items.filter((item) => item.is_open)
  const undecided = open.filter((item) => item.chosen === null)
  const ready = open.filter((item) => item.chosen !== null)
  const moved = items.filter((item) => item.told)
  const changed = plan.review_revision === reviewed.review_revision ? [] : changedSince(reviewed, plan)
  const mustReview = changed.length > 0
  const busy = choose.isPending || approve.isPending
  const unreachable = approve.error instanceof ApiError && approve.error.status === 0
  const people = new Set(ready.map((item) => item.lesson.learner.id)).size

  const approval = ready.length > 0 && <div className="grid justify-items-start gap-1">
    <Button ref={commit} disabled={busy || mustReview} onClick={() => approve.mutate()}>
      {approve.isPending ? 'Approving…' : `Approve ${count(ready.length, 'move')} and notify`}
    </Button>
    {mustReview && <p className="text-[.8125rem]">Review the updated plan first.</p>}
  </div>

  return (
    <div className="mx-auto grid max-w-5xl gap-5">
      <PageHeader back={<BackLink to="/office" label="Today" />} title={cause.title}
        context={<>{cause.vehicle ? `Reported ${dayAndTime(cause.starts_at)}` : `On leave from ${dayAndTime(cause.starts_at)}`}
          {' · '}{cause.vehicle
            ? cause.ends_at ? `${cause.vehicle.name} returned to service ${dayAndTime(cause.ends_at)}` : `${cause.vehicle.name} is out of service`
            : `until ${dayAndTime(cause.ends_at!)}`}</>}
        actions={items[0] && <Button asChild variant="outline"><TaskLink back="the incident" id="compare"
          to={`/office?view=schedule&incident=${plan.id}&date=${isoDay(items[0].lesson.starts_at)}${cause.instructor ? '&by=instructor' : ''}`}>Compare schedule</TaskLink></Button>} />

      {waiting && <Notice tone="urgent" aria-label="Learner waiting">
        <Contact primary planId={plan.id} name={waiting.learner.name} phone={waiting.phone} call={waiting.call}
          subject={{ waiting_item_id: Number(waiting.item_id) }}>
          <h2>{waiting.learner.name} is waiting · lesson due {clockTime(waiting.starts_at)}</h2>
        </Contact>
      </Notice>}

      {plan.contacts.some((row) => row.needs_call) && <Outreach plan={plan} />}

      {approve.isSuccess && <Outcome title={[
        `${count(approve.data.result.applied.length, 'lesson')} moved`,
        undecided.length > 0 && `${undecided.length} still ${undecided.length === 1 ? 'needs' : 'need'} a decision`,
      ].filter(Boolean).join(' · ')}>
        {approve.data.result.stale.length > 0 && <p>{count(approve.data.result.stale.length, 'lesson')} couldn’t move, because the place was taken. There are new options to review.</p>}
        {undecided[0] && <a className="justify-self-start underline" href={`#item-${undecided[0].id}`} onClick={(event) => {
          event.preventDefault(); document.getElementById(`item-${undecided[0].id}`)?.focus()
        }}>See {undecided[0].lesson.learner.name}</a>}
      </Outcome>}
      {approve.isError && <div className="grid gap-1"><Refusal error={approve.error} />
        {unreachable && <p>We don’t know whether that went through. Check what has moved below before trying again.</p>}</div>}

      <section aria-labelledby="review-title" className="grid gap-3">
        <div className="flex flex-wrap items-start justify-between gap-x-6 gap-y-3">
          <div className="grid max-w-2xl gap-1">
            <h2 id="review-title" ref={reviewTitle} tabIndex={-1}>
              Needs a decision {undecided.length} · Ready to approve {ready.length} · Moved {moved.length}
            </h2>
            <p>{items.length === 0 ? 'No lessons are affected.'
              : plan.closed_at ? `This plan closed ${dayAndTime(plan.closed_at)}. Nothing more can move from here.`
              : open.length === 0 ? 'Every affected lesson is settled.'
              : ready.length === 0 ? 'Nothing is ready to approve. Choose an option for each lesson below.'
              : `Approving applies ${count(ready.length, 'reviewed move')} for ${count(people, 'learner')}. FirstGear posts in-app notices and attempts email. ${
                undecided.length > 0 ? `${count(undecided.length, 'lesson')} will still need a decision.` : ''}`}</p>
          </div>
          {wide ? approval : ready.length > 3 && <a href="#approve" className="inline-flex min-h-11 items-center underline"
            onClick={(event) => { event.preventDefault(); commit.current?.focus() }}>Go to approval</a>}
        </div>
        {mustReview && <Notice tone="warning" role="status">
          <p><b>This plan changed after you reviewed it:</b> {changed.map((item) => item.lesson.learner.name).join(', ')}.</p>
          <Button variant="outline" className="justify-self-start" onClick={() => { setReviewed(plan); reviewTitle.current?.focus() }}>Review updated plan</Button>
        </Notice>}
        <Refusal error={choose.error} />
        {open.length > 0 && <ol className="divide-y border-y">
          {[...undecided, ...ready].map((item) => <Affected key={item.id} item={item} plan={plan} busy={busy}
            isOpen={openId === item.id} toggle={() => setOpenId(openId === item.id ? null : item.id)}
            choose={(chosen) => { approve.reset(); choose.mutate({ item, chosen }) }} />)}
        </ol>}
        {!wide && approval}
      </section>

      <Resolved items={items.filter((item) => !open.includes(item))} />
      {!plan.contacts.some((row) => row.needs_call) && <Outreach plan={plan} />}

      <p className="border-t pt-4">
        {cause.vehicle && <>Approving moves lessons only. <TaskLink back="the incident" id="service-status" className="text-primary underline"
          to={`/office/vehicles/${cause.vehicle.id}?task=service-status`}>Vehicle service status</TaskLink></>}
        {cause.instructor && <>If {cause.instructor.name} can teach after all, <TaskLink back="the incident" id="leave" className="text-primary underline"
          to={`/office/instructors/${cause.instructor.id}?task=leave&leave=${cause.leave_id ?? ''}`}>change the recorded leave</TaskLink>.</>}
      </p>
    </div>
  )
}

export function RecoveryPlan() {
  const { planId = '' } = useParams()
  const plan = usePlan(planId)
  if (!plan.data) {
    return <div className="mx-auto grid max-w-5xl gap-4">
      <PageHeader back={<BackLink to="/office" label="Today" />} title="Incident" />
      {plan.error instanceof ApiError && plan.error.status === 404
        ? <p>This record isn’t available. <Link className="underline" to="/office">Go to Today</Link></p>
        : <Loaded query={plan} what="the incident">{() => null}</Loaded>}
    </div>
  }
  return <Incident key={planId} plan={plan.data} />
}
