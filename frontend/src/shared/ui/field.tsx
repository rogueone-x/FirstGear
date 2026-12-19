import { useId, type ReactNode } from 'react'
import { cn } from 'cn'
import { Label } from './label'

type ControlProps = { id: string; 'aria-describedby'?: string; 'aria-invalid'?: true }

/** A control with its name above it, and what helps or went wrong below it. */
export function Field({ label, help, error, className, children }: {
  label: ReactNode
  help?: ReactNode
  error?: ReactNode
  className?: string
  children: (control: ControlProps) => ReactNode
}) {
  const id = useId()
  return (
    <div className={cn('grid min-w-0 content-start gap-1', className)}>
      <Label htmlFor={id}>{label}</Label>
      {children({ id, ...((help || error) && { 'aria-describedby': `${id}-about` }), ...(error && { 'aria-invalid': true }) })}
      {(help || error) && <p id={`${id}-about`} className={cn('text-[.8125rem]', error ? 'text-destructive' : 'text-muted-foreground')}>{error || help}</p>}
    </div>
  )
}
