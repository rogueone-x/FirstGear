import { Check, ChevronRight, Phone } from 'lucide-react'
import { useEffect, useRef, type ReactNode } from 'react'
import { useMutation, useQueryClient, type UseQueryResult } from '@tanstack/react-query'
import { cn } from 'cn'
import { Button } from './button'
import { ErrorMessage, Loading } from './feedback'

/** The one heading of a page, with the facts that identify what it is about. */
export function PageHeader({ back, title, context, actions, children }: {
  back?: ReactNode
  title: ReactNode
  context?: ReactNode
  actions?: ReactNode
  children?: ReactNode
}) {
  return (
    <header className="grid gap-1">
      {back}
      <div className="flex flex-wrap items-start justify-between gap-x-6 gap-y-2">
        <div className="grid min-w-0 gap-1">
          <h1>{title}</h1>
          {context && <p className="text-muted-foreground">{context}</p>}
        </div>
        {actions && <div className="flex flex-wrap gap-2 print:hidden">{actions}</div>}
      </div>
      {children}
    </header>
  )
}

export function Section({ id, title, actions, children, className }: {
  id: string
  title: ReactNode
  actions?: ReactNode
  children: ReactNode
  className?: string
}) {
  return (
    <section aria-labelledby={id} className={cn('grid min-w-0 gap-3', className)}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 id={id} tabIndex={-1} className="scroll-mt-(--content-scroll-offset)">{title}</h2>{actions}
      </div>
      {children}
    </section>
  )
}

export type Fact = [label: string, value: ReactNode]

/** Facts side by side with their names. A null value isn't shown, as it doesn't apply. */
export function Facts({ facts, className }: { facts: Fact[]; className?: string }) {
  return (
    <dl className={cn('grid gap-x-6 gap-y-2 sm:grid-cols-[max-content_minmax(0,1fr)]', className)}>
      {facts.filter(([, value]) => value !== null && value !== undefined && value !== false).map(([label, value]) => (
        <div key={label} className="grid sm:col-span-2 sm:grid-cols-subgrid">
          <dt className="text-[.8125rem] text-muted-foreground sm:text-[.9375rem]">{label}</dt><dd className="wrap-anywhere">{value}</dd>
        </div>
      ))}
    </dl>
  )
}

const tones = {
  plain: 'border-border bg-muted/50',
  urgent: 'border-urgent/30 bg-urgent-surface text-urgent',
  warning: 'border-warning/30 bg-warning-surface text-warning',
  success: 'border-success/30 bg-success-surface text-success',
}

export function Notice({ tone = 'plain', children, className, ...props }: {
  tone?: keyof typeof tones
  children: ReactNode
  className?: string
  role?: 'status' | 'alert'
  'aria-label'?: string
}) {
  return <div {...props} className={cn('grid gap-2 rounded-lg border p-3', tones[tone], className)}>{children}</div>
}

/** What a finished action did. Takes focus, because the form that had it is gone. */
export function Outcome({ title, children, tone = 'success' }: {
  title: ReactNode
  children?: ReactNode
  tone?: keyof typeof tones
}) {
  const heading = useRef<HTMLHeadingElement>(null)
  useEffect(() => heading.current?.focus(), [])
  return (
    <Notice tone={tone} role="status">
      <h2 ref={heading} tabIndex={-1} className="flex items-center gap-2">
        {tone === 'success' && <Check aria-hidden className="size-4 shrink-0" />}<span>{title}</span>
      </h2>
      {children}
    </Notice>
  )
}

/** A word about state. It always says it, as colour alone never may. */
export function Tag({ tone = 'plain', children }: { tone?: keyof typeof tones; children: ReactNode }) {
  return <span className={cn('inline-block w-fit rounded border px-1.5 text-[.8125rem] leading-5 font-medium', tones[tone])}>{children}</span>
}

export function CallLink({ name, phone, primary = false }: { name: string; phone: string; primary?: boolean }) {
  if (!phone) return <span className="text-muted-foreground">No phone recorded</span>
  return (
    <Button asChild variant={primary ? 'default' : 'outline'}>
      <a href={`tel:${phone}`}><Phone aria-hidden />Call {name}<span className="font-normal tabular-nums">{phone}</span></a>
    </Button>
  )
}

/** Rows that each open something, set apart by lines rather than boxes. */
export function Rows({ children, label }: { children: ReactNode; label?: string }) {
  return <ul aria-label={label} className="divide-y border-y">{children}</ul>
}

export const rowLink = 'flex min-h-11 items-center gap-3 rounded-sm px-1 py-2.5 hover:bg-muted/60'
export function RowArrow() {
  return <ChevronRight aria-hidden className="ml-auto size-4 shrink-0 text-muted-foreground" />
}

/** Two to five choices that replace what is shown below them. */
export function Choices<T extends string>({ label, value, options, onChange }: {
  label: string
  value: T
  options: readonly (readonly [T, ReactNode])[]
  onChange: (value: T) => void
}) {
  return (
    <div role="group" aria-label={label} className="flex w-fit max-w-full flex-wrap gap-1 rounded-lg border bg-muted/60 p-1 print:hidden">
      {options.map(([key, text]) => (
        <Button key={key} type="button" aria-pressed={key === value} variant={key === value ? 'default' : 'ghost'}
          onClick={() => onChange(key)}>{text}</Button>
      ))}
    </div>
  )
}

/** Data once it is there. An earlier answer stays on screen if asking again fails, and says so. */
export function Loaded<T>({ query, what, children }: {
  query: UseQueryResult<T>
  what: string
  children: (data: T) => ReactNode
}) {
  return (
    <>
      {query.isPending && <Loading>Loading {what}…</Loading>}
      {query.isError && (
        <div className="grid justify-items-start gap-2">
          <ErrorMessage>{query.data === undefined ? `Couldn’t load ${what}.` : `Couldn’t check ${what} again. This may be out of date.`}{' '}{query.error.message}</ErrorMessage>
          <Button type="button" variant="outline" onClick={() => void query.refetch()}>Try again</Button>
        </div>
      )}
      {query.data !== undefined && children(query.data)}
    </>
  )
}

/** A refused action, announced and in view. */
export function Refusal({ error }: { error: Error | null | undefined }) {
  const ref = useRef<HTMLDivElement>(null)
  useEffect(() => { if (error) ref.current?.focus() }, [error])
  if (!error) return null
  return <div ref={ref} tabIndex={-1}><ErrorMessage>{error.message}</ErrorMessage></div>
}

/** A change on the server, after which everything on screen is asked for again. Never optimistic. */
export function useChange<Result, Input = void>(
  change: (input: Input) => Promise<Result>,
  { onSuccess, onError }: {
    onSuccess?: (result: Result, input: Input) => void
    onError?: (error: Error, input: Input) => void
  } = {},
) {
  const client = useQueryClient()
  return useMutation({
    mutationFn: change,
    onSuccess,
    onError,
    // After a refusal or a lost connection too, as either can mean that something has changed.
    onSettled: () => { void client.invalidateQueries({ predicate: ({ queryKey }) => queryKey[0] !== 'me' }) },
  })
}
