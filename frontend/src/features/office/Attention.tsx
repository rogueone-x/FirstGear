import { useEffect, useRef, useState } from 'react'
import { Link } from 'react-router'
import { oneOf, TaskLink, useQueryState } from '@/app/navigation'
import { useAttention, type AttentionItem } from '@/features/office/queries'
import { capital, clockTime, count, shortDay } from '@/shared/format'
import { Button } from '@/shared/ui/button'
import { Label } from '@/shared/ui/label'
import { NativeSelect } from '@/shared/ui/native-select'
import { Choices, Loaded, RowArrow, rowLink, Rows, Section, Tag } from '@/shared/ui/page'

const kindNames: Record<string, string> = {
  breakdown: 'Breakdown', 'breakdown-later': 'Later lessons after a breakdown', absence: 'Absence',
  'absence-later': 'Later lessons during leave', 'plan-contact': 'Calls to make',
  'unplaced-lesson': 'Unscheduled lesson', 'enquiry-follow-up': 'Enquiry follow-up',
  'repeat-enquiry': 'Got in touch again',
  'licence-expiry': 'Licence expiry', 'driving-test-open': 'Driving test to arrange', 'unpaid-balance': 'Payment',
  'vehicle-insurance': 'Vehicle insurance', 'vehicle-rc': 'Vehicle RC', 'vehicle-puc': 'Vehicle PUC',
  'vehicle-permit': 'Vehicle permit', 'vehicle-service': 'Vehicle service',
}
const kindName = (kind: string) => kindNames[kind] ?? capital(kind.replaceAll('-', ' '))

/** The task that resolves an item, from what the server says it is about and never from its text. */
export function destination({ context, action }: AttentionItem) {
  if (!context) return action.target
  const { subject, subject_id: id, task, date, leave_id, paper, test_id } = context
  const query = new URLSearchParams({ task })
  const add = (name: string, value: string | null) => { if (value) query.set(name, value) }
  switch (subject) {
    case 'recovery_plan': return `/office/recovery-plans/${id}${task === 'contact' ? '#contact' : ''}`
    case 'unplaced_lesson': return `/office/unplaced-lessons/${id}`
    case 'enquiry':
      if (task === 'repeat') return `/office/learners/enquiries/${id}`
      return `/office/learners/enquiries/${id}?${query}`
    case 'learner':
      if (task === 'repeat') return `/office/learners/${id}`
      add('test', test_id)
      return `/office/learners/${id}/${task === 'remind' ? 'bill' : 'tests'}?${query}`
    case 'instructor':
      add('date', date); add('leave', leave_id)
      return `/office/instructors/${id}?${query}`
    case 'vehicle':
      add('paper', paper); add('date', date)
      return `/office/vehicles/${id}?${query}`
  }
}

function due(value: string | null) {
  if (!value) return 'No deadline recorded'
  const time = clockTime(value)
  return time === '11:59 pm' ? `By ${shortDay(value)}` : `${shortDay(value)}, ${time}`
}

function Row({ item, back, preview }: { item: AttentionItem; back: string; preview: boolean }) {
  const { context } = item
  return (
    <TaskLink back={back} id={`attention-${item.key}`} to={destination(item)} className={rowLink}>
      <span className="grid min-w-0 gap-0.5">
        <span className="font-medium">{item.title}</span>
        {context?.waiting && <Tag tone="urgent">Learner waiting now</Tag>}
        {!preview && <span className="text-[.8125rem] text-muted-foreground">{item.detail}</span>}
        <span className="text-[.8125rem] leading-[1.125rem]">
          {due(item.due_at)} · {item.action.label}
          {context && context.contacts_needed > 0 && ` · ${count(context.contacts_needed, 'learner')} to call`}
        </span>
      </span>
      <RowArrow />
    </TaskLink>
  )
}

/** Rows that stay put while someone is using them, however often the list is loaded again. */
function Queue({ items, back, label, headingId, preview = false }: {
  items: AttentionItem[]
  back: string
  label: string
  headingId: string
  preview?: boolean
}) {
  const list = useRef<HTMLDivElement>(null)
  const focused = useRef<string | null>(null)
  const [order, setOrder] = useState<string[] | null>(null)
  const place = (key: string) => { const index = order?.indexOf(key) ?? -1; return index < 0 ? Infinity : index }
  const rows = order ? [...items].sort((a, b) => Math.sign(place(a.key) - place(b.key)) || 0) : items

  useEffect(() => {
    const key = focused.current
    if (!order || !key || items.some((item) => item.key === key)) return
    // It was resolved elsewhere while it had focus, so go on to what comes next.
    const next = order.slice(order.indexOf(key) + 1).find((other) => items.some((item) => item.key === other))
      ?? items.at(-1)?.key
    const target = next && list.current?.querySelector<HTMLElement>(`[id="attention-${CSS.escape(next)}"]`)
    ;(target || document.getElementById(headingId))?.focus()
  }, [headingId, items, order])

  return (
    <div ref={list}
      onFocus={(event) => {
        focused.current = (event.target as HTMLElement).id.replace('attention-', '')
        setOrder((current) => current ?? items.map((item) => item.key))
      }}
      onBlur={(event) => {
        if (event.currentTarget.contains(event.relatedTarget)) return
        focused.current = null
        setOrder(null)
      }}>
      <Rows label={label}>{rows.map((item) => <li key={item.key}><Row item={item} back={back} preview={preview} /></li>)}</Rows>
    </div>
  )
}

const titles = { now: 'Needs action now', soon: 'Due soon' } as const
const FIRST = 3

/** The most urgent of each group, as Today shows them. */
export function AttentionRail() {
  const attention = useAttention()
  return (
    <div className="grid min-w-0 content-start gap-4">
      <Loaded query={attention} what="what needs attention">{(items) => (['now', 'soon'] as const).map((urgency) => {
        const group = items.filter((item) => item.urgency === urgency)
        const id = `attention-${urgency}-title`
        return (
          <Section key={urgency} id={id} title={<>{titles[urgency]} ({group.length})</>}
            className="gap-1 rounded-lg border bg-card px-3 py-2"
            actions={group.length > 0 && <Button asChild variant="ghost" size="sm" className="max-md:min-h-11">
              <Link id={`all-${urgency}`} to={`/office?view=attention&urgency=${urgency}`}
                aria-label={`View all ${group.length} items: ${titles[urgency]}`}>View all</Link>
            </Button>}>
            {group.length === 0
              ? <p className="text-muted-foreground">{urgency === 'now' ? 'No urgent issues.' : 'Nothing due soon.'}</p>
              : <Queue items={group.slice(0, FIRST)} back="Today" label={titles[urgency]} headingId={id} preview />}
          </Section>
        )
      })}</Loaded>
    </div>
  )
}

/** Everything that needs Office, with filters. Counts are always of the whole queue. */
export function AttentionPage() {
  const attention = useAttention()
  const [params, update] = useQueryState()
  const urgency = oneOf(params.get('urgency'), ['now', 'soon', 'all'], 'all')
  return (
    <Loaded query={attention} what="what needs attention">{(items) => {
      const kinds = [...new Set(items.map((item) => item.kind))].sort()
      const kind = oneOf(params.get('kind'), kinds, '')
      const shown = items.filter((item) => (urgency === 'all' || item.urgency === urgency) && (!kind || item.kind === kind))
      const number = (value: string) => items.filter((item) => item.urgency === value).length
      const filtered = urgency !== 'all' || kind !== ''
      return <>
        <div className="flex flex-wrap items-end gap-3">
          <Choices label="Urgency" value={urgency} onChange={(value) => update({ urgency: value === 'all' ? null : value })}
            options={[['all', `All (${items.length})`], ['now', `Now (${number('now')})`], ['soon', `Due soon (${number('soon')})`]]} />
          <div className="grid gap-1">
            <Label htmlFor="attention-kind">Type</Label>
            <NativeSelect id="attention-kind" className="w-64" value={kind} onChange={(event) => update({ kind: event.target.value })}>
              <option value="">All types</option>
              {kinds.map((value) => <option key={value} value={value}>
                {kindName(value)} ({items.filter((item) => item.kind === value).length})</option>)}
            </NativeSelect>
          </div>
          {filtered && <Button variant="outline" onClick={() => update({ urgency: null, kind: null })}>Clear filters</Button>}
        </div>
        <Section id="attention-list-title" title={filtered ? `${shown.length} of ${items.length} shown` : count(items.length, 'item')}>
          {shown.length === 0
            ? <p className="text-muted-foreground">{items.length === 0 ? 'Nothing needs Office right now.' : 'Nothing matches these filters.'}</p>
            : <Queue items={shown} back="all attention" label="All attention" headingId="attention-list-title" />}
        </Section>
      </>
    }}</Loaded>
  )
}

export function UrgentCount() {
  const attention = useAttention()
  const urgent = attention.data?.filter((item) => item.urgency === 'now').length
  return <Link className="inline-flex min-h-9 items-center text-primary underline max-md:min-h-11" to="/office?view=attention&urgency=now">
    {urgent === undefined ? 'Attention not checked yet' : urgent === 0 ? 'No urgent issues' : `${urgent} need action now`}
  </Link>
}
