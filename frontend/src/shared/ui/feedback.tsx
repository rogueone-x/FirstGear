import { CircleAlert, MapPinOff } from 'lucide-react'
import type { ReactNode } from 'react'
import { Alert, AlertDescription } from './alert'
import { Empty, EmptyDescription, EmptyHeader, EmptyMedia } from './empty'
import { Skeleton } from './skeleton'

export function Loading({ children }: { children: ReactNode }) {
  return (
    <div role="status" className="grid gap-3 py-3">
      {children}
      <Skeleton className="h-2 w-3/4" />
      <Skeleton className="h-2 w-1/2" />
    </div>
  )
}

export function ErrorMessage({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <Alert variant="destructive" className={className}>
      <CircleAlert aria-hidden />
      <AlertDescription>{children}</AlertDescription>
    </Alert>
  )
}

export function EmptyScreen({ title, children }: { title: string; children: ReactNode }) {
  return (
    <Empty className="border bg-card p-8">
      <EmptyHeader>
        <EmptyMedia variant="icon"><MapPinOff aria-hidden /></EmptyMedia>
        <h1>{title}</h1>
        <EmptyDescription>{children}</EmptyDescription>
      </EmptyHeader>
    </Empty>
  )
}
