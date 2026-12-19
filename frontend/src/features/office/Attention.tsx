import { Card } from '@/shared/ui/card'
import { Badge } from '@/shared/ui/badge'
import { CircleCheck } from 'lucide-react'
import { ErrorMessage, Loading } from '@/shared/ui/feedback'
import { Button } from '@/shared/ui/button'
import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { Link } from 'react-router'
import { api, unwrap } from '@/shared/api/client'
import { PlaceLesson } from '@/features/office/PlaceLesson'
import { useToken } from '@/shared/session'

export function Attention({ onPlan }: { onPlan?: (id: string | null) => void }) {
  const token = useToken()
  const [selectedKey, setSelectedKey] = useState<string | null>(null)
  // Kept here, because a lesson that has been placed takes its item, and the form, away.
  const [placed, setPlaced] = useState('')
  const attention = useQuery({
    queryKey: ['attention', token],
    queryFn: () => unwrap(api.GET('/api/attention')),
    enabled: token !== null,
    refetchInterval: 4_000,
  })
  const items = attention.data ?? []
  const selected = items.find((item) => item.key === selectedKey)
    ?? items.find((item) => item.kind === 'breakdown')

  return (
    <section className="space-y-5" aria-labelledby="attention-title">
      <h2 id="attention-title" className="text-lg font-semibold">Needs attention</h2>
      {attention.isPending && <Loading>Loading attention items…</Loading>}
      {attention.isError && (
        <ErrorMessage>Could not load attention items. Please try again.</ErrorMessage>
      )}
      {attention.isSuccess && items.length === 0 && <p className="flex items-center gap-2 text-muted-foreground"><CircleCheck className="size-4" />Nothing needs fixing</p>}
      {items.length > 0 && (
        <div className="flex gap-3 overflow-x-auto pb-2" aria-label="Attention items">
          {items.map((item) => (
            <Button
              key={item.key}
              type="button"
              variant="outline"
               aria-pressed={selected?.key === item.key}
               onClick={() => {
                 setSelectedKey(item.key)
                 setPlaced('')
                 onPlan?.(item.kind === 'breakdown'
                   ? item.action.target.split('/').at(-1) ?? null : null)
               }}
              className="grid w-56 justify-items-start rounded-lg p-4 text-left aria-pressed:border-primary aria-pressed:bg-muted"
            >
              <Badge variant="secondary" className="uppercase">{item.urgency}</Badge>
              <span className="font-semibold">{item.title}</span>
            </Button>
          ))}
        </div>
      )}
      {placed && <p role="status" className="rounded-lg border bg-card p-4">{placed}</p>}
       {selected && selected.kind !== 'breakdown' && (
        <Card asChild className="grid gap-3 p-4 sm:p-5"><article>
          <h3 className="font-semibold">{selected.title}</h3>
          <p>{selected.detail}</p>
          {selected.due_at && (
            <p>
              Deadline:{' '}
              {new Intl.DateTimeFormat('en-IN', {
                dateStyle: 'medium',
                timeZone: 'Asia/Kolkata',
              }).format(new Date(selected.due_at))}
            </p>
          )}
          {selected.kind === 'unplaced-lesson'
            ? <PlaceLesson key={selected.key} unplacedId={selected.action.target.split('/').at(-1)} onPlaced={setPlaced} />
            : (
                <Link className="inline-block font-medium text-primary underline" to={selected.action.target}>
                  {selected.action.label}
                </Link>
              )}
        </article></Card>
      )}
    </section>
  )
}
